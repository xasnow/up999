# -*- coding: utf-8 -*-
"""本地离线降速 + 首字修复（rubberband 时长伸缩，音色与音高不变）。

链：rubberband(tempo, formant=preserved) -> silenceremove 裁前导静音
    -> 首 250ms +2.2dB 衰减增益 -> alimiter 封顶 -> 24kHz/单声道/64kbps

用法：
  python scripts/audio-slowdown.py --ids denggao,cunju --tempo 0.75 --out audio-samples/_slow
"""
import argparse, json, math, subprocess
from pathlib import Path

import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()
ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "public" / "assets" / "audio" / "poems"


def chain(tempo, boost, ms, keep):
    dur = ms / 1000
    return (
        f"rubberband=tempo={tempo}:formant=preserved,"
        f"silenceremove=start_periods=1:start_silence={keep}:start_threshold=-45dB,"
        f"volume='if(lt(t,{dur}),1+{boost}*(1-t/{dur}),1)':eval=frame,"
        "alimiter=limit=0.85:level=false"
    )


def duration(p):
    out = subprocess.run([FF, "-hide_banner", "-i", str(p)], capture_output=True, text=True)
    for line in out.stderr.splitlines():
        if "Duration:" in line:
            t = line.split("Duration:")[1].split(",")[0].strip()
            h, m, s = t.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", required=True)
    ap.add_argument("--tempo", type=float, default=0.75)
    ap.add_argument("--boost", type=float, default=0.28)
    ap.add_argument("--ms", type=int, default=250)
    ap.add_argument("--keep-silence", type=float, default=0.02)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    out_dir = Path(args.out); out_dir.mkdir(parents=True, exist_ok=True)
    ch = chain(args.tempo, args.boost, args.ms, args.keep_silence)
    for slug in [x.strip() for x in args.ids.split(",") if x.strip()]:
        src = SRC / f"{slug}.mp3"
        dst = out_dir / f"{slug}-x{str(args.tempo).replace('.', '')}.mp3"
        subprocess.run([FF, "-y", "-loglevel", "error", "-i", str(src), "-af", ch,
                        "-ar", "24000", "-ac", "1", "-c:a", "libmp3lame", "-b:a", "64k",
                        str(dst)], check=True)
        d0, d1 = duration(src), duration(dst)
        print(f"{slug}: {d0:.2f}s -> {d1:.2f}s  ({d1/d0:.3f}x)  {dst.stat().st_size//1024} KB")


main()