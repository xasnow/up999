# -*- coding: utf-8 -*-
"""用 SSML 拼音标注重录《灞上秋居》做对照样音（只输出到 audio-samples/_ssml-test，不进站点）。

对比三版，听「雁行」的差别：
  06-整篇-旧方案.mp3   换字方案（行→绗），即线上现版的做法
  07-整篇-SSML.mp3     只标注与默认读音不一致的字（行 → hang2）
用法：D:\\dev\\python314\\python.exe scripts/test-ssml-poem.py
"""
import asyncio, base64, json, subprocess, sys, tempfile, uuid
from pathlib import Path

import aiohttp

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from pron_fix import fix_line          # noqa: E402
from ssml_pinyin import poem_to_ssml   # noqa: E402

CONFIG = ROOT / "scripts" / "volc-config.local.json"
OUT = ROOT / "audio-samples" / "_ssml-test"
SPEAKER = "multi_female_yingyujiaoxue_v3_uranus_bigtts"
MODEL = "doubao-seed-tts-3.0"
URL = f"https://voice.cn-beijing.volces.com/api/v3/text-to-speech/{SPEAKER}/streaming"
SLUG = "bashangqiuju"


async def synth(session, key, text, text_type, out: Path, speed=1.0):
    payload = {"text": text, "model_id": MODEL, "enable_subtitle": False,
               "voice_settings": {"speed": speed}}
    if text_type == "ssml":
        payload["text_type"] = "ssml"
    headers = {"X-Api-Key": key, "X-Api-Request-Id": str(uuid.uuid4()),
               "Content-Type": "application/json", "Accept": "text/event-stream"}
    chunks = []
    async with session.post(URL, headers=headers, json=payload) as resp:
        if resp.status != 200:
            raise RuntimeError(f"HTTP {resp.status}: {(await resp.text())[:300]}")
        async for raw in resp.content:
            s = raw.decode("utf-8").strip()
            if not s or s.startswith("event:"):
                continue
            body = s[5:].strip() if s.startswith("data:") else s
            try:
                obj = json.loads(body)
            except json.JSONDecodeError:
                continue
            if obj.get("event") == "audio" and obj.get("audio"):
                chunks.append(base64.b64decode(obj["audio"]))
            elif obj.get("event") == "error" or obj.get("code") not in (0, None, 20000000):
                raise RuntimeError(json.dumps(obj, ensure_ascii=False)[:300])
    if not chunks:
        raise RuntimeError("未收到音频数据")
    out.write_bytes(b"".join(chunks))


def concat(parts, dest: Path, gaps):
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    tmp = Path(tempfile.mkdtemp())
    lines = []
    for i, p in enumerate(parts):
        lines.append(f"file '{p.resolve().as_posix()}'")
        if i < len(parts) - 1 and gaps[i] > 0:
            sil = tmp / f"g{i}.mp3"
            subprocess.run([ff, "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                            "anullsrc=r=24000:cl=mono", "-t", f"{gaps[i]/1000:.2f}",
                            "-c:a", "libmp3lame", "-b:a", "64k", str(sil)], check=True)
            lines.append(f"file '{sil.as_posix()}'")
    lst = tmp / "list.txt"
    lst.write_text("\n".join(lines), encoding="utf-8")
    subprocess.run([ff, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", str(lst), "-ar", "24000", "-ac", "1",
                    "-c:a", "libmp3lame", "-b:a", "64k", str(dest.resolve())], check=True)


async def build(key, poem, mode: str):
    parts_dir = OUT / f"_{mode}"
    parts_dir.mkdir(parents=True, exist_ok=True)
    chunks = []
    if mode == "old":
        body = [fix_line(ln["text"].strip(), ln.get("pinyin") or [])[0] for ln in poem["lines"]]
        chunks.append(("text", f"{poem['title']}。", 0.75))
        chunks.append(("text", "马戴。", 0.75))
        chunks += [("text", t, 1.0) for t in body]
    else:
        chunks.append(("ssml", f"<speak>{poem['title']}。</speak>", 0.75))
        chunks.append(("ssml", "<speak>马戴。</speak>", 0.75))
        chunks += [("ssml", f"<speak>{s}</speak>", 1.0) for s in poem_to_ssml(poem)]
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=180)) as sess:
        parts = []
        for i, (ttype, text, speed) in enumerate(chunks):
            p = parts_dir / f"p{i:02d}.mp3"
            p.unlink(missing_ok=True)
            await synth(sess, key, text, ttype, p, speed)
            parts.append(p)
    gaps = [400, 1200] + [500] * (len(parts) - 2)
    dest = OUT / f"0{'6' if mode == 'old' else '7'}-整篇-{'旧方案' if mode == 'old' else 'SSML'}.mp3"
    concat(parts, dest, gaps)
    return dest


async def main():
    OUT.mkdir(parents=True, exist_ok=True)
    key = json.loads(CONFIG.read_text(encoding="utf-8"))["apiKey"]
    poem = json.loads((ROOT / "src" / "data" / "poems" / f"{SLUG}.json").read_text(encoding="utf-8"))
    for mode in ("old", "ssml"):
        d = await build(key, poem, mode)
        print(f"✓ {d.name}  {d.stat().st_size//1024}KB")


if __name__ == "__main__":
    asyncio.run(main())