# -*- coding: utf-8 -*-
"""验证豆包 TTS 3.0 是否支持 SSML <phoneme> 标拼音（用《灞上秋居》「雁行」验）。

输出到 audio-samples/_ssml-test/，脚本本身可长期保留复用。
用法：D:\\dev\\python314\\python.exe scripts/test-ssml-phoneme.py
"""
import asyncio, base64, json, sys, uuid
from pathlib import Path

import aiohttp

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "scripts" / "volc-config.local.json"
OUT = ROOT / "audio-samples" / "_ssml-test"
SPEAKER = "multi_female_yingyujiaoxue_v3_uranus_bigtts"   # 定稿音色
MODEL = "doubao-seed-tts-3.0"
URL = f"https://voice.cn-beijing.volces.com/api/v3/text-to-speech/{SPEAKER}/streaming"

CASES = [
    # (文件名, text_type, 文本, 说明)
    ("01-原样", "text", "晚见雁行频。", "对照组：不标拼音，看 TTS 自己怎么读"),
    ("02-单字标hang2", "ssml",
     '<speak>晚见雁<phoneme alphabet="py" ph="hang2">行</phoneme>频。</speak>',
     "单字标注：行 hang2"),
    ("03-词语标yan4hang2", "ssml",
     '<speak>晚见<phoneme alphabet="py" ph="yan4 hang2">雁行</phoneme>频。</speak>',
     "整词标注：雁行 = yan4 hang2"),
    ("04-整句标拼音", "ssml",
     '<speak><phoneme alphabet="py" ph="wan3 jian4 yan4 hang2 pin2">晚见雁行频</phoneme>。</speak>',
     "整句五个字全标，检验对齐规则"),
]


async def synth(session, api_key, text, text_type, out: Path):
    payload = {
        "text": text,
        "model_id": MODEL,
        "enable_subtitle": False,
        "voice_settings": {"speed": 1.0},
    }
    if text_type == "ssml":
        payload["text_type"] = "ssml"
    headers = {
        "X-Api-Key": api_key,
        "X-Api-Request-Id": str(uuid.uuid4()),
        "Content-Type": "application/json",
        "Accept": "text/event-stream",
    }
    chunks, err = [], None
    async with session.post(URL, headers=headers, json=payload) as resp:
        if resp.status != 200:
            body = (await resp.text())[:300]
            raise RuntimeError(f"HTTP {resp.status}: {body}")
        async for raw in resp.content:
            line = raw.decode("utf-8").strip()
            if not line or line.startswith("event:"):
                continue
            obj_text = line[5:].strip() if line.startswith("data:") else line
            try:
                obj = json.loads(obj_text)
            except json.JSONDecodeError:
                continue
            if obj.get("event") == "audio" and obj.get("audio"):
                chunks.append(base64.b64decode(obj["audio"]))
            elif obj.get("event") == "error" or obj.get("code") not in (0, None, 20000000):
                err = json.dumps(obj, ensure_ascii=False)[:300]
                break
    if err:
        raise RuntimeError(f"接口错误：{err}")
    if not chunks:
        raise RuntimeError("未收到音频数据")
    out.write_bytes(b"".join(chunks))
    return out.stat().st_size


async def main():
    api_key = json.loads(CONFIG.read_text(encoding="utf-8"))["apiKey"]
    OUT.mkdir(parents=True, exist_ok=True)
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=120)) as s:
        for name, ttype, text, note in CASES:
            dst = OUT / f"{name}.mp3"
            dst.unlink(missing_ok=True)
            try:
                size = await synth(s, api_key, text, ttype, dst)
                print(f"✓ {name}  {size//1024}KB  （{note}）")
            except Exception as e:
                print(f"✗ {name}  {e}")
    print(f"\n输出目录：{OUT}")


if __name__ == "__main__":
    asyncio.run(main())