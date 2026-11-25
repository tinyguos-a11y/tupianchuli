"""Lion Mania (490x323 landscape, SlotCatalog watermark) -> 218x288.

Landscape art cannot be letterboxed into 3:4 without huge empty bands, so the tile
is made by cropping the sides down to the height that fills 218x288, centred on the
game logo. That also removes the SlotCatalog watermark in the top-left corner.
"""
import json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218"
SRC = r"C:\Users\neo\.dsh\attachments\v1\objects\67\67c9eca586539da86323a186795b7d51bb0acd6d2bc463a3b171f0e522506adf"
OUT = os.path.join(ROOT, "output_final")
PREV = os.path.join(ROOT, "preview_final")
W, H = 218, 288
BOLD = r"C:\Windows\Fonts\arialbd.ttf"
im = Image.open(SRC).convert("RGB")
print("source", im.size)

# keep full height, crop width to the 3:4 ratio
keep_w = int(round(im.height * W / H))
print("keep width", keep_w)

# centre the crop on the logo (detected in the lower half)
g = np.asarray(im.convert("L"), dtype=np.float32)
rows = np.abs(np.diff(g, axis=1)).mean(axis=1)
lo = int(im.height * 0.55)
seg = rows[lo:]
thr = seg.max() * 0.5
hot = [i + lo for i, v in enumerate(seg) if v > thr]
r0, r1 = (min(hot), max(hot)) if hot else (int(im.height * 0.7), im.height)
band = g[max(0, r0 - 4):min(im.height, r1 + 4), :]
cols = np.abs(np.diff(band, axis=0)).mean(axis=0)
idx = [i for i, v in enumerate(cols) if v > cols.max() * 0.35]
cx = (min(idx) + max(idx)) / 2 if idx else im.width / 2
print("logo centre", round(cx), "band", (r0, r1))

left = int(round(cx - keep_w / 2))
left = max(0, min(im.width - keep_w, left))
art = im.crop((left, 0, left + keep_w, im.height))
art = art.resize((W, H), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1.1, percent=60, threshold=3))
print("crop", (left, 0, left + keep_w, im.height), "->", art.size)

# paint out the leftover SlotCatalog watermark by mirroring the clean roof just below it
wm_w, wm_h = 54, 42
donor = art.crop((0, wm_h + 6, wm_w, wm_h * 2 + 6)).transpose(Image.FLIP_TOP_BOTTOM)
patch = Image.blend(art.crop((0, 0, wm_w, wm_h)), donor, 0.92).filter(ImageFilter.GaussianBlur(2.5))
art.paste(patch, (0, 0))
d = ImageDraw.Draw(art)
grd = Image.new("L", (1, H), 0)
gd = ImageDraw.Draw(grd)
y0 = int(H * 0.90)
for y in range(H):
    t = 0.0 if y < y0 else min(1.0, (y - y0) / (H - y0))
    gd.point((0, y), fill=int(255 * (t ** 1.5) * 0.55))
grd = grd.resize((W, H)).filter(ImageFilter.GaussianBlur(5))
base = tuple(int(v * 0.55) for v in np.asarray(art.crop((0, H - 5, W, H)), dtype=np.float32).reshape(-1, 3).mean(axis=0))
art = Image.composite(Image.new("RGB", (W, H), base), art, grd)

d = ImageDraw.Draw(art)
f = ImageFont.truetype(BOLD, 12)
text, tr = "PLAYTECH", 2.6
widths = [d.textlength(c, font=f) for c in text]
x = (W - (sum(widths) + tr * (len(text) - 1))) / 2
for c, ww in zip(text, widths):
    d.text((x + 1, H - 11), c, font=f, fill=(0, 0, 0, 190), anchor="lm")
    d.text((x, H - 12), c, font=f, fill=(255, 255, 255, 250), anchor="lm")
    x += ww + tr

S = 4
mask = Image.new("L", (W * S, H * S), 0)
ImageDraw.Draw(mask).rounded_rectangle((0, 0, W * S - 1, H * S - 1), radius=16 * S, fill=255)
tile = art.convert("RGBA")
tile.putalpha(mask.resize((W, H), Image.LANCZOS))

games = json.load(open(os.path.join(ROOT, "games.json"), encoding="utf-8"))
idx_g = games.index("Lion Mania") + 1
name = f"{idx_g:03d}_lionmania_218x288.webp"
tile.save(os.path.join(OUT, name), format="WEBP", quality=90, method=6, exact=True)
tile.save(os.path.join(PREV, "lionmania_v2.png"))
print("saved", name, round(os.path.getsize(os.path.join(OUT, name)) / 1024, 1), "KB")



