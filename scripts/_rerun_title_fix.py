# -*- coding: utf-8 -*-
"""重录受标题/作者读音影响的篇目：生成 -> 首字修复 -> 校验 -> 替换。

音轨判定：批次① 全女声（2026-12-09 重录口径）；其余按 FEMALE 集合，之外男声。
用法：python scripts/_rerun_title_fix.py [--dry]
"""
import argparse, csv, json, subprocess, sys
from pathlib import Path

import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()
ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable
OUT = ROOT / "audio-samples" / "_title-fix"
FIXED = OUT / "fixed"
POEMS = ROOT / "src" / "data" / "poems"
DEST = ROOT / "public" / "assets" / "audio" / "poems"
FEMALE = {"jiaren", "changganxing-zhiyi", "luoyangnverxing", "lirenxing", "mulanshi"}


def duration(p):
    r = subprocess.run([FF, "-hide_banner", "-i", str(p)], capture_output=True, text=True)
    for line in r.stderr.splitlines():
        if "Duration:" in line:
            t = line.split("Duration:")[1].split(",")[0].strip()
            h, m, s = t.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()

    audit = json.loads((ROOT / "audio-samples" / "_batch" / "title-audit.json").read_text(encoding="utf-8"))
    need = {x[0] for x in audit["title_bad"]}
    bad_authors = set(audit["author_bad"])
    for f in POEMS.glob("*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        if d["authorId"] in bad_authors:
            need.add(d["slug"])

    batch1 = {r["slug"] for r in csv.DictReader(open(ROOT / "docs" / "audio-batches.csv", encoding="utf-8-sig"))
              if r["批次"] == "①"}
    slugs = sorted(need)
    female = [s for s in slugs if s in batch1 or s in FEMALE]
    male = [s for s in slugs if s not in female]
    print(f"待重录 {len(slugs)} 首：女声 {len(female)}、男声 {len(male)}")
    if a.dry:
        print("女:", female)
        print("男:", male)
        return

    OUT.mkdir(parents=True, exist_ok=True)
    FIXED.mkdir(parents=True, exist_ok=True)
    for voice, group in (("female", female), ("male", male)):
        for i in range(0, len(group), 20):
            grp = group[i:i + 20]
            print(f"== {voice} 第 {i+1}-{i+len(grp)} 首", flush=True)
            subprocess.run([PY, str(ROOT / "scripts" / "gen-audio-long.py"),
                            "--ids", ",".join(grp), "--voice", voice,
                            "--out", str(OUT)], check=False)

    print("== 首字修复", flush=True)
    for s in slugs:
        src, dst = OUT / f"{s}.mp3", FIXED / f"{s}.mp3"
        if not src.exists():
            print("  缺文件", s, flush=True); continue
        subprocess.run([PY, str(ROOT / "scripts" / "audio-head-fix.py"),
                        "--in", str(src), "--out", str(dst)], check=False)

    print("== 校验并替换", flush=True)
    rep, miss = [], []
    for s in slugs:
        p = FIXED / f"{s}.mp3"
        if not p.exists():
            miss.append(s); continue
        d = json.loads((POEMS / f"{s}.json").read_text(encoding="utf-8"))
        chars = sum(len("".join(ch for ch in ln["text"] if "\u4e00" <= ch <= "\u9fff"))
                    for ln in d.get("lines", []))
        sec = duration(p)
        rep.append([s, d["title"], chars, round(sec, 2), round(chars / max(0.1, sec - 3.7), 2),
                    round(p.stat().st_size / 1024)])
        subprocess.run(["powershell", "-NoProfile", "-Command",
                        f"Copy-Item -LiteralPath '{p}' -Destination '{DEST / p.name}' -Force"], check=False)

    with open(OUT / "report.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f); w.writerow(["slug", "标题", "字数", "时长s", "字每秒", "KB"]); w.writerows(rep)
    print(f"完成 {len(rep)} 首，缺失 {len(miss)}")
    if miss:
        print("缺失:", miss)


main()