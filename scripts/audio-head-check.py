"""分析/修复朗读音频开头的音量包络（起音偏小、逐步到正常音量）。
用法：
  python scripts/audio-head-check.py <wav>              # 打印前 5s 每 0.1s 的 RMS
  python scripts/audio-head-check.py <wav> --fix <out>  # 裁掉前置静音 + 首段增益补偿后输出 wav
"""
import argparse
import array
import math
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()


def load_mono(path: Path) -> tuple[list[float], int]:
    w = wave.open(str(path))
    ch, sr = w.getnchannels(), w.getframerate()
    data = array.array("h")
    data.frombytes(w.readframes(-1))   # 该文件头里 nframes 是 0x3FFFFFFF 流式占位，必须按实际字节读
    n = len(data) // ch
    mono = [(data[i * ch] + data[i * ch + 1]) / 2 if ch == 2 else data[i] for i in range(n)]
    return mono, sr


def rms(a: list[float]) -> float:
    if not a:
        return -99.0
    return 20 * math.log10(max(1e-9, math.sqrt(sum(x * x for x in a) / len(a))))


def envelope(path: Path, seconds: float = 5.0, win: float = 0.1) -> None:
    mono, sr = load_mono(path)
    dur = len(mono) / sr
    print(f"{path.name}  {dur:.2f}s  sr={sr}")
    step = int(win * sr)
    for i in range(0, min(len(mono), int(seconds * sr)), step):
        print(f"  t={i / sr:4.1f}s  {rms(mono[i:i + step]):6.1f} dB")
    body = mono[int(min(3, dur) * sr):]
    print(f"  正文(t>=3s)均值 {rms(body):.1f} dB")
    tail = mono[int(dur * 0.9 * sr):]
    print(f"  末尾 10% 均值 {rms(tail):.1f} dB")


def fix(src: Path, out: Path) -> None:
    mono, sr = load_mono(src)
    # 找第一个有声点（-45dB 以上）作为起点，往前留 0.05s
    step = int(0.05 * sr)
    start = 0
    for i in range(0, len(mono), step):
        if rms(mono[i:i + step]) > -45:
            start = max(0, i - int(0.02 * sr))
            break
    head = mono[start:]
    # 首 1.2s 内按包络逐步补增益：目标=正文均值，最多补 +9dB
    body = head[int(min(1.5, len(head) / sr) * sr):]
    target = rms(body)
    span = int(1.2 * sr)
    seg = int(0.05 * sr)
    gains = []
    for i in range(0, span, seg):
        cur = rms(head[i:i + seg])
        want = min(9.0, max(0.0, target - cur))
        gains.append((i, want))
    out_samples = list(head)
    for idx, (i, g) in enumerate(gains):
        factor = 10 ** (g / 20)
        end = min(len(out_samples), i + seg)
        for k in range(i, end):
            v = out_samples[k] * factor
            out_samples[k] = max(-32768, min(32767, v))
    w = wave.open(str(out), "w")
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(sr)
    w.writeframes(array.array("h", [int(x) for x in out_samples]).tobytes())
    w.close()
    print(f"起点裁到 {start / sr:.2f}s，首段最大补偿 {max(g for _, g in gains):.1f} dB -> {out}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("wav")
    ap.add_argument("--fix", default=None)
    ap.add_argument("--out-mp3", default=None)
    a = ap.parse_args()
    src = Path(a.wav)
    envelope(src)
    if a.fix:
        dst = Path(a.fix)
        fix(src, dst)
        envelope(dst)
        if a.out_mp3:
            subprocess.run([FF, "-y", "-i", str(dst), "-ac", "1", "-ar", "24000", "-b:a", "64k",
                            a.out_mp3], capture_output=True)
            print("mp3 ->", a.out_mp3)


if __name__ == "__main__":
    main()
