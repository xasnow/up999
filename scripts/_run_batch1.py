# -*- coding: utf-8 -*-
"""批次①重录流水线：API 生成 -> 首字修复 -> 校验 -> 出报表。
用法：python scripts/_run_batch1.py [--copy]
"""
import argparse, csv, json, math, subprocess, sys
from pathlib import Path

import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()
ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable
OUT = ROOT / "audio-samples" / "_batch1-api"
FIXED = OUT / "fixed"
POEMS = ROOT / "src" / "data" / "poems"
DEST = ROOT / "public" / "assets" / "audio" / "poems"
OVERHEAD = 3.7  # 标题+作者+静音 的固定开销估计（秒）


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
    ap.add_argument("--copy", action="store_true")
    a = ap.parse_args()

    rows = [r for r in csv.DictReader(open(ROOT / "docs" / "audio-batches.csv", encoding="utf-8-sig"))
            if r["批次"] == "①"]
    slugs = [r["slug"] for r in rows]
    print(f"批次① 共 {len(slugs)} 首", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    FIXED.mkdir(parents=True, exist_ok=True)

    # 1) 生成（分批 25 首，失败不中断）
    for i in range(0, len(slugs), 25):
        grp = slugs[i:i + 25]
        print(f"-- 生成第 {i+1}-{i+len(grp)} 首", flush=True)
        subprocess.run([PY, str(ROOT / "scripts" / "gen-audio-long.py"),
                        "--ids", ",".join(grp), "--voice", "female",
                        "--out", str(OUT)], check=False)

    # 2) 首字修复
    print("-- 首字修复", flush=True)
    for s in slugs:
        src, dst = OUT / f"{s}.mp3", FIXED / f"{s}.mp3"
        if not src.exists():
            print("  缺文件", s, flush=True); continue
        subprocess.run([PY, str(ROOT / "scripts" / "audio-head-fix.py"),
                        "--in", str(src), "--out", str(dst)], check=False)

    # 3) 校验
    print("-- 校验", flush=True)
    rep = []
    for s in slugs:
        p = FIXED / f"{s}.mp3"
        if not p.exists():
            rep.append([s, "", "", "", "", "缺失"]); continue
        d = json.loads((POEMS / f"{s}.json").read_text(encoding="utf-8"))
        chars = sum(len("".join(ch for ch in ln["text"] if "\u4e00" <= ch <= "\u9fff"))
                    for ln in d.get("lines", []))
        sec = duration(p)
        rate = chars / max(0.1, sec - OVERHEAD) if sec else 0
        flag = ""
        if chars >= 40:
            if rate < 2.2: flag = "偏慢"
            elif rate > 2.7: flag = "偏快"
        rep.append([s, d["title"], chars, round(sec, 2), round(rate, 2),
                    flag or "OK", round(p.stat().st_size / 1024)])
    with open(OUT / "report.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["slug", "标题", "字数", "时长s", "字每秒", "结论", "KB"])
        w.writerows(rep)

    ok = [r for r in rep if r[-2] in ("OK",)]
    bad = [r for r in rep if r[-2] not in ("OK",)]
    print(f"完成 {len(ok)} / {len(rep)}，问题 {len(bad)}")
    for r in bad[:20]:
        print("  ", r)

    # 4) 可选替换
    if a.copy and not bad:
        bk = ROOT / "audio-samples" / "_batch1-old-backup"
        bk.mkdir(parents=True, exist_ok=True)
        for r in rep:
            s = r[0]
            tgt = DEST / f"{s}.mp3"
            if tgt.exists():
                subprocess.run(["powershell", "-NoProfile", "-Command",
                                f"Copy-Item -LiteralPath '{tgt}' -Destination '{bk / tgt.name}' -Force"])
            subprocess.run(["powershell", "-NoProfile", "-Command",
                            f"Copy-Item -LiteralPath '{FIXED / (s + '.mp3')}' -Destination '{tgt}' -Force"])
        print(f"已替换 {len(rep)} 首到 {DEST}，旧文件备份于 {bk}")


main()