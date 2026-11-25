"""Square / landscape art -> 218x288, keeping the full logo.

The empty height is filled with a per-column gradient that starts exactly at the
artwork's edge colour and darkens slightly away from it, which reads as a natural
vignette instead of a pasted band.
"""
import json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218"
SRC = r"c:\Users\neo\.dsh\attachments\v1\objects\0d\0ddbaa73e42b99465801151359c82dc376151a6967a51cf247b6c3c227849235"
OUT = os.path.join(ROOT, "output_final")
PREV = os.path.join(ROOT, "preview_final")
W, H = 218, 288
BOLD = r"C:\Windows\Fonts\arialbd.ttf"


def extend(edge_row, height, darken, from_bottom):
    """edge_row: (W,3) float array at the art's edge; returns an RGB band."""
    base = np.asarray(edge_row, dtype=np.float32)
    t = np.linspace(0, 1, height, dtype=np.float32)[:, None, None]
    factor = 1.0 - (1.0 - darken) * (t if from_bottom else t[::-1])
    band = np.clip(base[None, :, :] * factor, 0, 255).astype(np.uint8)
    return Image.fromarray(band, "RGB").filter(ImageFilter.GaussianBlur(4))


im = Image.open(SRC).convert("RGB")
print("source", im.size)

scale = W / im.width
art = im.resize((W, round(im.height * scale)), Image.LANCZOS)
art = art.filter(ImageFilter.UnsharpMask(radius=1.1, percent=60, threshold=3))
pad = H - art.height
top_pad, bot_pad = pad // 2, pad - pad // 2
print("art", art.size, "pad", pad)

a = np.asarray(art, dtype=np.float32)
canvas = Image.new("RGB", (W, H))
canvas.paste(extend(a[1, :, :], top_pad, 0.80, from_bottom=True), (0, 0))
canvas.paste(art, (0, top_pad))
canvas.paste(extend(a[a.shape[0] - 2, :, :], bot_pad, 0.80, from_bottom=False), (0, top_pad + art.height))

# brand
g = Image.new("L", (1, H), 0)
gd = ImageDraw.Draw(g)
y0 = int(H * 0.88)
for y in range(H):
    t = 0.0 if y < y0 else min(1.0, (y - y0) / (H - y0))
    gd.point((0, y), fill=int(255 * (t ** 1.6) * 0.45))
g = g.resize((W, H)).filter(ImageFilter.GaussianBlur(6))
base = tuple(int(v * 0.6) for v in np.asarray(canvas.crop((0, H - 6, W, H)), dtype=np.float32).reshape(-1, 3).mean(axis=0))
canvas = Image.composite(Image.new("RGB", (W, H), base), canvas, g)

d = ImageDraw.Draw(canvas)
f = ImageFont.truetype(BOLD, 12)
text, tr = "PLAYTECH", 2.6
widths = [d.textlength(c, font=f) for c in text]
x = (W - (sum(widths) + tr * (len(text) - 1))) / 2
for c, ww in zip(text, widths):
    d.text((x + 1, H - 12), c, font=f, fill=(0, 0, 0, 190), anchor="lm")
    d.text((x, H - 13), c, font=f, fill=(255, 255, 255, 250), anchor="lm")
    x += ww + tr

S = 4
mask = Image.new("L", (W * S, H * S), 0)
ImageDraw.Draw(mask).rounded_rectangle((0, 0, W * S - 1, H * S - 1), radius=16 * S, fill=255)
tile = canvas.convert("RGBA")
tile.putalpha(mask.resize((W, H), Image.LANCZOS))

games = json.load(open(os.path.join(ROOT, "games.json"), encoding="utf-8"))
idx = games.index("King of the Barrels") + 1
name = f"{idx:03d}_kingofthebarrels_218x288.webp"
tile.save(os.path.join(OUT, name), format="WEBP", quality=90, method=6, exact=True)
tile.save(os.path.join(PREV, "kingbarrels_v3.png"))
print("saved", name, round(os.path.getsize(os.path.join(OUT, name)) / 1024, 1), "KB")
