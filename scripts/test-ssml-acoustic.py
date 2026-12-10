# -*- coding: utf-8 -*-
"""声学验证：SSML <phoneme> 是否真的改变了发音。

思路：单独合成「行」一个字，分别用 ph=hang2 / xing2 / heng2 标注，再和不标注的对照组
      一起做 F1/F2 共振峰估计。元音不同（a / i / e），前两个共振峰位置会明显分开，
      据此判断接口是否吃 SSML。

用法：D:\\dev\\python314\\python.exe scripts/test-ssml-acoustic.py
"""
import asyncio, base64, json, subprocess, sys, uuid, wave
from pathlib import Path

import aiohttp
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "scripts" / "volc-config.local.json"
WORK = ROOT / "audio-samples" / "_ssml-test"
SPEAKER = "multi_female_yingyujiaoxue_v3_uranus_bigtts"
MODEL = "doubao-seed-tts-3.0"
URL = f"https://voice.cn-beijing.volces.com/api/v3/text-to-speech/{SPEAKER}/streaming"

CASES = [
    ("H-不标注", "text", "行"),
    ("H-hang2", "ssml", '<speak><phoneme alphabet="py" ph="hang2">行</phoneme></speak>'),
    ("H-xing2", "ssml", '<speak><phoneme alphabet="py" ph="xing2">行</phoneme></speak>'),
    ("H-heng2", "ssml", '<speak><phoneme alphabet="py" ph="heng2">行</phoneme></speak>'),
]


async def synth(session, api_key, text, text_type, out: Path):
    payload = {"text": text, "model_id": MODEL, "enable_subtitle": False,
               "voice_settings": {"speed": 1.0}}
    if text_type == "ssml":
        payload["text_type"] = "ssml"
    headers = {"X-Api-Key": api_key, "X-Api-Request-Id": str(uuid.uuid4()),
               "Content-Type": "application/json", "Accept": "text/event-stream"}
    chunks = []
    async with session.post(URL, headers=headers, json=payload) as resp:
        if resp.status != 200:
            raise RuntimeError(f"HTTP {resp.status}: {(await resp.text())[:200]}")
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
                raise RuntimeError(json.dumps(obj, ensure_ascii=False)[:200])
    if not chunks:
        raise RuntimeError("未收到音频数据")
    out.write_bytes(b"".join(chunks))


def to_wav(mp3: Path, wav: Path, sr=16000):
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", str(mp3), "-ac", "1",
                    "-ar", str(sr), "-sample_fmt", "s16", str(wav)], check=True)
    with wave.open(str(wav), "rb") as w:
        data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64)
    return data / 32768.0, sr


def lpc(x, order=14):
    x = x * np.hamming(len(x))
    r = np.correlate(x, x, mode="full")[len(x) - 1:]
    r = r[:order + 1]
    a = np.zeros(order + 1); a[0] = 1.0; e = r[0]
    for i in range(1, order + 1):
        k = -(r[i] + np.dot(a[1:i], r[i - 1:0:-1])) / e
        a[1:i + 1] = a[1:i + 1] + k * a[i - 1::-1][:i]
        e *= (1 - k * k)
        if e <= 0:
            break
    return a


def formants(sig, sr):
    """取能量最高的一段做 LPC，返回前两个共振峰（Hz）。"""
    win = int(0.04 * sr)
    hop = int(0.01 * sr)
    best, best_e = None, -1
    for i in range(0, max(1, len(sig) - win), hop):
        fr = sig[i:i + win]
        e = float(np.sum(fr ** 2))
        if e > best_e:
            best_e, best = e, fr
    if best is None or best_e <= 0:
        return None
    a = lpc(best, 14)
    roots = np.roots(a)
    roots = [r for r in roots if np.imag(r) >= 0]
    fs = sorted(abs(np.arctan2(np.imag(r), np.real(r))) * sr / (2 * np.pi) for r in roots)
    fs = [f for f in fs if 200 < f < sr / 2 - 200]
    return fs[:3]


async def main():
    WORK.mkdir(parents=True, exist_ok=True)
    api_key = json.loads(CONFIG.read_text(encoding="utf-8"))["apiKey"]
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=120)) as s:
        for name, ttype, text in CASES:
            mp3 = WORK / f"{name}.mp3"
            await synth(s, api_key, text, ttype, mp3)
    print(f"{'样本':<12}{'时长':>7}   F1 / F2 / F3 (Hz)")
    for name, _, _ in CASES:
        sig, sr = to_wav(WORK / f"{name}.mp3", WORK / f"{name}.wav")
        fs = formants(sig, sr) or []
        show = " / ".join(f"{int(f)}" for f in fs[:3])
        print(f"{name:<12}{len(sig)/sr:>7.2f}s   {show}")


if __name__ == "__main__":
    asyncio.run(main())