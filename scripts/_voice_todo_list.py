# -*- coding: utf-8 -*-
"""导出仍需换音色的篇目清单（按当前实际音色分两类）：docs/audio-voice-todo-list.csv

事实依据（scripts/_batch_manifest.py 的 META）：
  ① 2026-11-25  gen-audio-volc.py   温柔淑女 ICL 单音色      -> 已于 2026-12-09 全量重录为英语教学女声
  ② 2026-11-26 16  gen-audio-volc3.py 知性女声 3.0 单音色    -> 女声，但非定稿音色
  ③ 2026-11-26 21  gen-audio-volc3.py 知性女声 3.0 单音色    -> 女声，但非定稿音色
  ④ 2026-12-01  gen-audio-long.py  男 一直偏男 0.85 / 女 英语教学 1.0（按篇目分工）
  ⑤ 2026-12-02  单首重录，与④同口径（男 0.85）
"""
import csv, io
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
rows = list(csv.DictReader(io.open(ROOT / "docs" / "audio-batches.csv", encoding="utf-8-sig")))

# ④ 批次里按女声出的篇目（batch-audio.py 原 FEMALE 集合）
FEMALE_4 = {"jiaren", "changganxing-zhiyi", "luoyangnverxing", "lirenxing", "mulanshi"}

CUR = {
    "①": "温柔淑女ICL（已重录，批次①现为英语教学女声）",
    "②": "知性女声3.0（女声，非定稿音色）",
    "③": "知性女声3.0（女声，非定稿音色）",
    "④": "男声 一直偏男0.85",
    "⑤": "男声 一直偏男0.85",
}

out = []
for r in rows:
    b = r["批次"]
    if b == "①":
        continue  # 已完成重录，单列说明，不入待办清单
    if b == "④" and r["slug"] in FEMALE_4:
        continue  # ④ 中本来就是英语教学女声
    out.append({
        "序号": 0,
        "当前音色": CUR[b],
        "是否女声": "是" if b in ("②", "③") else "否",
        "批次": b,
        "slug": r["slug"],
        "标题": r["标题"],
        "作者ID": r["作者"],
        "正文字数": r["正文字数"],
        "现时长s": r["时长s"],
        "字每秒": r["字每秒"],
        "KB": r["KB"],
        "生成时间": r["生成时间"][:16],
    })

out.sort(key=lambda x: (x["是否女声"] == "否", -int(x["正文字数"])))
for i, r in enumerate(out, 1):
    r["序号"] = i

dst = ROOT / "docs" / "audio-voice-todo-list.csv"
with dst.open("w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
    w.writeheader()
    w.writerows(out)

from collections import Counter
print("待办合计", len(out), "首，", sum(int(r["正文字数"]) for r in out), "字")
print("按批次", Counter(r["批次"] for r in out))
print("其中真男声", sum(1 for r in out if r["是否女声"] == "否"))
print("其中女声待换音色", sum(1 for r in out if r["是否女声"] == "是"))
print("-> ", dst)