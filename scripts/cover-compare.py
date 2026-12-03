"""同一张图出三种编码对比：4:2:0 JPEG / 4:4:4 JPEG / WebP，体积都压到 ≤130KB。"""
import subprocess
from pathlib import Path

import imageio_ffmpeg

ROOT = Path(__file__).resolve().parent.parent
FF = imageio_ffmpeg.get_ffmpeg_exe()
RAW = ROOT / "audio-samples" / "_cover_raw" / "dubujian.png"
OUT = ROOT / "audio-samples" / "_cover_raw" / "cmp"
OUT.mkdir(parents=True, exist_ok=True)
VF = ("scale=1120:900:force_original_aspect_ratio=decrease:flags=lanczos,"
      "unsharp=5:5:0.5:5:5:0,"
      "drawtext=fontfile='C\\:/Windows/Fonts/arial.ttf':text='up999.cn':fontsize=30:"
      "fontcolor=white@0.72:shadowcolor=black@0.45:shadowx=1:shadowy=1:x=w-tw-20:y=h-th-14")
LIMIT = 130


def run(cmd):
    return subprocess.run(cmd, capture_output=True)


def jpeg(pix: str, name: str):
    for q in range(3, 13):
        dst = OUT / name
        run([FF, "-y", "-i", str(RAW), "-vf", VF, "-pix_fmt", pix, "-q:v", str(q), str(dst)])
        kb = dst.stat().st_size // 1024
        if kb <= LIMIT:
            return dst, q, kb
    return dst, 12, kb


def webp(name: str):
    for q in range(96, 60, -2):
        dst = OUT / name
        run([FF, "-y", "-i", str(RAW), "-vf", VF, "-c:v", "libwebp",
             "-quality", str(q), "-compression_level", "6", str(dst)])
        kb = dst.stat().st_size // 1024
        if kb <= LIMIT:
            return dst, q, kb
    return dst, 60, kb


a, qa, ka = jpeg("yuvj420p", "A-420.jpg")
b, qb, kb_ = jpeg("yuvj444p", "B-444.jpg")
c, qc, kc = webp("C-webp.webp")
print(f"A 4:2:0  q={qa} {ka}KB  {a}")
print(f"B 4:4:4  q={qb} {kb_}KB  {b}")
print(f"C webp   q={qc} {kc}KB  {c}")
