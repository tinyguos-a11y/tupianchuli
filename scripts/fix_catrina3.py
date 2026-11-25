"""Catrina's Coins - remove the QUICKSPIN line.

Each row of the cover band is filled with the colour of that row's clean left/right
margins, so the band follows the artwork's own vertical gradient, then the band is
blurred so it melts into the rows above.
"""
import json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

B = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218"
SRC = r"C:\Users\neo\.dsh\attachments\v1\objects\19\19b524762ba67952284f604832fd27409d35bbf539457d09ebaea62eff466306"
OUT = os.path.join(B, "output_final")
PREV = os.path.join(B, "preview_final")
W, H = 218, 288
BOLD = r"C:\Windows\Fonts\arialbd.ttf"

im = Image.open(SRC).convert("RGB")
scale = H / im.height
art = im.resize((round(im.width * scale), H), Image.LANCZOS)
if art.width > W:
    left = (art.width - W) // 2
    art = art.crop((left, 0, left + W, H))
elif art.width < W:
    canvas = Image.new("RGB", (W, H))
    canvas.paste(art, ((W - art.width) // 2, 0))
    art = canvas

a = np.asarray(art, dtype=np.float32).copy()
g = np.asarray(art.convert("L"), dtype=np.float32)
bright = (g > 180).sum(axis=1)
rows = [y for y in range(int(H * 0.80), H) if bright[y] > W * 0.03]
text_top = min(rows) if rows else int(H * 0.88)
top = max(int(H * 0.80), text_top - 12)
print("text top", text_top, "cover from", top)

# fill every row of the band with that row's margin colour
for y in range(top, H):
    lcol = np.median(a[y, 4:24], axis=0)
    rcol = np.median(a[y, W - 24:W - 4], axis=0)
    a[y, :, :] = (lcol + rcol) / 2

band = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
band = band.filter(ImageFilter.GaussianBlur(7))

mask = Image.new("L", (W, H), 0)
md = ImageDraw.Draw(mask)
md.rectangle((0, top + 6, W, H), fill=255)
for k in range(6):
    md.line([(0, top + k), (W, top + k)], fill=int(255 * k / 6))
mask = mask.filter(ImageFilter.GaussianBlur(3))
art = Image.composite(band, art, mask)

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

games = json.load(open(os.path.join(B, "games.json"), encoding="utf-8"))
idx = games.index("Catrina\u2019s Coins") + 1
name = f"{idx:03d}_catrinascoins_218x288.webp"
tile.save(os.path.join(OUT, name), format="WEBP", quality=92, method=6, exact=True)
tile.save(os.path.join(PREV, "fixed_" + name.replace(".webp", ".png")))
print("saved", name, round(os.path.getsize(os.path.join(OUT, name)) / 1024, 1), "KB")
