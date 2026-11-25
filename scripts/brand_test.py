"""Brand line styled like the supplied reference: small, light, wide-tracked caps
sitting on a soft gradient fade at the bottom of the art (no solid bar)."""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np

SRC = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218\raw\portrait\media.royalpanda.com__sakura-fortune-portrait.jpg"
OUT = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218\final_test2"
os.makedirs(OUT, exist_ok=True)
W, H = 218, 288
REG = r"C:\Windows\Fonts\arial.ttf"
BOLD = r"C:\Windows\Fonts\arialbd.ttf"
BRAND = "PLAYTECH"


def rounded(im, radius=16):
    S = 4
    mask = Image.new("L", (W * S, H * S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, W * S - 1, H * S - 1), radius=radius * S, fill=255)
    out = im.convert("RGBA")
    out.putalpha(mask.resize((W, H), Image.LANCZOS))
    return out


def tracked(d, x, y, text, font, fill, tr, anchor_y="lm"):
    widths = [d.textlength(c, font=font) for c in text]
    for c, w in zip(text, widths):
        d.text((x, y), c, font=font, fill=fill, anchor=anchor_y)
        x += w + tr
    return sum(widths) + tr * (len(text) - 1)


def build(fade=True, weight="regular", size=10, tr=3.2, name="v1"):
    src = Image.open(SRC).convert("RGB")
    crop_h = int(round(src.width / (W / H)))
    im = src.crop((0, 0, src.width, crop_h)).resize((W, H), Image.LANCZOS)
    im = im.filter(ImageFilter.UnsharpMask(radius=1.0, percent=55, threshold=3))

    if fade:
        # colour taken from the artwork's own bottom edge, darkened
        arr = np.asarray(im.crop((0, int(H * 0.92), W, H)), dtype=np.float32).reshape(-1, 3)
        base = np.clip(arr.mean(axis=0) * 0.45, 12, 255).astype(int)
        base = tuple(int(v) for v in base)
        g = Image.new("L", (1, H), 0)
        gd = ImageDraw.Draw(g)
        y0 = int(H * 0.66)
        for y in range(H):
            t = 0.0 if y < y0 else min(1.0, (y - y0) / (H - y0))
            gd.point((0, y), fill=int(255 * (t ** 1.25) * 0.88))
        g = g.resize((W, H)).filter(ImageFilter.GaussianBlur(6))
        im = Image.composite(Image.new("RGB", (W, H), base), im, g)

    d = ImageDraw.Draw(im)
    font = ImageFont.truetype(BOLD if weight == "bold" else REG, size)
    widths = [d.textlength(c, font=font) for c in BRAND]
    total = sum(widths) + tr * (len(BRAND) - 1)
    x = (W - total) / 2
    y = H - 14
    for c, w in zip(BRAND, widths):
        d.text((x, y), c, font=font, fill=(255, 255, 255, 238), anchor="lm")
        x += w + tr

    tile = rounded(im)
    p = os.path.join(OUT, f"sakura_{name}.webp")
    tile.save(p, format="WEBP", quality=90, method=6, exact=True)
    tile.save(p.replace(".webp", ".png"))
    print(f"{name:22s} fade={fade} weight={weight:7s} size={size} tr={tr}  {os.path.getsize(p)/1024:5.1f}KB")
    return tile


variants = [
    build(True, "regular", 10, 3.2, "A_fade_regular"),
    build(True, "regular", 11, 3.8, "B_fade_regular_l"),
    build(False, "regular", 10, 3.2, "C_nofade_regular"),
    build(True, "bold", 10, 3.2, "D_fade_bold"),
]
pad = 12
sheet = Image.new("RGB", (4 * (W + pad) + pad, H + 2 * pad), (247, 247, 249))
dark = Image.new("RGB", sheet.size, (16, 18, 24))
for i, t in enumerate(variants):
    x = pad + i * (W + pad)
    sheet.paste(t, (x, pad), t)
    dark.paste(t, (x, pad), t)
combo = Image.new("RGB", (sheet.width, sheet.height * 2), (255, 255, 255))
combo.paste(sheet, (0, 0)); combo.paste(dark, (0, sheet.height))
combo.save(os.path.join(OUT, "compare.png"))
print("ok")
