# -*- coding: utf-8 -*-
"""标题/作者读音审计：用 pron_fix 以 titlePinyin / namePinyin 为权威口径比对，
找出 TTS 会读错的标题与作者名，同时列出标题里的特殊字符。"""
import glob, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from pron_fix import fix_line  # noqa: E402

rows = []
for f in sorted(glob.glob(str(ROOT / "src" / "data" / "poems" / "*.json"))):
    d = json.loads(Path(f).read_text(encoding="utf-8"))
    tp = d.get("titlePinyin") or ""
    fixed, log = fix_line(d["title"], tp.split()) if tp else (d["title"], [])
    rows.append((d["slug"], d["title"], d.get("authorId"), log, fixed))

bad = [r for r in rows if r[3]]
print(f"共 {len(rows)} 首，标题读音会被读错 {len(bad)} 首：")
for s, t, a, log, fixed in bad:
    print(f"  {s:28s} {t}  ->  " + "；".join(log))

# 作者名
names = {}
for f in glob.glob(str(ROOT / "src" / "data" / "authors" / "*.json")):
    d = json.loads(Path(f).read_text(encoding="utf-8"))
    np = d.get("namePinyin") or ""
    if not np:
        continue
    fixed, log = fix_line(d["name"], np.split())
    if log:
        names[d["id"]] = (d["name"], log)
print(f"\n作者名会被读错 {len(names)} 位：")
for k, (n, log) in names.items():
    print(f"  {k:16s} {n}  ->  " + "；".join(log))

# 标题特殊字符
seps = [r for r in rows if re.search(r"[·（）()《》〈〉]", r[1])]
print(f"\n标题含分隔符/括号 {len(seps)} 首（· {sum(1 for r in seps if '·' in r[1])} 首，"
      f"括号 {sum(1 for r in seps if re.search(r'[（）()]', r[1]))} 首）")
nums = [r for r in seps if re.search(r"[一二三四五六七八九十]", r[1])]
print(f"其中含中文数字 {len(nums)} 首")

out = ROOT / "audio-samples" / "_batch" / "title-audit.json"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps({"title_bad": [[r[0], r[1], r[3]] for r in bad],
                           "author_bad": {k: v for k, v in names.items()},
                           "sep_titles": [[r[0], r[1]] for r in seps]},
                          ensure_ascii=False, indent=1), encoding="utf-8")
print("\n明细 ->", out)