"""Stampede Rush Trident - final treatment per the latest markup:

  * trim the white border
  * crop the surplus off the TOP so the art fills 218x288 exactly
  * paint the bottom strip in its own background colour (covers RUBY PLAY)
  * write a BOLD PLAYTECH on that strip
"""
import json, os
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np

ROOT = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218"
SRC = os.path.join(ROOT, "playtech", "Stampede Rush Trident.jpg")
OUT = os.path.join(ROOT, "output_final")
PREV = os.path.join(ROOT, "preview_final")
W, H = 218, 288
RATIO = W / H
BOLD = r"C:\Windows\Fonts\arialbd.ttf"

im = Image.open(SRC).convert("RGB")
a = np.asarray(im, dtype=np.float32)
lum = a.mean(axis=2)

# --- white border ---------------------------------------------------------
top = next((y for y in range(int(im.height * 0.2)) if lum[y].mean() < 235), 0)
bot = next((y for y in range(im.height - 1, int(im.height * 0.8), -1) if lum[y].mean() < 235), im.height - 1)
left = next((x for x in range(int(im.width * 0.2)) if lum[:, x].mean() < 235), 0)
right = next((x for x in range(im.width - 1, int(im.width * 0.8), -1) if lum[:, x].mean() < 235), im.width - 1)
art = im.crop((left, top, right + 1, bot + 1))
print("border:", (left, top, right, bot), "->", art.size)

# --- crop the surplus off the top ----------------------------------------
target_h = int(round(art.width / RATIO))
if art.height > target_h:
    art = art.crop((0, art.height - target_h, art.width, art.height))
    print("top cropped to", art.size)
elif art.height < target_h:
    print("art shorter than target, pad needed", target_h - art.height)

art = art.resize((W, H), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1.0, percent=55, threshold=3))

# --- locate the white vendor lettering in the scaled tile ----------------
b = np.asarray(art, dtype=np.float32)
white_rows = [y for y in range(int(H * 0.75), H) if (b[y].min(axis=1) > 195).sum() > W * 0.10]
print("vendor text rows:", white_rows[:3], "...", white_rows[-3:] if white_rows else None)

strip_top = (min(white_rows) - 5) if white_rows else int(H * 0.88)
strip_top = max(int(H * 0.80), strip_top)

# rebuild the strip from the single clean row just above it (keeps the horizontal gradient)
band_h = H - strip_top
row = art.crop((0, strip_top, W, strip_top + 2))
patch = row.resize((W, band_h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(2))
art.paste(patch, (0, strip_top))
print("strip rebuilt; height", band_h)

d = ImageDraw.Draw(art)

# --- bold brand -----------------------------------------------------------
f = ImageFont.truetype(BOLD, 12)
text, tr = "PLAYTECH", 2.6
widths = [d.textlength(c, font=f) for c in text]
x = (W - (sum(widths) + tr * (len(text) - 1))) / 2
y = strip_top + (H - strip_top) / 2 + 1
for c, ww in zip(text, widths):
    d.text((x, y), c, font=f, fill=(255, 255, 255, 245), anchor="lm")
    x += ww + tr

S = 4
mask = Image.new("L", (W * S, H * S), 0)
ImageDraw.Draw(mask).rounded_rectangle((0, 0, W * S - 1, H * S - 1), radius=16 * S, fill=255)
tile = art.convert("RGBA")
tile.putalpha(mask.resize((W, H), Image.LANCZOS))

games = json.load(open(os.path.join(ROOT, "games.json"), encoding="utf-8"))
idx = games.index("Stampede Rush Trident") + 1
name = f"{idx:03d}_stampederushtrident_218x288.webp"
tile.save(os.path.join(OUT, name), format="WEBP", quality=90, method=6, exact=True)
tile.save(os.path.join(PREV, "stampede_v4.png"))
print("saved", name, round(os.path.getsize(os.path.join(OUT, name)) / 1024, 1), "KB")



