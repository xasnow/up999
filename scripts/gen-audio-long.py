# -*- coding: utf-8 -*-
"""长篇诗词朗读生成：分段调用豆包 TTS 3.0 -> ffmpeg 拼停顿 -> 统一 24kHz/64kbps 单声道 mp3。

用法（全站统一英语教学女声 1.0，无需再指定音色）：
  python scripts/gen-audio-long.py --ids changhenge \
      --out D:\\tmp\\audio-test --chunk-lines 12 --gap-ms 500
"""
import argparse, asyncio, base64, hashlib, json, re, subprocess, sys, tempfile, uuid
from pathlib import Path

import aiohttp

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pron_fix import fix_line  # noqa: E402
from ssml_pinyin import line_to_ssml  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
POEMS_DIR = ROOT / "src" / "data" / "poems"
AUTHORS_DIR = ROOT / "src" / "data" / "authors"
CONFIG_FILE = ROOT / "scripts" / "volc-config.local.json"
MODEL = "doubao-seed-tts-3.0"

# 站内定稿口径（2026-12-09 起统一单音色）：全站英语教学女声 3.0 + 正常语速 1.0
# 历史上有过男声轨（一直偏男 0.85），已废弃；--voice male 作为兼容别名指向女声。
VOICE_PROFILES = {
    "female": ("multi_female_yingyujiaoxue_v3_uranus_bigtts", 1.0),
}
VOICE_ALIASES = {
    "male": "female",   # 兼容旧脚本/旧命令，实际仍出女声
}
DEFAULT_PROFILE = "female"

# 标题拼音数据本身有误、先不据其校正的篇目（待修 json 后再移出）
# （yunyangguanyuhanhensubie 的 xiù→sù 已于 2026-12-09 修正，故此处为空）
SKIP_TITLE_FIX = set()


def load_config():
    if not CONFIG_FILE.exists():
        raise SystemExit(
            "未找到 scripts/volc-config.local.json。\n"
            "付费 TTS 已于 2026-12-10 停用（API Key 已删除），本脚本不再使用。\n"
            "如需免费合成，用 scripts/gen-audio-edge.py；现有音频请勿重录。")
    return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))


def load_poem(slug: str):
    poem = json.loads((POEMS_DIR / f"{slug}.json").read_text(encoding="utf-8"))
    author = json.loads((AUTHORS_DIR / f"{poem['authorId']}.json").read_text(encoding="utf-8"))
    return poem, author["name"], author.get("namePinyin", "")


def head_text(poem, author_name, author_pinyin):
    """标题、作者同样以 json 拼音为权威口径校正读音（titlePinyin / namePinyin）。"""
    title = poem["title"]
    logs = []
    tp = (poem.get("titlePinyin") or "").split()
    if tp and poem["slug"] not in SKIP_TITLE_FIX:
        title, lg = fix_line(title, tp)
        logs += [f"T {x}" for x in lg]
    elif tp:
        logs.append("T 标题拼音数据待修，跳过校正")
    if author_pinyin:
        author_name, lg = fix_line(author_name, author_pinyin.split())
        logs += [f"A {x}" for x in lg]
    # 间隔号「·」直接吞掉，不发音也不留停顿
    if "·" in title:
        title = title.replace("·", "")
        logs.append("T 间隔号已移除")
    return title, author_name, logs


def build_text(poem, author_name, fix_pronunciation=True) -> str:
    body = [ln["text"].strip() for ln in poem.get("lines", []) if ln["text"].strip()]
    raw = "\n".join(body)
    return f"{poem['title']}。\n{author_name}。\n{raw}"


async def synth(session, api_key, speaker, speed, text, out_file: Path, text_type="text"):
    url = f"https://voice.cn-beijing.volces.com/api/v3/text-to-speech/{speaker}/streaming"
    payload = {"text": text, "model_id": MODEL, "enable_subtitle": False,
               "voice_settings": {"speed": speed}}
    if text_type == "ssml":
        payload["text_type"] = "ssml"
    headers = {"X-Api-Key": api_key, "X-Api-Request-Id": str(uuid.uuid4()),
               "Content-Type": "application/json", "Accept": "text/event-stream"}
    chunks = []
    async with session.post(url, headers=headers, json=payload) as resp:
        if resp.status != 200:
            raise RuntimeError(f"HTTP {resp.status}: {(await resp.text())[:200]}")
        async for raw in resp.content:
            line = raw.decode("utf-8").strip()
            if not line or line.startswith("event:"):
                continue
            obj_text = line[5:].strip() if line.startswith("data:") else line
            try:
                obj = json.loads(obj_text)
            except json.JSONDecodeError:
                continue
            if obj.get("event") == "audio" and obj.get("audio"):
                chunks.append(base64.b64decode(obj["audio"]))
            elif obj.get("event") == "error" or obj.get("code") not in (0, None, 20000000):
                raise RuntimeError(f"接口错误：{json.dumps(obj, ensure_ascii=False)[:200]}")
    if not chunks:
        raise RuntimeError("未收到音频数据")
    out_file.write_bytes(b"".join(chunks))
    return len(chunks)


def ffmpeg_bin():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def normalize_part(src: Path, dst: Path, sample_rate=24000):
    """单段响度归一：loudnorm I=-16 LUFS / TP=-1.5dB，压平段间音量差。"""
    ff = ffmpeg_bin()
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", str(src),
                    "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                    "-ar", str(sample_rate), "-ac", "1",
                    "-c:a", "libmp3lame", "-b:a", "64k", str(dst)], check=True)


def concat_with_gap(parts, out_file: Path, gaps, sample_rate=24000, normalize=True):
    """在每段之间插入静音（gaps[i] 为第 i 段之后的静音毫秒数），统一重采样后 concat。"""
    ff = ffmpeg_bin()
    tmp_dir = Path(tempfile.mkdtemp())

    def make_silence(ms: int) -> Path:
        p = tmp_dir / f"gap_{ms}.mp3"
        if not p.exists():
            subprocess.run([ff, "-y", "-loglevel", "error", "-f", "lavfi",
                            "-i", f"anullsrc=r={sample_rate}:cl=mono", "-t", f"{ms/1000:.3f}",
                            "-c:a", "libmp3lame", "-b:a", "64k", str(p)], check=True)
        return p

    listing = tmp_dir / "list.txt"
    norm_dir = tmp_dir / "norm"
    norm_dir.mkdir(exist_ok=True)
    sources = []
    for i, p in enumerate(parts):
        if normalize:
            np_ = norm_dir / f"n{i:02d}.mp3"
            normalize_part(p, np_, sample_rate)
            sources.append(np_)
        else:
            sources.append(p)
    lines = []
    for i, p in enumerate(sources):
        lines.append(f"file '{p.resolve().as_posix()}'")
        if gaps[i] > 0 and i != len(sources) - 1:
            lines.append(f"file '{make_silence(gaps[i]).resolve().as_posix()}'")
    listing.write_text("\n".join(lines), encoding="utf-8")
    subprocess.run([ff, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", str(listing), "-ar", str(sample_rate), "-ac", "1",
                    "-c:a", "libmp3lame", "-b:a", "64k", str(Path(out_file).resolve())], check=True)


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", required=True, help="slug，多个用逗号分隔")
    ap.add_argument("--voice", default=DEFAULT_PROFILE, choices=list(VOICE_PROFILES) + list(VOICE_ALIASES),
                    help="音色口径：female=英语教学女声1.0（全站统一，male 为兼容别名，同样出女声）")
    ap.add_argument("--speaker", default=None, help="覆盖音色 ID（调试用）")
    ap.add_argument("--speed", type=float, default=None, help="覆盖语速（调试用）")
    ap.add_argument("--chunk-lines", type=int, default=12)
    ap.add_argument("--gap-ms", type=int, default=500, help="正文段之间的静音")
    ap.add_argument("--head-speed", type=float, default=0.75, help="标题/作者语速（比正文慢，避免抢读）")
    ap.add_argument("--title-gap-ms", type=int, default=400, help="标题与作者之间静音")
    ap.add_argument("--head-gap-ms", type=int, default=1200, help="作者与正文之间静音")
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-fix", action="store_true", help="不做多音字处理（对比用）")
    ap.add_argument("--no-ssml", action="store_true",
                    help="退回旧的「换同音字」方案（默认走 SSML <phoneme> 标拼音）")
    ap.add_argument("--probe", action="store_true",
                    help="预检：只合成带拼音标注的行做小样，不生成整篇（省费用）")
    ap.add_argument("--force", action="store_true", help="强制重生成分段（缺省复用已存在的分段）")
    args = ap.parse_args()
    voice = VOICE_ALIASES.get(args.voice, args.voice)
    if voice != args.voice:
        print(f"[提示] --voice {args.voice} 已并入女声口径，仍用英语教学女声 1.0", flush=True)
    speaker, speed = VOICE_PROFILES[voice]
    if args.speaker:
        speaker = args.speaker
    if args.speed:
        speed = args.speed

    api_key = load_config()["apiKey"]
    ok, fail = [], []
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=240)) as s:
        for slug in [x.strip() for x in args.ids.split(",") if x.strip()]:
            try:
                out = await gen_one(s, api_key, slug, Path(args.out), speaker, speed, args)
                ok.append(slug)
                if out is None:
                    continue
                print(f"完成 -> {out}（{out.stat().st_size//1024} KB）")
            except Exception as e:
                fail.append((slug, str(e)))
                print(f"✗ {slug} 失败：{e}")
    if fail:
        print("失败清单：" + ", ".join(f"{a}({b})" for a, b in fail))
        sys.exit(1)


async def gen_one(session, api_key, slug, out_dir: Path, speaker, speed, args) -> Path:
    poem, author_name, author_pinyin = load_poem(slug)
    out_dir.mkdir(parents=True, exist_ok=True)
    use_ssml = not args.no_ssml

    # 标题、作者同样按 json 拼音校正（T/A 前缀写在 pron-fix.log 里）
    title_txt = poem["title"]
    head_log = []
    if not args.no_fix:
        title_txt, author_name, head_log = head_text(poem, author_name, author_pinyin)

    # 标题、作者各自单独成段（短文本合在一起读容易被赶快），正文再按 chunk_lines 分组
    if use_ssml:
        chunks = [
            {"text": f"<speak>{title_txt}。</speak>", "speed": args.head_speed,
             "gap": args.title_gap_ms, "type": "ssml"},
            {"text": f"<speak>{author_name}。</speak>", "speed": args.head_speed,
             "gap": args.head_gap_ms, "type": "ssml"},
        ]
    else:
        chunks = [
            {"text": f"{title_txt}。", "speed": args.head_speed, "gap": args.title_gap_ms, "type": "text"},
            {"text": f"{author_name}。", "speed": args.head_speed, "gap": args.head_gap_ms, "type": "text"},
        ]

    body_lines = []
    fix_log = list(head_log)
    for ln in poem["lines"]:
        txt = ln["text"].strip()
        if not txt:
            continue
        if use_ssml:
            # SSML 方案：拼音直接进 <phoneme>，不再换同音字
            if args.no_fix:
                body_lines.append(txt)
            else:
                ann = line_to_ssml(txt, ln.get("pinyin") or [])
                body_lines.append(ann)
                if ann != txt:
                    fix_log.append(f"L{len(body_lines)} SSML 已标注")
            continue
        if args.no_fix:
            body_lines.append(txt)
            continue
        fixed, log = fix_line(txt, ln.get("pinyin") or [])
        body_lines.append(fixed)
        fix_log.extend(f"L{len(body_lines)} {x}" for x in log)
    if fix_log:
        (out_dir / "pron-fix.log").write_text("\n".join(fix_log), encoding="utf-8")
        print(f"  {slug}: 读音处理 {len(fix_log)} 处")

    # 预检模式：只把「带拼音标注的行」单独合成小样，先试听/验收，再决定要不要整篇重录
    if args.probe:
        probe_dir = out_dir / "probe"
        probe_dir.mkdir(parents=True, exist_ok=True)
        hits = [(i + 1, t) for i, t in enumerate(body_lines) if "<phoneme" in t]
        if not hits:
            print("  无需标注的行，不必重录")
            return None
        for n, t in hits:
            seg = f"<speak>{t}</speak>" if use_ssml else t
            p = probe_dir / f"line{n:02d}.mp3"
            await synth(session, api_key, speaker, speed, seg, p,
                        "ssml" if use_ssml else "text")
            print(f"  小样 L{n}: {p.name}")
        print(f"  {slug}: {len(hits)} 行需标注，小样在 {probe_dir}")
        return None
    for i in range(0, len(body_lines), args.chunk_lines):
        # SSML 模式下换行会被当成硬停顿（实测时长翻倍），改用 <break> 控制句间停顿；
        # 多句合段时每句后面加 500ms（古诗一句一停，节奏才不赶）
        seg_lines = body_lines[i:i + args.chunk_lines]
        if use_ssml:
            seg = '<break time="500ms"/>'.join(seg_lines) if len(seg_lines) > 1 else seg_lines[0]
        else:
            seg = "\n".join(seg_lines)
        if use_ssml and seg and not seg.startswith("<speak>"):
            seg = f"<speak>{seg}</speak>"
        chunks.append({"text": seg, "speed": speed, "gap": args.gap_ms,
                       "type": "ssml" if use_ssml else "text"})

    part_dir = out_dir / "_parts" / poem["slug"]
    part_dir.mkdir(parents=True, exist_ok=True)

    # 分段缓存键 = 文本 + 语速 + 音色 + 模型 的哈希：
    # 只改动其中一行，只有包含该行的那一段会失效重跑，其余分段直接复用，不重复付费
    parts, synth_n, reuse_n = [], 0, 0
    for idx, ck in enumerate(chunks):
        key = hashlib.sha1(
            f"{ck['text']}|{ck['speed']}|{speaker}|{MODEL}".encode("utf-8")).hexdigest()[:10]
        p = part_dir / f"p{idx:02d}-{key}.mp3"
        if p.exists() and not args.force:
            reuse_n += 1
            parts.append(p)
            continue
        await synth(session, api_key, speaker, ck["speed"], ck["text"], p, ck["type"])
        synth_n += 1
        parts.append(p)
    final = out_dir / f"{poem['slug']}.mp3"
    concat_with_gap(parts, final, [ck["gap"] for ck in chunks])
    print(f"  分段 {len(chunks)} 个：新合成 {synth_n}，复用缓存 {reuse_n}")
    return final


if __name__ == "__main__":
    asyncio.run(main())

