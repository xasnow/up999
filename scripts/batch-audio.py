# -*- coding: utf-8 -*-
"""批量补齐缺失朗读音频：按音色分工生成 -> 校验 -> 落到 public/assets/audio/poems。

分工原则（2026-12-01 定稿）：
  男声（一直偏男 3.0 / 0.85）：男性作者的史述、抒怀、边塞、怀古、咏物长篇
  女声（英语教学女声 3.0 / 1.0）：以女性为主角或女性口吻的篇目（佳人、长干行、洛阳女儿行、丽人行、木兰诗）

用法：
  python scripts/batch-audio.py            # 补齐全部缺失
  python scripts/batch-audio.py --dry      # 只打印清单与音色分工
  python scripts/batch-audio.py --force    # 覆盖已存在文件重新生成
"""
import argparse, csv, json, re, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POEMS = ROOT / "src" / "data" / "poems"
AUTHORS = ROOT / "src" / "data" / "authors"
DEST = ROOT / "public" / "assets" / "audio" / "poems"
STAGE = ROOT / "audio-samples" / "_batch"
GEN = ROOT / "scripts" / "gen-audio-long.py"
PUNCT = "，。？！、；：·…—《》（）“”‘’"

# 女声篇目（其余走男声）
FEMALE = {
    "jiaren",                # 佳人（写弃妇，女性主体）
    "changganxing-zhiyi",    # 长干行·其一（商人妇自述）
    "luoyangnverxing",       # 洛阳女儿行（贵族少女）
    "lirenxing",             # 丽人行（曲江丽人）
    "mulanshi",              # 木兰诗（木兰自述）
}

import imageio_ffmpeg
FF = imageio_ffmpeg.get_ffmpeg_exe()


def dur_and_peak(path: Path):
    out = subprocess.run([FF, "-hide_banner", "-i", str(path)], capture_output=True, text=True).stderr
    m = re.search(r"Duration: ([0-9:.]+)", out)
    d = 0.0
    if m:
        h, mi, s = m.group(1).split(":")
        d = int(h) * 3600 + int(mi) * 60 + float(s)
    v = subprocess.run([FF, "-hide_banner", "-i", str(path), "-af", "volumedetect", "-f", "null", "NUL"],
                       capture_output=True, text=True).stderr
    mean = re.search(r"mean_volume: ([-\d.]+)", v)
    mx = re.search(r"max_volume: ([-\d.]+)", v)
    return d, (float(mean.group(1)) if mean else None), (float(mx.group(1)) if mx else None)


def chars_of(slug: str) -> int:
    d = json.loads((POEMS / f"{slug}.json").read_text(encoding="utf-8"))
    return len([c for l in d["lines"] for c in l["text"] if c not in PUNCT])


def missing() -> list:
    have = {p.stem for p in DEST.glob("*.mp3")}
    return [p.stem for p in sorted(POEMS.glob("*.json")) if p.stem not in have]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--only", help="只跑指定 slug，逗号分隔")
    args = ap.parse_args()

    targets = missing()
    if args.only:
        targets = [s.strip() for s in args.only.split(",") if s.strip()]
    if not targets:
        print("没有缺失音频，收工")
        return

    print(f"待补齐 {len(targets)} 首，输出目录 {DEST}")
    for s in targets:
        d = json.loads((POEMS / f"{s}.json").read_text(encoding="utf-8"))
        a = json.loads((AUTHORS / f"{d['authorId']}.json").read_text(encoding="utf-8"))
        print(f"  [{'女' if s in FEMALE else '男'}] {s:<26}{d['title']:<14}{a['name']:<8}{chars_of(s):>4}字")
    if args.dry:
        return

    DEST.mkdir(parents=True, exist_ok=True)
    STAGE.mkdir(parents=True, exist_ok=True)
    rows, fails = [], []
    for s in targets:
        voice = "female" if s in FEMALE else "male"
        cmd = [sys.executable, str(GEN), "--ids", s, "--voice", voice, "--out", str(STAGE / s)]
        if args.force:
            cmd.append("--force")
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
        if r.returncode != 0:
            fails.append((s, (r.stdout or "")[-200:]))
            print(f"  ✗ {s} 生成失败")
            continue
        src = STAGE / s / f"{s}.mp3"
        dst = DEST / f"{s}.mp3"
        shutil.copy2(src, dst)
        dur, mean, mx = dur_and_peak(dst)
        n = chars_of(s)
        fixes = 0
        log = STAGE / s / "pron-fix.log"
        if log.exists():
            fixes = len(log.read_text(encoding="utf-8").splitlines())
        rows.append({"slug": s, "voice": voice, "chars": n, "sec": round(dur, 1),
                     "chars_per_sec": round(n / dur, 2) if dur else 0,
                     "mean_dB": mean, "max_dB": mx, "fixes": fixes,
                     "kb": round(dst.stat().st_size / 1024)})
        print(f"  ✓ {s:<26}{voice:<7}{dur:>7.1f}s  {n/dur:>4.2f}字/s  校正{fixes:>3}处  {dst.stat().st_size//1024}KB")

    rep = STAGE / "report.csv"
    with rep.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["slug"])
        w.writeheader()
        w.writerows(rows)
    print(f"\n完成 {len(rows)}/{len(targets)}，报告 {rep}")
    if fails:
        print("失败：" + ", ".join(a for a, _ in fails))


if __name__ == "__main__":
    main()
