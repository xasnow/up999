"""本地离线朗读：用 Windows SAPI 中文音色合成，零成本，不联网。
用法：
  python scripts/local-sapi-tts.py --slug pipaxing --voice female|male --rate 0 [--no-fix]
输出：audio-samples/_local/{slug}-{voice}.wav / .mp3
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

VOICES = {
    "female": "Microsoft Huihui Desktop",
    "female2": "Microsoft Yaoyao",
    "male": "Microsoft Kangkang",
}


def build_text(slug: str, do_fix: bool) -> str:
    data = json.loads((ROOT / "src" / "data" / "poems" / f"{slug}.json").read_text(encoding="utf-8"))
    parts = [data.get("title", ""), data.get("author", "")]
    for line in data.get("lines", []):
        text = line.get("text", "")
        pinyin = line.get("pinyin", [])
        if do_fix and pinyin:
            from pron_fix import fix_line
            text, _ = fix_line(text, pinyin)
        parts.append(text)
    return "\n".join(p for p in parts if p).strip()


def synth(text_path: Path, voice: str, rate: int, out_wav: Path) -> None:
    ps = f"""
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$s.SelectVoice("{voice}")
$s.Rate = {rate}
$t = Get-Content -LiteralPath "{text_path}" -Raw -Encoding UTF8
$s.SetOutputToWaveFile("{out_wav}")
$s.Speak($t)
$s.Dispose()
"""
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"synth failed: {r.stderr}")


def to_mp3(wav: Path, mp3: Path) -> None:
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [ff, "-y", "-i", str(wav), "-ac", "1", "-ar", "24000", "-b:a", "64k", str(mp3)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(r.stderr[-300:])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug", required=True)
    ap.add_argument("--voice", default="female")
    ap.add_argument("--rate", type=int, default=0)
    ap.add_argument("--no-fix", action="store_true")
    a = ap.parse_args()

    outdir = ROOT / "audio-samples" / "_local"
    outdir.mkdir(parents=True, exist_ok=True)
    text = build_text(a.slug, not a.no_fix)
    tag = f"{a.voice}-r{a.rate}" + ("-nofix" if a.no_fix else "")
    txt = outdir / f"{a.slug}-{tag}.txt"
    txt.write_text(text, encoding="utf-8")
    wav = outdir / f"{a.slug}-{tag}.wav"
    mp3 = outdir / f"{a.slug}-{tag}.mp3"
    synth(txt, VOICES[a.voice], a.rate, wav)
    to_mp3(wav, mp3)
    print(f"{a.slug} {a.voice} rate={a.rate} 字数={len(text.replace(chr(10), ''))} -> {mp3} ({mp3.stat().st_size // 1024}KB)")


if __name__ == "__main__":
    main()
