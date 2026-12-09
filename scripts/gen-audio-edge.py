# -*- coding: utf-8 -*-
"""免费方案对照：Edge-TTS 合成，结构与 gen-audio-long.py 完全一致
（标题/作者单独一段并放慢、段间静音、逐段 loudnorm、24kHz/64kbps 单声道）。

用法：
  python scripts/gen-audio-edge.py --ids wangyue --voice zh-CN-XiaoxiaoNeural \
      --rate -20% --head-rate -35% --out audio-samples/_ab-edge --force
"""
import argparse, asyncio, json, subprocess, sys, tempfile
from pathlib import Path

import edge_tts

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pron_fix import fix_line  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
POEMS_DIR = ROOT / "src" / "data" / "poems"
AUTHORS_DIR = ROOT / "src" / "data" / "authors"
VOICE = "zh-CN-XiaoxiaoNeural"


def ffmpeg_bin():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


async def synth(text, rate, out_file: Path):
    c = edge_tts.Communicate(text, VOICE, rate=rate)
    buf = bytearray()
    async for ch in c.stream():
        if ch["type"] == "audio":
            buf.extend(ch["data"])
    if not buf:
        raise RuntimeError("未收到音频数据")
    out_file.write_bytes(bytes(buf))


def normalize_part(src: Path, dst: Path, sample_rate=24000):
    ff = ffmpeg_bin()
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", str(src),
                    "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                    "-ar", str(sample_rate), "-ac", "1",
                    "-c:a", "libmp3lame", "-b:a", "64k", str(dst)], check=True)


def concat_with_gap(parts, out_file: Path, gaps, sample_rate=24000):
    ff = ffmpeg_bin()
    tmp = Path(tempfile.mkdtemp())
    norm = tmp / "norm"; norm.mkdir()
    sil = {}
    for ms in set(g for g in gaps if g > 0):
        p = tmp / f"g{ms}.mp3"
        subprocess.run([ff, "-y", "-loglevel", "error", "-f", "lavfi",
                        "-i", f"anullsrc=r={sample_rate}:cl=mono", "-t", f"{ms/1000:.3f}",
                        "-c:a", "libmp3lame", "-b:a", "64k", str(p)], check=True)
        sil[ms] = p
    lines = []
    for i, p in enumerate(parts):
        np_ = norm / f"n{i:02d}.mp3"
        normalize_part(p, np_, sample_rate)
        lines.append(f"file '{np_.resolve().as_posix()}'")
        if gaps[i] > 0 and i != len(parts) - 1:
            lines.append(f"file '{sil[gaps[i]].resolve().as_posix()}'")
    listing = tmp / "list.txt"
    listing.write_text("\n".join(lines), encoding="utf-8")
    subprocess.run([ff, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", str(listing), "-ar", str(sample_rate), "-ac", "1",
                    "-c:a", "libmp3lame", "-b:a", "64k", str(Path(out_file).resolve())], check=True)


async def main():
    global VOICE
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", required=True)
    ap.add_argument("--voice", default=VOICE)
    ap.add_argument("--rate", default="-20%")
    ap.add_argument("--head-rate", default="-35%")
    ap.add_argument("--chunk-lines", type=int, default=12)
    ap.add_argument("--gap-ms", type=int, default=500)
    ap.add_argument("--title-gap-ms", type=int, default=400)
    ap.add_argument("--head-gap-ms", type=int, default=1200)
    ap.add_argument("--out", required=True)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    VOICE = args.voice

    out_dir = Path(args.out); out_dir.mkdir(parents=True, exist_ok=True)
    for slug in [x.strip() for x in args.ids.split(",") if x.strip()]:
        poem = json.loads((POEMS_DIR / f"{slug}.json").read_text(encoding="utf-8"))
        author = json.loads((AUTHORS_DIR / f"{poem['authorId']}.json").read_text(encoding="utf-8"))
        chunks = [
            {"text": f"{poem['title']}。", "rate": args.head_rate, "gap": args.title_gap_ms},
            {"text": f"{author['name']}。", "rate": args.head_rate, "gap": args.head_gap_ms},
        ]
        body, log = [], []
        for ln in poem["lines"]:
            t = ln["text"].strip()
            if not t:
                continue
            fixed, lg = fix_line(t, ln.get("pinyin") or [])
            body.append(fixed); log.extend(lg)
        if log:
            (out_dir / "pron-fix.log").write_text("\n".join(log), encoding="utf-8")
            print(f"  {slug}: 读音校正 {len(log)} 处")
        for i in range(0, len(body), args.chunk_lines):
            chunks.append({"text": "\n".join(body[i:i + args.chunk_lines]),
                           "rate": args.rate, "gap": args.gap_ms})
        pd = out_dir / "_parts"; pd.mkdir(exist_ok=True)
        parts = []
        for idx, ck in enumerate(chunks):
            p = pd / f"p{idx:02d}.mp3"
            if not p.exists() or args.force:
                await synth(ck["text"], ck["rate"], p)
            parts.append(p)
        final = out_dir / f"{slug}.mp3"
        concat_with_gap(parts, final, [ck["gap"] for ck in chunks])
        print(f"完成 -> {final}（{final.stat().st_size//1024} KB）")


if __name__ == "__main__":
    asyncio.run(main())