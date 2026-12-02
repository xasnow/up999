# -*- coding: utf-8 -*-
"""按诗文 JSON 的人工拼音，自动校正送进 TTS 的朗读文本。

原理：TTS 只吃汉字，多音字默认读音未必等于诗文要读的音。
       这里逐字比对「JSON 拼音」与「该字默认读音」，不一致时换成
       一个默认读音就等于目标读音的同音字（只影响发音，不影响语义理解）。

用法（供 gen-audio-long.py 调用）：
    from pron_fix import fix_line
    fixed = fix_line("家在虾蟆陵下住，", ["jiā","zài","há","ma","líng","xià","zhù"])
"""
import json
from collections import Counter
from functools import lru_cache
from pathlib import Path

from pypinyin import pinyin, Style

ROOT = Path(__file__).resolve().parent.parent
POEMS = ROOT / "src" / "data" / "poems"
PUNCT = "，。？！、；：·…—《》（）“”‘’\"'"

# 连绵词/古音：字级替换无解，直接整词改写（左→右）
PHRASE_OVERRIDE = {
    "虾蟆": "蛤蟆",      # há ma（虾默认 xiā）
    "嘲哳": "招喳",      # zhāo zhā（嘲默认 cháo、哳生僻）
    "呕哑": "欧哑",      # ōu yā（呕默认 ǒu）
    "钿头": "店头",      # diàn
}

_TONE_MAP = str.maketrans("āáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜü", "aaaaeeeeiiiioooouuuuüüüüü")

# 这几类字找不到「常用同音字」可用，强行替换只会换出生僻字，故交给 TTS 上下文自行判断，
# 由人工试听复核（白发 fà、参差 cēn cī、擘 bò）
PROTECT_CHARS = set("发参差擘")


def _base(s: str) -> str:
    return s.translate(_TONE_MAP).lower()


@lru_cache(maxsize=None)
def _readings(ch: str) -> tuple:
    """单字的所有读音（含多音），小写带声调。"""
    r = pinyin(ch, style=Style.TONE, heteronym=True, errors=lambda x: [""])
    return tuple(x for x in (r[0] if r else [] if False else r[0]) if x)


@lru_cache(maxsize=None)
def default_reading(ch: str) -> str:
    r = pinyin(ch, style=Style.TONE, heteronym=False, errors=lambda x: [""])
    return r[0][0] if r and r[0] else ""


@lru_cache(maxsize=1)
def _corpus_chars() -> Counter:
    cc = Counter()
    for f in POEMS.glob("*.json"):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        for ln in d.get("lines", []):
            for c in ln["text"]:
                if c not in PUNCT:
                    cc[c] += 1
    return cc


@lru_cache(maxsize=1)
def _homophone_index() -> dict:
    """目标读音 -> 候选汉字。语料里出现过的常用字优先，其次退到基本汉字区里的单读音字。"""
    idx = {}
    corpus = _corpus_chars()
    for ch, freq in corpus.items():
        rd = default_reading(ch)
        if rd:
            idx.setdefault(rd, []).append((2, freq, ch))
    # 扩展池：CJK 基本区 + GB2312 常用字 + 单读音字（避免换出生僻字让模型跳过或读错）
    try:
        from pypinyin.pinyin_dict import pinyin_dict  # type: ignore
        for code, readings in pinyin_dict.items():
            cp = int(code)
            if not (0x4E00 <= cp <= 0x9FFF):
                continue
            if "," in readings:
                continue
            ch = chr(cp)
            if ch in corpus:
                continue
            try:
                ch.encode("gb2312")
            except UnicodeEncodeError:
                continue
            rd = readings.strip()
            if rd:
                idx.setdefault(rd, []).append((1, 0, ch))
    except Exception:
        pass
    for k in idx:
        idx[k].sort(key=lambda t: (t[0], t[1]), reverse=True)
    return idx


def _pick(target: str, avoid: set, original: str) -> str | None:
    cands = _homophone_index().get(target, [])
    for _, _, ch in cands:
        if ch == original or ch in avoid:
            continue
        if default_reading(ch) == target and len(_readings(ch)) <= 1:
            return ch
    return None


def fix_line(text: str, line_pinyin: list, protect: set | None = None) -> tuple[str, list]:
    """返回 (校正后文本, 替换记录)。"""
    out, log = text, []
    for k, v in PHRASE_OVERRIDE.items():
        if k in out:
            out = out.replace(k, v)
            log.append(f"{k}->{v}（词）")

    chars = [c for c in out if c not in PUNCT]
    if len(chars) != len(line_pinyin):
        return out, log  # 结构不一致则不改

    idx = 0
    new_chars = []
    for c in out:
        if c in PUNCT:
            new_chars.append(c)
            continue
        want = line_pinyin[idx]
        idx += 1
        got = default_reading(c)
        if got == want or c in PROTECT_CHARS:
            new_chars.append(c)
            continue
        if c in "不一" and _base(got) == _base(want):
            new_chars.append(c)
            continue
        sub = _pick(want, protect or set(), c)
        if sub:
            new_chars.append(sub)
            log.append(f"{c}({got})->{sub}({want})")
        else:
            new_chars.append(c)
    return "".join(new_chars), log


def check_match(text: str, line_pinyin: list) -> float:
    """校正后文本的默认读音与目标读音的一致率。"""
    chars = [c for c in text if c not in PUNCT]
    if len(chars) != len(line_pinyin):
        return 0.0
    ok = sum(1 for c, w in zip(chars, line_pinyin) if default_reading(c) == w)
    return ok / max(1, len(chars))
