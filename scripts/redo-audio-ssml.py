# -*- coding: utf-8 -*-
"""按 SSML 拼音标注重录指定篇目，做首字修复后覆盖到 public/assets/audio/poems。

用法：
  D:\\dev\\python314\\python.exe scripts/redo-audio-ssml.py --ids jueju-huangli,chilege [--dry]

流程：gen-audio-long（SSML）→ audio-head-fix（定稿参数）→ 覆盖 → 输出报告 CSV
"""
import argparse, csv, json, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POEMS = ROOT / "src" / "data" / "poems"
DEST = ROOT / "public" / "assets" / "audio" / "poems"
STAGE = ROOT / "audio-samples" / "_redo-ssml"
GEN = ROOT / "scripts" / "gen-audio-long.py"
HEADFIX = ROOT / "scripts" / "audio-head-fix.py"
PUNCT = "，。？！、；：·…—《》（）“”‘’"


def chars_of(slug: str) -> int:
    d = json.loads((POEMS / f"{slug}.json").read_text(encoding="utf-8"))
    return len([c for l in d["lines"] for c in l["text"] if c not in PUNCT])


def dur(path: Path) -> float:
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    out = subprocess.run([ff, "-hide_banner", "-i", str(path)], capture_output=True, text=True,
                         errors="ignore").stderr
    import re
    m = re.search(r"Duration: ([0-9:.]+)", out)
    if not m:
        return 0.0
    h, mi, s = m.group(1).split(":")
    return int(h) * 3600 + int(mi) * 60 + float(s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", required=True)
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--no-copy", action="store_true", help="只生成，不覆盖站点文件")
    ap.add_argument("--force", action="store_true",
                    help="强制重合成全部分段（默认按内容哈希复用缓存，只重跑改动过的段）")
    a = ap.parse_args()
    slugs = [s.strip() for s in a.ids.split(",") if s.strip()]

    if a.dry:
        for s in slugs:
            old = DEST / f"{s}.mp3"
            print(f"{s:<28}{chars_of(s):>4}字  现有 {dur(old) if old.exists() else 0:.1f}s")
        return

    STAGE.mkdir(parents=True, exist_ok=True)
    rows = []
    for s in slugs:
        raw_dir = STAGE / s
        # 保留 _parts 缓存：只重跑改动过的分段（--force 时才清空）
        if a.force and raw_dir.exists():
            shutil.rmtree(raw_dir)
        cmd = [sys.executable, str(GEN), "--ids", s, "--out", str(raw_dir)]
        if a.force:
            cmd.append("--force")
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
        if r.returncode != 0:
            print(f"✗ {s} 生成失败：{(r.stdout or '')[-300:]}")
            continue
        src = raw_dir / f"{s}.mp3"
        fixed = STAGE / f"{s}.mp3"
        subprocess.run([sys.executable, str(HEADFIX), "--in", str(src), "--out", str(fixed)],
                       check=True, capture_output=True)
        n, d = chars_of(s), dur(fixed)
        if not a.no_copy:
            shutil.copy2(fixed, DEST / f"{s}.mp3")
        rows.append({"slug": s, "chars": n, "sec": round(d, 2),
                     "chars_per_sec": round(n / d, 2) if d else 0,
                     "kb": round(fixed.stat().st_size / 1024), "copied": not a.no_copy})
        print(f"✓ {s:<28}{n:>4}字 {d:>6.2f}s  {n/d if d else 0:>4.2f}字/s  {fixed.stat().st_size//1024:>4}KB")

    rep = STAGE / "report.csv"
    if rows:
        with rep.open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        print(f"\n完成 {len(rows)}/{len(slugs)}，报告 {rep}")


if __name__ == "__main__":
    main()