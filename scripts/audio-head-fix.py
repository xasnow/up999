# -*- coding: utf-8 -*-
"""开头起音修复：裁掉前导静音 + 对首 200ms 施加指数衰减的提升，抵消 TTS 慢起音。

用法：
  python scripts/audio-head-fix.py --in 输入.mp3 --out 输出.mp3 [--boost 0.5] [--ms 200]
"""
import argparse, subprocess

import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--boost", type=float, default=0.28, help="首段线性增益上限（0.28≈+2.2dB，定稿值）")
    ap.add_argument("--ms", type=int, default=250, help="增益衰减时长（定稿 250ms）")
    ap.add_argument("--keep-silence", type=float, default=0.02, help="保留的前导静音秒数")
    ap.add_argument("--bitrate", default="64k")
    a = ap.parse_args()

    dur = a.ms / 1000
    chain = (
        f"silenceremove=start_periods=1:start_silence={a.keep_silence}:start_threshold=-45dB,"
        f"volume='if(lt(t,{dur}),1+{a.boost}*(1-t/{dur}),1)':eval=frame,"
        "alimiter=limit=0.85:level=false"
    )
    subprocess.run([FF, "-y", "-loglevel", "error", "-i", a.inp, "-af", chain,
                    "-ar", "24000", "-ac", "1", "-c:a", "libmp3lame",
                    "-b:a", a.bitrate, a.out], check=True)
    print("done ->", a.out)


main()