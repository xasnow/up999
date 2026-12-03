"""统计缺封面诗作，按朝代/作者分组，输出分批计划。

用法：python scripts/cover-plan.py [--limit N]
输出：docs/cover-plan.md 与 stdout 摘要
"""
import argparse
import json
import glob
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ERAS = {"chutang": "初唐", "shengtang": "盛唐", "zhongtang": "中唐", "wantang": "晚唐"}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()

    groups = defaultdict(list)
    titles = {}
    for f in sorted(glob.glob(str(ROOT / "src/data/poems/*.json"))):
        d = json.loads(Path(f).read_text(encoding="utf-8"))
        if d.get("images", {}).get("cover"):
            continue
        groups[(d.get("dynasty"), d.get("era"), d.get("authorId"))].append(
            (d["slug"], d["title"], len(d.get("lines", [])))
        )
    # 作者名
    for f in glob.glob(str(ROOT / "src/data/authors/*.json")):
        d = json.loads(Path(f).read_text(encoding="utf-8"))
        titles[d["id"]] = d.get("name", d["id"])

    order = {"tangshi": 0, "songci": 1, "qita": 2}
    plan = sorted(groups.items(), key=lambda kv: (order.get(kv[0][0], 9), str(kv[0][1]), -len(kv[1])))

    lines = ["# 缺封面诗作的分批计划", "", f"共 {sum(len(v) for v in groups.values())} 首待补，按 朝代 → 时期 → 作者 分组，一组即一批。", ""]
    lines.append("| 批 | 朝代/时期 | 作者 | 首数 | 篇目 |")
    lines.append("|---|---|---|---|---|")
    total = 0
    for i, ((dy, era, au), items) in enumerate(plan, 1):
        era_cn = ERAS.get(era, era or "")
        lines.append(f"| {i} | {dy} {era_cn} | {titles.get(au, au)} | {len(items)} | "
                     f"{'、'.join(t for _, t, _ in items)} |")
        total += len(items)
        if a.limit and total >= a.limit:
            break

    out = ROOT / "docs/cover-plan.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"作者组数 {len(plan)}，待补 {total} 首 → {out}")
    for i, ((dy, era, au), items) in enumerate(plan[:12], 1):
        print(f"  批{i}: {titles.get(au, au)}（{dy}/{ERAS.get(era, era)}）{len(items)} 首：{ '、'.join(t for _, t, _ in items) }")


if __name__ == "__main__":
    main()
