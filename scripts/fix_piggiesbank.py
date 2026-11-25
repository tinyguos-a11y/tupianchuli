"""Piggies and the Bank Cash Collect & Link (232x347, RGBA rounded card).

Flatten onto the card's own purple, scale to the tile height and close the small
width gap by mirroring the edges, then add the bold brand line.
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

raw = Image.open(SRC).convert("RGBA")
print("source", raw.size)

# background colour: the card's purple, sampled from the mid-left edge
arr = np.asarray(raw, dtype=np.float32)
alpha = arr[:, :, 3] > 200
h, w = alpha.shape
left_edge = arr[int(h * 0.45):int(h * 0.55), 2:8, :3][alpha[int(h * 0.45):int(h * 0.55), 2:8]]
purple = tuple(int(v) for v in np.median(left_edge.reshape(-1, 3), axis=0))
print("card colour", purple)

# vertical purple gradient behind the cut-out pig, matching the card underneath
bg = Image.new("RGB", raw.size)
bd = ImageDraw.Draw(bg)
top_col = tuple(int(v * 0.78) for v in purple)
for y in range(raw.height):
    t = min(1.0, y / (raw.height * 0.6))
    bd.line([(0, y), (raw.width, y)], fill=tuple(int(top_col[i] * (1 - t) + purple[i] * t) for i in range(3)))
flat = bg.copy()
flat.paste(raw, (0, 0), raw)

scale = H / flat.height
art = flat.resize((round(flat.width * scale), H), Image.LANCZOS)
print("scaled", art.size)
pad = W - art.width
lx = pad // 2

canvas = Image.new("RGB", (W, H), purple)
canvas.paste(art, (lx, 0))
if lx > 0:
    lb = art.crop((0, 0, 6, H)).transpose(Image.FLIP_LEFT_RIGHT)
    canvas.paste(lb.resize((lx, H), Image.LANCZOS), (0, 0))
if pad - lx > 0:
    rb = art.crop((art.width - 6, 0, art.width, H)).transpose(Image.FLIP_LEFT_RIGHT)
    canvas.paste(rb.resize((pad - lx, H), Image.LANCZOS), (lx + art.width, 0))
canvas = canvas.filter(ImageFilter.UnsharpMask(radius=1.1, percent=60, threshold=3))

d = ImageDraw.Draw(canvas)
f = ImageFont.truetype(BOLD, 12)
text, tr = "PLAYTECH", 2.6
widths = [d.textlength(c, font=f) for c in text]
x = (W - (sum(widths) + tr * (len(text) - 1))) / 2
for c, ww in zip(text, widths):
    d.text((x + 1, H - 11), c, font=f, fill=(0, 0, 0, 180), anchor="lm")
    d.text((x, H - 12), c, font=f, fill=(255, 255, 255, 250), anchor="lm")
    x += ww + tr

S = 4
m = Image.new("L", (W * S, H * S), 0)
ImageDraw.Draw(m).rounded_rectangle((0, 0, W * S - 1, H * S - 1), radius=16 * S, fill=255)
tile = canvas.convert("RGBA")
tile.putalpha(m.resize((W, H), Image.LANCZOS))

games = json.load(open(os.path.join(ROOT, "games.json"), encoding="utf-8"))
idx = games.index("Piggies and the Bank Cash Collect & Link") + 1
name = f"{idx:03d}_piggiesandthebankcashcollectandlink_218x288.webp"
tile.save(os.path.join(OUT, name), format="WEBP", quality=90, method=6, exact=True)
tile.save(os.path.join(PREV, "piggiesbank_v2.png"))
print("saved", name, round(os.path.getsize(os.path.join(OUT, name)) / 1024, 1), "KB")

