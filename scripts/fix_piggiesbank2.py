"""Piggies and the Bank - lift the coin block so the bottom is clean purple and the
brand line can sit on a flat background (crisp text), and stitch the background
continuously instead of leaving the hard band."""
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
arr = np.asarray(raw, dtype=np.float32)
alpha = arr[:, :, 3] > 200
h = raw.height
edge = arr[int(h * 0.45):int(h * 0.55), 2:8, :3]
purple = tuple(int(v) for v in np.median(edge.reshape(-1, 3), axis=0))

# continuous purple background behind the cut-out
bg = Image.new("RGB", raw.size)
bd = ImageDraw.Draw(bg)
top_col = tuple(int(v * 0.80) for v in purple)
for y in range(raw.height):
    t = min(1.0, y / (raw.height * 0.55))
    bd.line([(0, y), (raw.width, y)], fill=tuple(int(top_col[i] * (1 - t) + purple[i] * t) for i in range(3)))
flat = bg.copy()
flat.paste(raw, (0, 0), raw)

scale = H / flat.height
art = flat.resize((round(flat.width * scale), H), Image.LANCZOS)
pad = W - art.width
lx = pad // 2
canvas = Image.new("RGB", (W, H), purple)
canvas.paste(art, (lx, 0))
if lx > 0:
    canvas.paste(art.crop((0, 0, 6, H)).transpose(Image.FLIP_LEFT_RIGHT).resize((lx, H)), (0, 0))
if pad - lx > 0:
    canvas.paste(art.crop((art.width - 6, 0, art.width, H)).transpose(Image.FLIP_LEFT_RIGHT).resize((pad - lx, H)), (lx + art.width, 0))
canvas = canvas.filter(ImageFilter.UnsharpMask(radius=1.1, percent=60, threshold=3))

# lift the coin block so a clean purple band is left at the bottom
BAND = 34
COINS_TOP = 214
coins = canvas.crop((0, COINS_TOP, W, H - BAND))
shift = BAND // 2
out = canvas.copy()
# repaint the whole lower area with the background colour sampled above the coins
clean = np.asarray(canvas.crop((0, COINS_TOP - 18, W, COINS_TOP - 6)), dtype=np.float32).reshape(-1, 3)
clean_col = tuple(int(v) for v in np.median(clean, axis=0))
gr = Image.new("L", (1, H), 0)
gd = ImageDraw.Draw(gr)
for y in range(H):
    t = 0.0 if y < COINS_TOP - 20 else min(1.0, (y - (COINS_TOP - 20)) / 60)
    gd.point((0, y), fill=int(255 * t))
gr = gr.resize((W, H)).filter(ImageFilter.GaussianBlur(10))
out = Image.composite(Image.new("RGB", (W, H), clean_col), out, gr)
# feather the top edge of the lifted coin strip so it melts into the field
cmask = Image.new("L", (W, coins.height), 255)
cd = ImageDraw.Draw(cmask)
for y in range(18):
    cd.line([(0, y), (W, y)], fill=int(255 * y / 18))
cmask = cmask.filter(ImageFilter.GaussianBlur(5))
out.paste(coins, (0, COINS_TOP - shift), cmask)
out = out.filter(ImageFilter.UnsharpMask(radius=0.8, percent=40, threshold=2))

# crisp brand on the clean band
d = ImageDraw.Draw(out)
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
tile = out.convert("RGBA")
tile.putalpha(m.resize((W, H), Image.LANCZOS))

games = json.load(open(os.path.join(ROOT, "games.json"), encoding="utf-8"))
idx = games.index("Piggies and the Bank Cash Collect & Link") + 1
name = f"{idx:03d}_piggiesandthebankcashcollectandlink_218x288.webp"
tile.save(os.path.join(OUT, name), format="WEBP", quality=92, method=6, exact=True)
tile.save(os.path.join(PREV, "piggiesbank_v3.png"))
print("saved", name, round(os.path.getsize(os.path.join(OUT, name)) / 1024, 1), "KB")

