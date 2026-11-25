"""Piggies and the Bank - new 768x768 art.

Square -> 3:4 by a centre crop (the logo occupies the middle ~47 % of the width so
nothing is lost), a soft bottom scrim so the brand line stays crisp, 16 px rounding.
"""
import json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218"
SRC = r"C:\Users\neo\.dsh\attachments\v1\objects\56\5615945b73c0083b65fc071c5a5b6ec7e3d24fe912f1fe03b33ef0d116000ff5"
PREV = os.path.join(ROOT, "preview_final")
OUT = os.path.join(ROOT, "output_final")
W, H = 218, 288
BOLD = r"C:\Windows\Fonts\arialbd.ttf"

im = Image.open(SRC).convert("RGB")
print("source", im.size)

scale = max(W / im.width, H / im.height)
art = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
left = (art.width - W) // 2
art = art.crop((left, 0, left + W, H))
art = art.filter(ImageFilter.UnsharpMask(radius=1.0, percent=55, threshold=3))

# soft scrim behind the brand line (keeps the text crisp, no hard bar)
scrim = Image.new("L", (1, H), 0)
sd = ImageDraw.Draw(scrim)
y0 = H - 40
for y in range(H):
    t = 0.0 if y < y0 else min(1.0, (y - y0) / (H - y0))
    sd.point((0, y), fill=int(255 * (t ** 1.5) * 0.62))
scrim = scrim.resize((W, H)).filter(ImageFilter.GaussianBlur(6))
art = Image.composite(Image.new("RGB", (W, H), (12, 8, 14)), art, scrim)

d = ImageDraw.Draw(art)
f = ImageFont.truetype(BOLD, 13)
text, tr = "PLAYTECH", 2.8
widths = [d.textlength(c, font=f) for c in text]
x = (W - (sum(widths) + tr * (len(text) - 1))) / 2
for c, ww in zip(text, widths):
    d.text((x, H - 15), c, font=f, fill=(255, 255, 255, 252), anchor="lm")
    x += ww + tr

S = 4
m = Image.new("L", (W * S, H * S), 0)
ImageDraw.Draw(m).rounded_rectangle((0, 0, W * S - 1, H * S - 1), radius=16 * S, fill=255)
tile = art.convert("RGBA")
tile.putalpha(m.resize((W, H), Image.LANCZOS))

games = json.load(open(os.path.join(ROOT, "games.json"), encoding="utf-8"))
idx = games.index("Piggies and the Bank Cash Collect & Link") + 1
name = f"{idx:03d}_piggiesandthebankcashcollectandlink_218x288.webp"
tile.save(os.path.join(OUT, name), format="WEBP", quality=92, method=6, exact=True)
tile.save(os.path.join(PREV, "piggiesbank_v5.png"))
print("saved", name, round(os.path.getsize(os.path.join(OUT, name)) / 1024, 1), "KB")
