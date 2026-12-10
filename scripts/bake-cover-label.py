"""按历史批次规则给封面烤「标题+作者」与域名。

规则来自 git 6c40075 的 scripts/cover-fix.py，并用 467 张存量封面实测校准：
- 画布 1120×840（先缩放到这个尺寸再烤字，最后缩 960×720 出 webp，与站内一致）
- 标题：华文楷体 STKAITI.TTF，字号 38（标签 ≤12 字）/ 32（≤18）/ 27（>18）
  白色 93% + 黑色 55% 投影、偏移 (2,2)；实测墨迹左上落在 (44, 21)
- 标签格式：《标题》+ 两个空格 + 作者
- 域名：arial.ttf 字号 30，白色 72% + 黑 45% 投影偏移 (1,1)，右边距 20、底边距 14
"""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = r"D:\weiyun\code\trae\14古诗词网站"
PREV = os.path.join(ROOT, r"preview\cover-dengguanquelou")
KAI = r"C:\Windows\Fonts\STKAITI.TTF"
ARIAL = r"C:\Windows\Fonts\arial.ttf"

W, H = 1120, 840
OUT_W, OUT_H = 960, 720
INK_LEFT, INK_TOP = 24, 19  # 1120 画布上的墨迹左上，与历史批次实测对齐


def title_size(label: str) -> int:
    n = len(label)
    return 38 if n <= 12 else (32 if n <= 18 else 27)


def draw_label(img: Image.Image, label: str) -> Image.Image:
    img = img.convert("RGBA")
    fs = title_size(label)
    f = ImageFont.truetype(KAI, fs)

    # 先量出墨迹偏移，保证墨迹左上精确落在 (44, 21)
    probe = Image.new("L", (10, 10))
    pd = ImageDraw.Draw(probe)
    bbox = pd.textbbox((0, 0), label, font=f)
    x = INK_LEFT - bbox[0]
    y = INK_TOP - bbox[1]

    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.text((x + 2, y + 2), label, font=f, fill=(0, 0, 0, 140))
    img = Image.alpha_composite(img, shadow)
    d = ImageDraw.Draw(img)
    d.text((x, y), label, font=f, fill=(255, 255, 255, 237))

    # 域名
    f2 = ImageFont.truetype(ARIAL, 30)
    b2 = d.textbbox((0, 0), "up999.cn", font=f2)
    dx = img.size[0] - 20 - b2[2]
    dy = img.size[1] - 14 - b2[3]
    sh2 = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh2).text((dx + 1, dy + 1), "up999.cn", font=f2, fill=(0, 0, 0, 115))
    img = Image.alpha_composite(img, sh2)
    ImageDraw.Draw(img).text((dx, dy), "up999.cn", font=f2, fill=(255, 255, 255, 184))
    return img.convert("RGB")


def warm_top(img: Image.Image, strength: float) -> Image.Image:
    """浅色天空下白字读不清时，给顶部约 34% 高度加一层极轻暖色压深（字色不动）。"""
    import numpy as np
    arr = np.asarray(img).astype(np.float32)
    h = arr.shape[0]
    k = np.clip(1 - np.arange(h).reshape(-1, 1) / (h * 0.34), 0, 1) ** 1.4
    a = (k * strength).astype(np.float32)[..., None]
    tint = np.array([146, 118, 82], dtype=np.float32)
    return Image.fromarray((arr * (1 - a) + tint * a).clip(0, 255).astype(np.uint8))


def build(src_png: str, title: str, author: str, dst: str, limit_kb: int = 150, warm: float = 0.0):
    label = f"《{title}》  {author}"
    im = Image.open(src_png).convert("RGB").resize((W, H), Image.LANCZOS)
    if warm > 0:
        im = warm_top(im, warm)
    im = draw_label(im, label)
    out = im.resize((OUT_W, OUT_H), Image.LANCZOS)
    for q in range(92, 70, -1):
        out.save(dst, "WEBP", quality=q, method=6)
        kb = os.path.getsize(dst) / 1024
        if kb <= limit_kb:
            print(os.path.basename(dst), f"{kb:.1f}KB q={q}", out.size, "字号", title_size(label), "标签", label)
            return
    print("仍未达标", dst, f"{kb:.1f}KB")


if __name__ == "__main__":
    build(os.path.join(PREV, "dengguanquelou-cover-B.webp"),
          "登鹳雀楼", "王之涣", os.path.join(PREV, "rule-B-warm.webp"), warm=0.22)