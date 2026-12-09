# -*- coding: utf-8 -*-
"""按文件生成时间分批，统计每首朗读音频的字/秒节奏与音色线索。"""
import json
import os
import glob
import statistics as st
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUD = os.path.join(ROOT, "public", "assets", "audio", "poems")
POEMS = os.path.join(ROOT, "src", "data", "poems")

BR1 = [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320]
BR2 = [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160]
SR = {0: 44100, 1: 48000, 2: 32000}
SR2 = {0: 22050, 1: 24000, 2: 16000}
SR25 = {0: 11025, 1: 12000, 2: 8000}


def skip_id3(b):
    if b[:3] != b"ID3":
        return 0
    size = (b[6] << 21) | (b[7] << 14) | (b[8] << 7) | b[9]
    return 10 + size


def duration(path):
    with open(path, "rb") as f:
        data = f.read()
    i = skip_id3(data)
    n = len(data)
    sec = 0.0
    frames = 0
    while i + 4 <= n:
        if data[i] != 0xFF or (data[i + 1] & 0xE0) != 0xE0:
            i += 1
            continue
        h = data[i:i + 4]
        ver = (h[1] >> 3) & 3  # 3=MPEG1 2=MPEG2 0=MPEG2.5
        layer = (h[1] >> 1) & 3  # 1=Layer3
        bri = (h[2] >> 4) & 15
        sri = (h[2] >> 2) & 3
        pad = (h[2] >> 1) & 1
        if layer != 1 or bri in (0, 15) or sri == 3:
            i += 1
            continue
        if ver == 3:
            br = BR1[bri] * 1000
            sr = SR.get(sri, 44100)
            spf = 1152
        else:
            br = BR2[bri] * 1000
            sr = (SR2 if ver == 2 else SR25).get(sri, 22050)
            spf = 576
        flen = int(spf / 8 * br / sr) + pad
        if flen <= 4:
            i += 1
            continue
        sec += spf / sr
        frames += 1
        i += flen
    return sec, frames


def chars_of(slug):
    p = os.path.join(POEMS, slug + ".json")
    d = json.load(open(p, encoding="utf-8"))
    body = "".join(l.get("text", "") for l in d.get("lines", []))
    body = "".join(ch for ch in body if "\u4e00" <= ch <= "\u9fff")
    return d, len(body)


rows = []
for f in glob.glob(os.path.join(AUD, "*.mp3")):
    slug = os.path.basename(f)[:-4]
    try:
        d, nch = chars_of(slug)
    except FileNotFoundError:
        continue
    sec, frames = duration(f)
    mt = datetime.fromtimestamp(os.path.getmtime(f))
    rows.append({
        "slug": slug, "title": d.get("title"), "author": d.get("authorId"),
        "chars": nch, "sec": round(sec, 2),
        "cps": round(nch / sec, 2) if sec else 0,
        "kb": round(os.path.getsize(f) / 1024),
        "mtime": mt.strftime("%Y-%m-%d %H:%M"),
        "hour": mt.strftime("%Y-%m-%d %H"),
    })

rows.sort(key=lambda r: r["mtime"])
groups = {}
for r in rows:
    groups.setdefault(r["hour"], []).append(r)

out = []
for hour in sorted(groups):
    g = groups[hour]
    cps = [x["cps"] for x in g]
    out.append({
        "hour": hour,
        "n": len(g),
        "cps_min": min(cps), "cps_med": round(st.median(cps), 2), "cps_max": max(cps),
        "chars_total": sum(x["chars"] for x in g),
        "slugs": [x["slug"] for x in g],
    })

print("批次（按文件生成小时）")
for o in out:
    print(f"{o['hour']}  {o['n']:>3}首  节奏 {o['cps_min']}-{o['cps_max']} 中位{o['cps_med']}  共{o['chars_total']}字")

json.dump({"groups": out, "rows": rows},
          open(os.path.join(ROOT, "audio-samples", "_batch", "speed-audit.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("\n明细已写入 audio-samples/_batch/speed-audit.json")