# -*- coding: utf-8 -*-
"""Free Edge-TTS trial: recite a poem with Xiaoxiao (warm/intellectual female voice).

Includes title + author + body. Applies the project's polyphone fix (pron_fix).
Synthesizes sentence-by-sentence via stream() then concatenates MP3 bytes. Each
segment has a timeout + retry so one stalled network call cannot hang the run.

Usage:
  PYTHONIOENCODING=utf-8 python -u scripts/trial-free-tts.py --slug changhenge
"""
import argparse
import asyncio
import json
import sys
from pathlib import Path

import edge_tts

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

VOICE = "zh-CN-XiaoxiaoNeural"  # free, warm female; closest to "zhixing" intellectual tone
RATE = "-15%"
SEG_TIMEOUT = 25          # seconds per segment
RETRY = 3


def build_segments(slug: str, do_fix: bool):
    d = json.loads((ROOT / "src" / "data" / "poems" / f"{slug}.json").read_text(encoding="utf-8"))
    aid = d["authorId"]
    a = json.loads((ROOT / "src" / "data" / "authors" / f"{aid}.json").read_text(encoding="utf-8"))
    segs = [f"{d['title']}。", f"{a['name']}。"]  # title + author
    for line in d.get("lines", []):
        t = line.get("text", "").strip()
        if not t:
            continue
        py = line.get("pinyin", [])
        if do_fix and py:
            from pron_fix import fix_line
            t, _ = fix_line(t, py)
        t = t.replace("——", "，").replace("—", "，").replace("……", "。")
        segs.append(t)
    return segs


async def synth_seg_once(text: str) -> bytes:
    c = edge_tts.Communicate(text, VOICE, rate=RATE)
    buf = bytearray()
    async for chunk in c.stream():
        if chunk["type"] == "audio":
            buf.extend(chunk["data"])
    return bytes(buf)


async def synth_seg(text: str) -> bytes:
    for attempt in range(1, RETRY + 1):
        try:
            return await asyncio.wait_for(synth_seg_once(text), timeout=SEG_TIMEOUT)
        except (asyncio.TimeoutError, Exception) as e:
            print(f"    retry {attempt}/{RETRY}: {type(e).__name__} {str(e)[:60]}", flush=True)
            await asyncio.sleep(1)
    raise RuntimeError(f"segment failed after {RETRY} retries: {text[:20]}")


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug", default="changhenge")
    ap.add_argument("--no-fix", action="store_true")
    a = ap.parse_args()

    segs = build_segments(a.slug, not a.no_fix)
    out = ROOT / "audio-samples" / "_trial-free" / f"{a.slug}-xiaoxiao-free.mp3"
    out.parent.mkdir(parents=True, exist_ok=True)
    print(f"{len(segs)} segments -> {out.name}", flush=True)
    with out.open("wb") as f:
        for i, s in enumerate(segs):
            f.write(await synth_seg(s))
            f.flush()
            print(f"  seg {i+1}/{len(segs)}  {out.stat().st_size // 1024} KB", flush=True)
    print(f"DONE {out.name}  {out.stat().st_size // 1024} KB  ({len(segs)} segments)", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
