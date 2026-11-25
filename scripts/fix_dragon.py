"""Dragon Bond icon from the supplied 375x375 art.

A - centre crop on the logo (the agreed rule)
B - keep the whole logo, extend the sunset background up/down (no letter cutting)
Both get the bold PLAYTECH line, 16 px rounding and WebP q90.
"""
import json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218"
NEW = r"C:\Users\neo\.dsh\attachments\v1\objects\c1\c1891a0cb40c643c8b2c7da97c8d31ec285e7b79d9efb95a16d4777b1426b149"
SRC = os.path.join(ROOT, "playtech", "Dragon-Bond.jpg")
OUT = os.path.join(ROOT, "output_final")
PREV = os.path.join(ROOT, "preview_final")
W, H = 218, 288
BOLD = r"C:\Windows\Fonts\arialbd.ttf"

# the freshly supplied art wins over the old file
src_path = NEW if os.path.exists(NEW) else SRC
im = Image.open(src_path).convert("RGB")
print("source", src_path.split(os.sep)[-1], im.size)


def brand(art):
    d = ImageDraw.Draw(art)
    f = ImageFont.truetype(BOLD, 12)
    text, tr = "PLAYTECH", 2.6
    widths = [d.textlength(c, font=f) for c in text]
    x = (W - (sum(widths) + tr * (len(text) - 1))) / 2
    y = H - 13
    for c, ww in zip(text, widths):
        d.text((x + 1, y + 1), c, font=f, fill=(0, 0, 0, 180), anchor="lm")
        d.text((x, y), c, font=f, fill=(255, 255, 255, 250), anchor="lm")
        x += ww + tr
    return art


def circle(art):
    S = 4
    mask = Image.new("L", (W * S, H * S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, W * S - 1, H * S - 1), radius=16 * S, fill=255)
    tile = art.convert("RGBA")
    tile.putalpha(mask.resize((W, H), Image.LANCZOS))
    return tile


# ---------- A: centre crop -------------------------------------------------
scale = max(W / im.width, H / im.height)
a = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
left = (a.width - W) // 2
top = (a.height - H) // 2
a = a.crop((left, top, left + W, top + H)).filter(ImageFilter.UnsharpMask(radius=1.1, percent=60, threshold=3))
A = circle(brand(a))

# ---------- B: whole logo + background extension ---------------------------
scale = W / im.width
b = im.resize((W, round(im.height * scale)), Image.LANCZOS)
pad = H - b.height
canvas = Image.new("RGB", (W, H))
if pad > 0:
    top_pad = pad // 2
    sky = b.crop((0, 0, W, 4)).resize((W, top_pad)).filter(ImageFilter.GaussianBlur(6))
    water = b.crop((0, b.height - 4, W, b.height)).resize((W, pad - top_pad)).filter(ImageFilter.GaussianBlur(6))
    canvas.paste(sky, (0, 0))
    canvas.paste(b, (0, top_pad))
    canvas.paste(water, (0, top_pad + b.height))
else:
    canvas.paste(b, (0, 0))
canvas = canvas.filter(ImageFilter.UnsharpMask(radius=1.1, percent=60, threshold=3))
B = circle(brand(canvas))

games = json.load(open(os.path.join(ROOT, "games.json"), encoding="utf-8"))
idx = games.index("Dragon Bond") + 1
name = f"{idx:03d}_dragonbond_218x288.webp"
B.save(os.path.join(OUT, name), format="WEBP", quality=90, method=6, exact=True)
B.save(os.path.join(PREV, "dragonbond_v2.png"))
A.save(os.path.join(PREV, "dragonbond_v2_crop.png"))
print("saved", name, round(os.path.getsize(os.path.join(OUT, name)) / 1024, 1), "KB")
