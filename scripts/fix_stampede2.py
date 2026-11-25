"""Stampede Rush Trident - auto-clean version.

1. trim the white border baked into the JPEG
2. cut the RUBY PLAY strip (detected as the white lettering band near the bottom)
3. fill the leftover height at the top with a continuation of the artwork's top edge
4. add the PLAYTECH line, 16 px rounded corners, WebP q90
"""
import json, os
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np

ROOT = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218"
SRC = os.path.join(ROOT, "playtech", "Stampede Rush Trident.jpg")
OUT = os.path.join(ROOT, "output_final")
PREV = os.path.join(ROOT, "preview_final")
W, H = 218, 288
REG = r"C:\Windows\Fonts\arial.ttf"

im = Image.open(SRC).convert("RGB")
a = np.asarray(im, dtype=np.float32)

# --- 1. white border ------------------------------------------------------
lum = a.mean(axis=2)
top = next((y for y in range(int(im.height * 0.2)) if lum[y].mean() < 235), 0)
bot = next((y for y in range(im.height - 1, int(im.height * 0.8), -1) if lum[y].mean() < 235), im.height - 1)
left = next((x for x in range(int(im.width * 0.2)) if lum[:, x].mean() < 235), 0)
right = next((x for x in range(im.width - 1, int(im.width * 0.8), -1) if lum[:, x].mean() < 235), im.width - 1)
art = im.crop((left, top, right + 1, bot + 1))
print("border trimmed:", (left, top, right, bot), "->", art.size)

# --- 2. RUBY PLAY strip ---------------------------------------------------
b = np.asarray(art, dtype=np.float32)
white = (b.min(axis=2) > 200).sum(axis=1)
h = len(white)
band = [y for y in range(int(h * 0.70), h) if white[y] > max(20, b.shape[1] * 0.08)]
if band:
    cut = max(0, min(band) - 6)
    art = art.crop((0, 0, art.width, cut))
    print("ruby play cut at", cut, "of", h, "->", art.size)

# --- 3. scale + top fill --------------------------------------------------
scale = W / art.width
art = art.resize((W, round(art.height * scale)), Image.LANCZOS)
art = art.filter(ImageFilter.UnsharpMask(radius=1.0, percent=55, threshold=3))
pad = H - art.height
print("art", art.size, "pad", pad)

canvas = Image.new("RGB", (W, H))
if pad > 0:
    strip = art.crop((0, 10, W, 22)).resize((W, pad), Image.BICUBIC).filter(ImageFilter.GaussianBlur(9))
    canvas.paste(strip, (0, 0))
canvas.paste(art, (0, max(0, pad)))

# --- 4. brand + rounding --------------------------------------------------
g = Image.new("L", (1, H), 0)
gd = ImageDraw.Draw(g)
y0 = int(H * 0.88)
for y in range(H):
    t = 0.0 if y < y0 else min(1.0, (y - y0) / (H - y0))
    gd.point((0, y), fill=int(255 * (t ** 1.8) * 0.75))
g = g.resize((W, H)).filter(ImageFilter.GaussianBlur(5))
base = tuple(int(v * 0.5) for v in np.asarray(canvas.crop((0, H - 6, W, H)), dtype=np.float32).reshape(-1, 3).mean(axis=0))
canvas = Image.composite(Image.new("RGB", (W, H), base), canvas, g)

d = ImageDraw.Draw(canvas)
f = ImageFont.truetype(REG, 10)
text, tr = "PLAYTECH", 3.4
widths = [d.textlength(c, font=f) for c in text]
x = (W - (sum(widths) + tr * (len(text) - 1))) / 2
for c, ww in zip(text, widths):
    d.text((x, H - 14), c, font=f, fill=(255, 255, 255, 242), anchor="lm")
    x += ww + tr

S = 4
mask = Image.new("L", (W * S, H * S), 0)
ImageDraw.Draw(mask).rounded_rectangle((0, 0, W * S - 1, H * S - 1), radius=16 * S, fill=255)
tile = canvas.convert("RGBA")
tile.putalpha(mask.resize((W, H), Image.LANCZOS))

games = json.load(open(os.path.join(ROOT, "games.json"), encoding="utf-8"))
idx = games.index("Stampede Rush Trident") + 1
name = f"{idx:03d}_stampederushtrident_218x288.webp"
tile.save(os.path.join(OUT, name), format="WEBP", quality=90, method=6, exact=True)
tile.save(os.path.join(PREV, "stampede_v3.png"))
print("saved", name)

