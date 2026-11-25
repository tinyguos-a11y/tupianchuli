"""FashionTV: stitch the top of the art to the logo block, dropping the middle band.

The seam is placed inside the dark gown/background zone and feathered so the join
reads as a normal continuation.
"""
import json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218"
SRC = r"C:\Users\neo\.dsh\attachments\v1\objects\6e\6ecd96dd71457bee609d813d0f9109664eee70395f9761e545745f1037d697e4"
PREV = os.path.join(ROOT, "preview_final")
OUT = os.path.join(ROOT, "output_final")
W, H = 218, 288
BOLD = r"C:\Windows\Fonts\arialbd.ttf"

im = Image.open(SRC).convert("RGB")
a = np.asarray(im, dtype=np.float32).mean(axis=2)
rows = [y for y in range(im.height) if a[y].std() > 12]
cols = [x for x in range(im.width) if a[:, x].std() > 12]
inner = im.crop((min(cols) + 8, min(rows) + 10, max(cols) - 8, max(rows) - 10))
print("inner", inner.size)

iw, ih = inner.size
need = int(round(iw / (W / H)))      # height that already matches 3:4
drop = ih - need
print("need height", need, "drop", drop)

# find the gown/background band to remove: search the lower half for the darkest
# horizontal strip (least "busy") so the seam falls on flat background
grey = np.asarray(inner.convert("L"), dtype=np.float32)
lo, hi = int(ih * 0.45), int(ih * 0.85)
window = 24
best, best_y = 1e9, lo
for y in range(lo, hi - window):
    band = grey[y:y + window]
    score = band.mean() + band.std() * 2
    if score < best:
        best, best_y = score, y
print("seam band", best_y, "-", best_y + window)

# cut: keep [0, cut_top) and [cut_bot, ih)
cut_top = best_y
cut_bot = cut_top + drop
if cut_bot + 40 > ih:                     # keep at least the logo block
    cut_bot = ih - 40
    cut_top = cut_bot - drop
print("cut", cut_top, "->", cut_bot)

top = inner.crop((0, 0, iw, cut_top))
bot = inner.crop((0, cut_bot, iw, ih))
feather = 14
seam = Image.new("RGB", (iw, cut_top + bot.height))
seam.paste(top, (0, 0))
mask = Image.new("L", (iw, bot.height), 255)
md = ImageDraw.Draw(mask)
for y in range(feather):
    md.line([(0, y), (iw, y)], fill=int(255 * (y + 1) / feather))
mask = mask.filter(ImageFilter.GaussianBlur(3))
seam.paste(bot, (0, cut_top), mask)

seam = seam.resize((W, H), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1.2, percent=65, threshold=3))

d = ImageDraw.Draw(seam)
f = ImageFont.truetype(BOLD, 12)
text, tr = "PLAYTECH", 2.6
widths = [d.textlength(c, font=f) for c in text]
x = (W - (sum(widths) + tr * (len(text) - 1))) / 2
for c, ww in zip(text, widths):
    d.text((x + 1, H - 11), c, font=f, fill=(0, 0, 0, 190), anchor="lm")
    d.text((x, H - 12), c, font=f, fill=(255, 255, 255, 250), anchor="lm")
    x += ww + tr

S = 4
mask2 = Image.new("L", (W * S, H * S), 0)
ImageDraw.Draw(mask2).rounded_rectangle((0, 0, W * S - 1, H * S - 1), radius=16 * S, fill=255)
tile = seam.convert("RGBA")
tile.putalpha(mask2.resize((W, H), Image.LANCZOS))

games = json.load(open(os.path.join(ROOT, "games.json"), encoding="utf-8"))
idx = games.index("FashionTV Bank Cash Collect") + 1
tile.save(os.path.join(PREV, "fashiontv_seam.png"))
print("preview written")
