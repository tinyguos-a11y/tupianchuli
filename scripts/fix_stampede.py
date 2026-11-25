"""Stampede Rush Trident - per the annotation:
   * drop the RUBY PLAY band at the bottom
   * fill the leftover height at the top with a background-matched colour
   * add our PLAYTECH line at the bottom
"""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np

ROOT = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218"
SRC = os.path.join(ROOT, "playtech", "Stampede Rush Trident.jpg")
OUT = os.path.join(ROOT, "output_final")
PREV = os.path.join(ROOT, "preview_final")
W, H = 218, 288
REG = r"C:\Windows\Fonts\arial.ttf"

src = Image.open(SRC).convert("RGB")
print("source", src.size)

# cut the RUBY PLAY strip (it sits in the bottom ~10 %)
art = src.crop((0, 0, src.width, int(src.height * 0.856)))
print("after crop", art.size)

# scale to the tile width, then fill the remaining height at the top
scale = W / art.width
art = art.resize((W, round(art.height * scale)), Image.LANCZOS)
art = art.filter(ImageFilter.UnsharpMask(radius=1.0, percent=55, threshold=3))
pad = H - art.height
print("art", art.size, "top pad", pad)

canvas = Image.new("RGB", (W, H))
strip = art.crop((0, 0, W, 4)).resize((W, pad), Image.BICUBIC).filter(ImageFilter.GaussianBlur(7))
canvas.paste(strip, (0, 0))
canvas.paste(art, (0, pad))

# subtle fade so the brand line stays readable on the artwork's bottom
g = Image.new("L", (1, H), 0)
gd = ImageDraw.Draw(g)
y0 = int(H * 0.87)
for y in range(H):
    t = 0.0 if y < y0 else min(1.0, (y - y0) / (H - y0))
    gd.point((0, y), fill=int(255 * (t ** 2.0) * 0.80))
g = g.resize((W, H)).filter(ImageFilter.GaussianBlur(6))
base = tuple(int(v * 0.55) for v in np.asarray(canvas.crop((0, H - 6, W, H)), dtype=np.float32).reshape(-1, 3).mean(axis=0))
canvas = Image.composite(Image.new("RGB", (W, H), base), canvas, g)

d = ImageDraw.Draw(canvas)
f = ImageFont.truetype(REG, 10)
text, tr = "PLAYTECH", 3.4
widths = [d.textlength(c, font=f) for c in text]
x = (W - (sum(widths) + tr * (len(text) - 1))) / 2
for c, ww in zip(text, widths):
    d.text((x, H - 14), c, font=f, fill=(255, 255, 255, 240), anchor="lm")
    x += ww + tr

S = 4
mask = Image.new("L", (W * S, H * S), 0)
ImageDraw.Draw(mask).rounded_rectangle((0, 0, W * S - 1, H * S - 1), radius=16 * S, fill=255)
tile = canvas.convert("RGBA")
tile.putalpha(mask.resize((W, H), Image.LANCZOS))

name = "026_stampederushtrident_218x288.webp"
import json
games = json.load(open(os.path.join(ROOT, "games.json"), encoding="utf-8"))
idx = games.index("Stampede Rush Trident") + 1
name = f"{idx:03d}_stampederushtrident_218x288.webp"
p = os.path.join(OUT, name)
tile.save(p, format="WEBP", quality=90, method=6, exact=True)
tile.save(os.path.join(PREV, "stampede_v2.png"))
print("saved", name, os.path.getsize(p) / 1024, "KB")

