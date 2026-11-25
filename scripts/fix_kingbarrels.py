"""Square / landscape art -> 218x288 by keeping the full logo and extending the
background up and down. Used for King of the Barrels."""
import json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218"
SRC = r"C:\Users\neo\.dsh\attachments\v1\objects\0d\0ddbaa73e42b99465801151359c82dc376151a6967a51cf247b6c3c227849235"
OUT = os.path.join(ROOT, "output_final")
PREV = os.path.join(ROOT, "preview_final")
W, H = 218, 288
BOLD = r"C:\Windows\Fonts\arialbd.ttf"

im = Image.open(SRC).convert("RGB")
print("source", im.size)

scale = W / im.width
art = im.resize((W, round(im.height * scale)), Image.LANCZOS)
art = art.filter(ImageFilter.UnsharpMask(radius=1.1, percent=60, threshold=3))
pad = H - art.height
print("art", art.size, "pad", pad)

canvas = Image.new("RGB", (W, H))
if pad > 0:
    top_pad = pad // 2
    bot_pad = pad - top_pad
    sky = art.crop((0, 8, W, 22)).resize((W, top_pad), Image.BICUBIC).filter(ImageFilter.GaussianBlur(9))
    water = art.crop((0, art.height - 26, W, art.height - 12)).resize((W, bot_pad), Image.BICUBIC).filter(ImageFilter.GaussianBlur(9))
    canvas.paste(sky, (0, 0))
    canvas.paste(art, (0, top_pad))
    canvas.paste(water, (0, top_pad + art.height))
else:
    canvas.paste(art, (0, 0))

# brand
g = Image.new("L", (1, H), 0)
gd = ImageDraw.Draw(g)
y0 = int(H * 0.88)
for y in range(H):
    t = 0.0 if y < y0 else min(1.0, (y - y0) / (H - y0))
    gd.point((0, y), fill=int(255 * (t ** 1.6) * 0.55))
g = g.resize((W, H)).filter(ImageFilter.GaussianBlur(6))
base = tuple(int(v * 0.55) for v in np.asarray(canvas.crop((0, H - 6, W, H)), dtype=np.float32).reshape(-1, 3).mean(axis=0))
canvas = Image.composite(Image.new("RGB", (W, H), base), canvas, g)

d = ImageDraw.Draw(canvas)
f = ImageFont.truetype(BOLD, 12)
text, tr = "PLAYTECH", 2.6
widths = [d.textlength(c, font=f) for c in text]
x = (W - (sum(widths) + tr * (len(text) - 1))) / 2
for c, ww in zip(text, widths):
    d.text((x + 1, H - 12), c, font=f, fill=(0, 0, 0, 180), anchor="lm")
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
tile.save(os.path.join(PREV, "kingbarrels_v2.png"))
print("saved", name, round(os.path.getsize(os.path.join(OUT, name)) / 1024, 1), "KB")

