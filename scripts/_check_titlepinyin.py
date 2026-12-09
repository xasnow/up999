# -*- coding: utf-8 -*-
"""核对 61 首读音异常标题的 titlePinyin 是否可用（字数与拼音个数是否一致）。"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from pron_fix import PUNCT  # noqa: E402

bad = json.loads((ROOT / "audio-samples" / "_batch" / "title-audit.json").read_text(encoding="utf-8"))["title_bad"]
mis = []
for slug, title, log in bad:
    d = json.loads((ROOT / "src" / "data" / "poems" / f"{slug}.json").read_text(encoding="utf-8"))
    tp = (d.get("titlePinyin") or "").split()
    chars = [c for c in title if c not in PUNCT]
    flag = "" if len(tp) == len(chars) else f"  [!] 拼音{len(tp)}/字{len(chars)}"
    print(f"{slug:28s} {title:24s} {d.get('titlePinyin', '')}{flag}")
    if flag:
        mis.append((slug, title))
print()
print(f"拼音与字数不匹配（无法自动校正，需人工补拼音）: {len(mis)} 首")
for s, t in mis:
    print("  ", s, t)