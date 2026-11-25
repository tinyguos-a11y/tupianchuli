"""Sakura Fortune - final 218x288 tile: cover crop (no padding), 16px rounded, no bar."""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218\raw\portrait\media.royalpanda.com__sakura-fortune-portrait.jpg"
OUT = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218\final_test"
os.makedirs(OUT, exist_ok=True)
W, H = 218, 288
FONT = r"C:\Windows\Fonts\arialbd.ttf"
TOP = 0            # crop entirely off the bottom: keeps head + title for this poster


def rounded(im, radius=16):
    S = 4
    mask = Image.new("L", (W * S, H * S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, W * S - 1, H * S - 1), radius=radius * S, fill=255)
    out = im.convert("RGBA")
    out.putalpha(mask.resize((W, H), Image.LANCZOS))
    return out


def tag(im, place):
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FONT, 10)
    tr = 2.6
    text = "PLAYTECH"
    widths = [d.textlength(c, font=f) for c in text]
    if place == "top-left":
        x, y = 10, 12
    else:
        x, y = (W - (sum(widths) + tr * (len(text) - 1))) / 2, H - 12
    for c, ww in zip(text, widths):
        d.text((x, y), c, font=f, fill=(255, 255, 255, 250), anchor="lm",
               stroke_width=2, stroke_fill=(0, 0, 0, 150))
        x += ww + tr
    return im


src = Image.open(SRC).convert("RGB")
crop_h = int(round(src.width / (W / H)))
base = src.crop((0, TOP, src.width, TOP + crop_h)).resize((W, H), Image.LANCZOS)
base = base.filter(ImageFilter.UnsharpMask(radius=1.0, percent=55, threshold=3))

variants = {"tag-topleft": tag(base.copy(), "top-left"), "tag-bottom": tag(base.copy(), "bottom")}
for name, im in variants.items():
    t = rounded(im)
    p = os.path.join(OUT, f"sakura-fortune_{name}_218x288.webp")
    t.save(p, format="WEBP", quality=90, method=6, exact=True)
    t.save(p.replace(".webp", ".png"))
    print(f"{name:14s} {t.size} {os.path.getsize(p)/1024:5.1f}KB")

# comparison strip on light + dark
pad = 14
strip = Image.new("RGB", (3 * (W + pad) + pad, 2 * (H + pad) + pad), (247, 247, 249))
dark = Image.new("RGB", strip.size, (16, 18, 24))
for i, key in enumerate(["tag-topleft", "tag-bottom"]):
    t = rounded(variants[key])
    strip.paste(t, (pad + i * (W + pad), pad), t)
    dark.paste(t, (pad + i * (W + pad), pad), t)
# no-tag for reference
plain = rounded(base.copy())
strip.paste(plain, (pad + 2 * (W + pad), pad), plain)
dark.paste(plain, (pad + 2 * (W + pad), pad), plain)
strip.save(os.path.join(OUT, "strip_light.png"))
dark.save(os.path.join(OUT, "strip_dark.png"))
print("ok")
