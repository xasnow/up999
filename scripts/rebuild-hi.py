# -*- coding: utf-8 -*-
"""高保真重拼：用已有的原始分段（API 直出 mp3）重建整轨，
逐段 loudnorm 到 44.1kHz/16bit 中间态，最终 44.1kHz 单声道 128kbps，
避免原先「64k 二次编码」那层损失。

用法：
  python scripts/rebuild-hi.py --parts audio-samples/_redo-batch1/_parts \
      --gaps 400,1200,500 --out audio-samples/_hi/wangyue-hi.mp3
"""
import argparse, subprocess, tempfile
from pathlib import Path

import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()


def run(args):
    subprocess.run([FF, "-y", "-loglevel", "error"] + args, check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--parts", required=True)
    ap.add_argument("--gaps", default="400,1200,500")
    ap.add_argument("--out", required=True)
    ap.add_argument("--rate", type=int, default=44100)
    ap.add_argument("--bitrate", default="128k")
    a = ap.parse_args()

    parts = sorted(Path(a.parts).glob("p*.mp3"))
    gaps = [int(x) for x in a.gaps.split(",")]
    assert len(parts) == len(gaps), f"分段 {len(parts)} 与 gaps {len(gaps)} 不匹配"

    tmp = Path(tempfile.mkdtemp())
    lines = []
    for i, p in enumerate(parts):
        w = tmp / f"n{i:02d}.wav"
        run(["-i", str(p), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
             "-ar", str(a.rate), "-ac", "1", "-c:a", "pcm_s16le", str(w)])
        lines.append(f"file '{w.resolve().as_posix()}'")
        if gaps[i] > 0 and i != len(parts) - 1:
            s = tmp / f"g{i}.wav"
            run(["-f", "lavfi", "-i", f"anullsrc=r={a.rate}:cl=mono",
                 "-t", f"{gaps[i]/1000:.3f}", "-c:a", "pcm_s16le", str(s)])
            lines.append(f"file '{s.resolve().as_posix()}'")

    listing = tmp / "list.txt"
    listing.write_text("\n".join(lines), encoding="utf-8")
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    run(["-f", "concat", "-safe", "0", "-i", str(listing),
         "-ar", str(a.rate), "-ac", "1", "-c:a", "libmp3lame", "-b:a", a.bitrate, str(out.resolve())])
    print(f"{out}  {out.stat().st_size//1024} KB")


main()