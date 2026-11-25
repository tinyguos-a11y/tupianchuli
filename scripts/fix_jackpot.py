"""Jackpot Bells 10000 - art already carries the PLAYTECH mark, so no brand line is
added and nothing is trimmed off the bottom."""
import os
from PIL import Image, ImageDraw, ImageFilter

ROOT = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218"
SRC = os.path.join(ROOT, "playtech", "Jackpot Bells 10000.jpg")
OUT = os.path.join(ROOT, "output_final")
PREV = os.path.join(ROOT, "preview_final")
W, H = 218, 288

src = Image.open(SRC).convert("RGB")
print("source", src.size)

# scale to cover 218x288 with the least possible loss
s_h = H / src.height
s_w = W / src.width
scale = max(s_h, s_w)
art = src.resize((round(src.width * scale), round(src.height * scale)), Image.LANCZOS)
left = (art.width - W) // 2
top = (art.height - H) // 2
art = art.crop((left, top, left + W, top + H))
art = art.filter(ImageFilter.UnsharpMask(radius=1.0, percent=55, threshold=3))

S = 4
mask = Image.new("L", (W * S, H * S), 0)
ImageDraw.Draw(mask).rounded_rectangle((0, 0, W * S - 1, H * S - 1), radius=16 * S, fill=255)
tile = art.convert("RGBA")
tile.putalpha(mask.resize((W, H), Image.LANCZOS))

p = os.path.join(OUT, "001_jackpotbells10000_218x288.webp")
tile.save(p, format="WEBP", quality=90, method=6, exact=True)
tile.save(os.path.join(PREV, "jackpot_bells_v2.png"))
print("saved", p, os.path.getsize(p) / 1024, "KB", tile.size, tile.mode)
