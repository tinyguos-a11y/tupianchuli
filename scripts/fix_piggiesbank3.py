"""Piggies and the Bank - rebuilt on a seamless purple field.

 * one continuous purple gradient background (no card edge, no bands)
 * the pig cut-out pasted on top with its own alpha
 * the coin strip faded into the field at the bottom
 * crisp PLAYTECH on clean purple
"""
import json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218"
SRC = r"C:\Users\neo\.dsh\attachments\v1\objects\69\695106afcd22bd21fd85e7a605ff417fa5e1b59695497aed071381ae0b1f5dfc"
PREV = os.path.join(ROOT, "preview_final")
OUT = os.path.join(ROOT, "output_final")
W, H = 218, 288
BOLD = r"C:\Windows\Fonts\arialbd.ttf"

src = Image.open(SRC).convert("RGBA")
sw, sh = src.size
arr = np.asarray(src, dtype=np.float32)
purple = tuple(int(v) for v in np.median(arr[int(sh * 0.45):int(sh * 0.55), 2:8, :3].reshape(-1, 3), axis=0))
light = tuple(min(255, int(v * 1.06)) for v in purple)
dark = tuple(int(v * 0.82) for v in purple)

# 1. background
canvas = Image.new("RGB", (W, H))
d = ImageDraw.Draw(canvas)
for y in range(H):
    t = y / (H - 1)
    d.line([(0, y), (W, y)], fill=tuple(int(dark[i] * (1 - t) + light[i] * t) for i in range(3)))

# 2. pig + logo block (top 62 % of the art, carries its own alpha)
pig = src.crop((0, 0, sw, int(sh * 0.63)))
pw = int(W * 1.02)
ph = round(pig.height * pw / pig.width)
pig = pig.resize((pw, ph), Image.LANCZOS)
canvas.paste(pig, ((W - pw) // 2, -6), pig)

# 3. coin strip, faded into the field
coins = src.crop((0, int(sh * 0.78), sw, sh))
cw = W
ch = round(coins.height * cw / coins.width)
coins = coins.resize((cw, ch), Image.LANCZOS).convert("RGBA")
fade = Image.new("L", (cw, ch), 255)
fd = ImageDraw.Draw(fade)
for y in range(int(ch * 0.35)):
    fd.line([(0, y), (cw, y)], fill=int(255 * y / (ch * 0.35)))
fade = fade.filter(ImageFilter.GaussianBlur(4))
coins.putalpha(Image.composite(coins.getchannel("A"), Image.new("L", (cw, ch), 0), fade))
canvas.paste(coins, (0, H - ch + 4), coins)

# 4. brand
d = ImageDraw.Draw(canvas)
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
tile = canvas.convert("RGBA")
tile.putalpha(m.resize((W, H), Image.LANCZOS))

games = json.load(open(os.path.join(ROOT, "games.json"), encoding="utf-8"))
idx = games.index("Piggies and the Bank Cash Collect & Link") + 1
name = f"{idx:03d}_piggiesandthebankcashcollectandlink_218x288.webp"
tile.save(os.path.join(OUT, name), format="WEBP", quality=92, method=6, exact=True)
tile.save(os.path.join(PREV, "piggiesbank_v4.png"))
print("saved", name, round(os.path.getsize(os.path.join(OUT, name)) / 1024, 1), "KB")
