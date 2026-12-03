"""把生成的原图落成站点封面：下载 -> 缩放到 1120×900 以内 -> 左上角标题+作者、右下角域名 -> JPEG（≤150KB）-> 写入 images.cover。

用法：python scripts/cover-fix.py --batch scripts/cover-batch-01.txt
batch 文件每行：slug<TAB>图片URL
"""
import argparse
import json
import subprocess
from pathlib import Path

import imageio_ffmpeg

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "public" / "assets" / "img" / "poems"
RAW_DIR = ROOT / "audio-samples" / "_cover_raw"
LABEL_DIR = RAW_DIR / "_labels"
MAX_W, MAX_H = 1120, 900
TARGET_KB = 150          # 单张上限
QP_MIN, QP_MAX = 3, 12   # ffmpeg mjpeg 的 -q:v 是 2(最好)~31(最差)，越界会被压到最差档
FF = imageio_ffmpeg.get_ffmpeg_exe()
FONT_TITLE = "C\\:/Windows/Fonts/STKAITI.TTF"   # 楷体，古诗词题款味；冒号必须转义
FONT_MARK = "C\\:/Windows/Fonts/arial.ttf"


def esc_path(p: str) -> str:
    return p.replace("\\", "/").replace(":", "\\:")


def label_of(slug: str) -> str:
    d = json.loads((ROOT / "src" / "data" / "poems" / f"{slug}.json").read_text(encoding="utf-8"))
    au = json.loads((ROOT / "src" / "data" / "authors" / f"{d['authorId']}.json").read_text(encoding="utf-8"))
    return f"《{d['title']}》  {au.get('name', '')}"


def encode(src: Path, dst: Path, q: int, label_file: Path, fontsize: int) -> int:
    vf = (
        f"scale={MAX_W}:{MAX_H}:force_original_aspect_ratio=decrease:flags=lanczos,"
        f"unsharp=5:5:0.5:5:5:0,"
        f"drawtext=fontfile='{FONT_TITLE}':textfile='{esc_path(str(label_file))}':"
        f"fontsize={fontsize}:fontcolor=white@0.93:shadowcolor=black@0.55:shadowx=2:shadowy=2:"
        f"x=24:y=20,"
        f"drawtext=fontfile='{FONT_MARK}':text='up999.cn':fontsize=30:"
        f"fontcolor=white@0.72:shadowcolor=black@0.45:shadowx=1:shadowy=1:"
        f"x=w-tw-20:y=h-th-14"
    )
    cmd = [FF, "-y", "-i", str(src), "-vf", vf, "-pix_fmt", "yuvj420p",
           "-q:v", str(q), str(dst)]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0 or not dst.exists():
        raise SystemExit(f"编码失败 {dst.name}: {r.stderr.decode('utf-8', 'ignore')[-300:]}")
    return dst.stat().st_size // 1024


def encode_best(src: Path, dst: Path, label_file: Path, fontsize: int) -> tuple[int, int]:
    """同尺寸下取「不超过 TARGET_KB 的最高画质」：从最好质量往差里试。"""
    kb = 999
    for q in range(QP_MIN, QP_MAX + 1):
        kb = encode(src, dst, q, label_file, fontsize)
        if kb <= TARGET_KB:
            return q, kb
    return QP_MAX, kb


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch", required=True)
    a = ap.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    LABEL_DIR.mkdir(parents=True, exist_ok=True)

    rows = []
    for line in Path(a.batch).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        slug, url = line.split("\t")
        rows.append((slug.strip(), url.strip()))

    ok = 0
    for slug, url in rows:
        raw = RAW_DIR / f"{slug}.png"
        subprocess.run(["curl", "-s", "-L", url, "-o", str(raw)], capture_output=True)
        if not raw.exists() or raw.stat().st_size < 1000:
            print(f"✗ {slug} 下载失败")
            continue
        label = label_of(slug)
        lf = LABEL_DIR / f"{slug}.txt"
        lf.write_text(label, encoding="utf-8")
        fontsize = 38 if len(label) <= 12 else (32 if len(label) <= 18 else 27)

        final = OUT_DIR / f"{slug}-cover.jpg"
        q, kb = encode_best(raw, final, lf, fontsize)

        jpath = ROOT / "src" / "data" / "poems" / f"{slug}.json"
        d = json.loads(jpath.read_text(encoding="utf-8"))
        d.setdefault("images", {})["cover"] = {
            "src": f"/assets/img/poems/{slug}-cover.jpg",
            "width": 1120,
            "height": 840,
            "alt": f"《{d['title']}》场景插画",
            "credit": "AI 辅助生成 · up999.cn",
            "aiGenerated": True,
        }
        jpath.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"✓ {slug:<22} {kb:>4}KB  q={q}  字号={fontsize}  {label}")
        ok += 1
    print(f"完成 {ok}/{len(rows)}")


if __name__ == "__main__":
    main()
