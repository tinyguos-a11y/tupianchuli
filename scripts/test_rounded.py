"""Test tile: rounded corners + solid dark provider bar. One game, three variants."""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np

SRC = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218\raw\portrait\media.royalpanda.com__sakura-fortune-portrait.jpg"
BASE = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218"
OUT = os.path.join(BASE, "test")
os.makedirs(OUT, exist_ok=True)
W, H = 218, 288
FONT = r"C:\Windows\Fonts\arialbd.ttf"
BAR = (16, 13, 10)          # warm near-black
BOTTOM_TRIM = 0.08


def widen(im, width, height):
    w = max(1, round(im.width * height / im.height))
    art = im.resize((w, height), Image.LANCZOS)
    if w == width:
        return art
    if w > width:
        left = (w - width) // 2
        return art.crop((left, 0, left + width, height))
    pad = width - w
    canvas = Image.new("RGB", (width, height))
    canvas.paste(art, (pad // 2, 0))
    lcol = art.crop((0, 0, 3, height)).resize((pad // 2 + 1, height), Image.BICUBIC).filter(ImageFilter.GaussianBlur(3))
    rcol = art.crop((w - 3, 0, w, height)).resize((pad - pad // 2 + 1, height), Image.BICUBIC).filter(ImageFilter.GaussianBlur(3))
    canvas.paste(lcol, (0, 0))
    canvas.paste(rcol, (w + pad // 2 - 1, 0))
    return canvas


src = Image.open(SRC).convert("RGB")
src = src.crop((0, 0, src.width, int(src.height * (1 - BOTTOM_TRIM))))
art = widen(src, W, H).filter(ImageFilter.UnsharpMask(radius=1.0, percent=50, threshold=3))


def rounded(im, radius):
    S = 4
    mask = Image.new("L", (W * S, H * S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, W * S - 1, H * S - 1), radius=radius * S, fill=255)
    mask = mask.resize((W, H), Image.LANCZOS)
    out = im.convert("RGBA")
    out.putalpha(mask)
    return out


def build(radius, bar_h, label):
    canvas = art.copy()
    d = ImageDraw.Draw(canvas)
    d.rectangle((0, H - bar_h, W, H), fill=BAR)
    # hairline above the bar
    d.line([(0, H - bar_h), (W, H - bar_h)], fill=(255, 255, 255, 26), width=1)

    f = ImageFont.truetype(FONT, 10)
    tr = 2.6
    text = "PLAYTECH"
    widths = [d.textlength(c, font=f) for c in text]
    total = sum(widths) + tr * (len(text) - 1)
    x = (W - total) / 2
    y = H - bar_h / 2 + 0.5
    for c, ww in zip(text, widths):
        d.text((x, y), c, font=f, fill=(255, 255, 255, 235), anchor="lm")
        x += ww + tr

    tile = rounded(canvas, radius)
    p = os.path.join(OUT, f"sakura-fortune_{label}.webp")
    tile.save(p, format="WEBP", quality=90, method=6, exact=True)
    tile.save(p.replace(".webp", ".png"))
    print(f"{label:22s} r={radius:2d} bar={bar_h:2d}  {os.path.getsize(p)/1024:5.1f}KB")
    return tile


variants = [(12, 28, "A_r12_bar28"), (16, 32, "B_r16_bar32"), (22, 36, "C_r22_bar36")]
tiles = [build(*v) for v in variants]

# comparison sheet on two backgrounds (light + dark) to check the cut corners
pad = 14
sheet = Image.new("RGB", (len(tiles) * (W + pad) + pad, H + pad * 2 + 18), (245, 245, 247))
d = ImageDraw.Draw(sheet)
f = ImageFont.truetype(FONT, 11)
for i, t in enumerate(tiles):
    x = pad + i * (W + pad)
    sheet.paste(t, (x, pad), t)
    d.text((x, H + pad + 4), ["A  r12 / bar28", "B  r16 / bar32", "C  r22 / bar36"][i], font=f, fill=(40, 40, 45))
sheet.save(os.path.join(OUT, "compare.png"))

dark = Image.new("RGB", sheet.size, (18, 20, 26))
for i, t in enumerate(tiles):
    x = pad + i * (W + pad)
    dark.paste(t, (x, pad), t)
dark.save(os.path.join(OUT, "compare_dark.png"))
print("sheets written")
