"""Gold Trio: Race Bonanza - crop centred on the game logo, bold brand line."""
import json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218"
SRC = os.path.join(ROOT, "playtech", "Gold Trio Leprechaun's Luck Race Bonanzas.jpg")
OUT = os.path.join(ROOT, "output_final")
PREV = os.path.join(ROOT, "preview_final")
W, H = 218, 288
BOLD = r"C:\Windows\Fonts\arialbd.ttf"


def logo_center_x(im):
    w = 400
    h = max(1, round(im.height * w / im.width))
    a = np.asarray(im.convert("L").resize((w, h), Image.BILINEAR), dtype=np.float32)
    rows = np.abs(np.diff(a, axis=1)).mean(axis=1)
    lo = int(h * 0.35)
    seg = rows[lo:]
    thr = seg.max() * 0.55
    hot = [i + lo for i, v in enumerate(seg) if v > thr]
    if not hot:
        return im.width / 2
    r0, r1 = min(hot), max(hot)
    band = a[max(0, r0 - 4):min(h, r1 + 5), :]
    cols = np.abs(np.diff(band, axis=0)).mean(axis=0)
    idx = [i for i, v in enumerate(cols) if v > cols.max() * 0.35]
    if not idx:
        return im.width / 2
    return (min(idx) + max(idx)) / 2 / w * im.width


im = Image.open(SRC).convert("RGB")
cx = logo_center_x(im)
print("source", im.size, "logo centre", round(cx, 1))

scale = max(W / im.width, H / im.height)
art = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
left = int(round(cx * scale - W / 2))
left = max(0, min(art.width - W, left))
top = max(0, (art.height - H) // 2)
art = art.crop((left, top, left + W, top + H))
print("crop left", left, "of", art.width)
art = art.filter(ImageFilter.UnsharpMask(radius=1.2, percent=70, threshold=3))

d = ImageDraw.Draw(art)
f = ImageFont.truetype(BOLD, 12)
text, tr = "PLAYTECH", 2.6
widths = [d.textlength(c, font=f) for c in text]
x = (W - (sum(widths) + tr * (len(text) - 1))) / 2
y = H - 13
for c, ww in zip(text, widths):
    d.text((x + 1, y + 1), c, font=f, fill=(0, 0, 0, 170), anchor="lm")
    d.text((x, y), c, font=f, fill=(255, 255, 255, 250), anchor="lm")
    x += ww + tr

S = 4
mask = Image.new("L", (W * S, H * S), 0)
ImageDraw.Draw(mask).rounded_rectangle((0, 0, W * S - 1, H * S - 1), radius=16 * S, fill=255)
tile = art.convert("RGBA")
tile.putalpha(mask.resize((W, H), Image.LANCZOS))

games = json.load(open(os.path.join(ROOT, "games.json"), encoding="utf-8"))
idx = games.index("Gold Trio: Leprechaun's Luck Race Bonanza") + 1
name = f"{idx:03d}_goldtrioleprechaunsluckracebonanza_218x288.webp"
tile.save(os.path.join(OUT, name), format="WEBP", quality=90, method=6, exact=True)
tile.save(os.path.join(PREV, "goldtrio_race_v3.png"))
print("saved", name)
