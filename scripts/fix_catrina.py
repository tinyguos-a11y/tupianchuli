"""Catrina's Coins - cover the QUICKSPIN line with the background purple and put our
brand in its place."""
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
print("source", im.size)
scale = H / im.height
art = im.resize((round(im.width * scale), H), Image.LANCZOS)
if art.width > W:
    left = (art.width - W) // 2
    art = art.crop((left, 0, left + W, H))
elif art.width < W:
    canvas = Image.new("RGB", (W, H))
    lx = (W - art.width) // 2
    canvas.paste(art, (lx, 0))
    art = canvas
art = art.filter(ImageFilter.UnsharpMask(radius=1.0, percent=55, threshold=3))

g = np.asarray(art.convert("L"), dtype=np.float32)
bright = (g > 185).sum(axis=1)
rows = [y for y in range(int(H * 0.82), H) if bright[y] > W * 0.05]
top = max(int(H * 0.84), (min(rows) - 8) if rows else int(H * 0.90))
print("cover from", top)

patch = art.crop((0, top - 16, W, top - 4))
a = np.asarray(patch, dtype=np.float32).mean(axis=0)
h = H - top
rows_arr = np.repeat(a[None, :, :], h, axis=0)
band = Image.fromarray(np.clip(rows_arr, 0, 255).astype(np.uint8), "RGB").filter(ImageFilter.GaussianBlur(4))
art.paste(band, (0, top))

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
