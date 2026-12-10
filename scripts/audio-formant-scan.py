# -*- coding: utf-8 -*-
"""扫描站点上已上线音频的逐音节共振峰，用于定位读音异常（如 行 被读成 héng）。

用法：D:\\dev\\python314\\python.exe scripts/audio-formant-scan.py bashangqiuju [--from 4 --to 9]
参考基线（英语教学女声 3.0 单音节测量）：
    行 = xing2  F1≈395 F2≈2285
    hang2      F1≈460 F2≈1119
    heng2      F1≈630 F2≈1234
"""
import argparse, subprocess, sys, tempfile, wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "public" / "assets" / "audio" / "poems"
SR = 16000


def load(mp3: Path):
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    wav = Path(tempfile.mkdtemp()) / "a.wav"
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", str(mp3), "-ac", "1",
                    "-ar", str(SR), "-sample_fmt", "s16", str(wav)], check=True)
    with wave.open(str(wav), "rb") as w:
        d = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64)
    return d / 32768.0


def lpc(x, order=14):
    x = x * np.hamming(len(x))
    r = np.correlate(x, x, mode="full")[len(x) - 1:][:order + 1]
    a = np.zeros(order + 1)
    a[0] = 1.0
    e = r[0]
    for i in range(1, order + 1):
        k = -(r[i] + np.dot(a[1:i], r[i - 1:0:-1])) / e
        a[1:i + 1] = a[1:i + 1] + k * a[i - 1::-1][:i]
        e *= (1 - k * k)
        if e <= 0:
            break
    return a


def f12(fr):
    a = lpc(fr, 14)
    roots = [r for r in np.roots(a) if np.imag(r) >= 0]
    fs = sorted(abs(np.arctan2(np.imag(r), np.real(r))) * SR / (2 * np.pi) for r in roots)
    fs = [f for f in fs if 200 < f < SR / 2 - 200]
    return (fs[0], fs[1]) if len(fs) >= 2 else (None, None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("--from", dest="t0", type=float, default=0.0)
    ap.add_argument("--to", dest="t1", type=float, default=999)
    args = ap.parse_args()

    sig = load(SRC / f"{args.slug}.mp3")
    win, hop = int(0.04 * SR), int(0.02 * SR)
    print(f"{'时间':>7}  {'能量dB':>7}   F1 / F2")
    for i in range(0, len(sig) - win, hop):
        t = i / SR
        if not (args.t0 <= t <= args.t1):
            continue
        fr = sig[i:i + win]
        e = float(np.sum(fr ** 2))
        if e <= 1e-6:
            continue
        db = 10 * np.log10(e + 1e-12)
        if db < -35:
            continue
        f1, f2 = f12(fr)
        if f1:
            print(f"{t:7.2f}  {db:7.1f}   {int(f1):>5} / {int(f2):>5}")


if __name__ == "__main__":
    main()