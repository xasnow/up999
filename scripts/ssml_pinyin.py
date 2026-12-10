# -*- coding: utf-8 -*-
"""把诗文 JSON 的拼音直接写成 SSML <phoneme> 标注，彻底替代「换同音字」的做法。

豆包 TTS 3.0 支持 SSML：请求体加 text_type="ssml"，文本放在 <speak> 内，
<phoneme alphabet="py" ph="hang2">行</phoneme>。
约束（2026-12-10 实测）：
  - 标签内只能是纯汉字，不能带标点 → 标点写在标签外
  - 拼音个数必须与标签内汉字数一致，空格分隔，声调用数字 1–4（5 轻声）
"""
from pypinyin import pinyin, Style

PUNCT = "，。？！、；：·…—《》（）“”‘’\"'"
_TONE_MAP = str.maketrans("āáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜü", "aaaaeeeeiiiioooouuuuüüüüü")


def to_numbered(py: str) -> str:
    """pā → pa1；轻声/无调 → 5。"""
    tone = 5
    for ch, n in zip("āáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜ", [1, 2, 3, 4] * 7):
        if ch in py:
            tone = n
            break
    base = py.translate(_TONE_MAP).replace("ü", "v")
    return f"{base}{tone}"


def default_pinyin(ch: str) -> str:
    r = pinyin(ch, style=Style.TONE, heteronym=False, errors=lambda x: [""])
    return r[0][0] if r and r[0] else ""


def line_to_ssml(text: str, line_pinyin: list, annotate_all: bool = False) -> str:
    """把一行诗转成带 phoneme 标注的 SSML 片段（不含 <speak>）。

    annotate_all=True 时整段全部标注；否则只标注「默认读音与目标不一致」的字，
    这样送进模型的文本尽量保持原样，读音只在该改的地方被钉住。
    """
    chars = [c for c in text if c not in PUNCT]
    if len(chars) != len(line_pinyin):
        # 结构不一致就整体不标，保持原文
        return text

    out, buf, pybuf = [], "", []
    idx = 0

    def flush():
        nonlocal buf, pybuf
        if not buf:
            return
        out.append(f'<phoneme alphabet="py" ph="{" ".join(pybuf)}">{buf}</phoneme>')
        buf, pybuf = "", []

    for c in text:
        if c in PUNCT:
            flush()
            out.append(c)
            continue
        want = line_pinyin[idx]
        idx += 1
        need = annotate_all or (default_pinyin(c) != want)
        if need:
            buf += c
            pybuf.append(to_numbered(want))
        else:
            flush()
            out.append(c)
    flush()
    return "".join(out)


def poem_to_ssml(poem: dict, annotate_all: bool = False) -> list:
    """返回按行切好的 SSML 段（每段可直接作为一个 TTS chunk）。"""
    segs = []
    for ln in poem.get("lines", []):
        txt = (ln.get("text") or "").strip()
        if not txt:
            continue
        segs.append(line_to_ssml(txt, ln.get("pinyin") or [], annotate_all))
    return segs


if __name__ == "__main__":
    demo = [("晚见雁行频。", ["wǎn", "jiàn", "yàn", "háng", "pín"]),
            ("将登太行雪满山。", ["jiāng", "dēng", "tài", "háng", "xuě", "mǎn", "shān"])]
    for t, p in demo:
        print(line_to_ssml(t, p))
        print(line_to_ssml(t, p, annotate_all=True))