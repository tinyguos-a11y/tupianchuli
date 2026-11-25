"""Compose 218x288 WebP tiles from 3:5 portrait key art (game logo already in the art).

Crop rule: the portrait art is ~0.60 aspect, the tile is 0.757, so ~21 % of the
height has to go. We take 8 % off the top (sky) and the remainder off the bottom
(foreground), which keeps the logo clear on every sample checked.
"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np

batch = sys.argv[1]
sel_file = sys.argv[2]
sel = json.load(open(sel_file, encoding="utf-8"))

OUT = os.path.join(batch, "output")
PREV = os.path.join(batch, "preview")
os.makedirs(OUT, exist_ok=True)
os.makedirs(PREV, exist_ok=True)

W, H = 218, 288
RATIO = W / H
FONT = r"C:\Windows\Fonts\arialbd.ttf"
TOP_TRIM = 0.08


def crop_to_ratio(im):
    target_h = im.width / RATIO
    top = int(im.height * TOP_TRIM)
    bottom = int(top + target_h)
    if bottom > im.height:
        bottom = im.height
        top = max(0, bottom - int(target_h))
    return im.crop((0, top, im.width, bottom))


def render(entry):
    src = Image.open(entry["portrait"]).convert("RGB")
    src = crop_to_ratio(src).resize((W, H), Image.LANCZOS)
    src = src.filter(ImageFilter.UnsharpMask(radius=1.0, percent=55, threshold=3))

    canvas = src
    # soft plate behind the provider line
    grad = Image.new("L", (1, H), 0)
    gd = ImageDraw.Draw(grad)
    for y in range(H):
        t = max(0.0, (y - (H - 64)) / 64)
        gd.point((0, y), fill=int(255 * (t ** 1.4) * 0.72))
    grad = grad.resize((W, H)).filter(ImageFilter.GaussianBlur(10))
    canvas = Image.composite(Image.new("RGB", (W, H), (10, 8, 6)), canvas, grad)
    # NOTE: composite() needs an RGB mask; convert
    canvas = Image.composite(Image.new("RGB", (W, H), (10, 8, 6)), src, grad)

    d = ImageDraw.Draw(canvas)
    prov = entry.get("provider") or ""
    if prov:
        f = ImageFont.truetype(FONT, 10)
        tr = 2.4
        widths = [d.textlength(c, font=f) for c in prov]
        total = sum(widths) + tr * (len(prov) - 1)
        x = (W - total) / 2
        y = H - 18
        for c, w in zip(prov, widths):
            d.text((x, y), c, font=f, fill=(255, 255, 255, 235), anchor="lm")
            x += w + tr
    return canvas


def contact_sheet(tiles, path, cols=5):
    pad, label_h = 10, 24
    rows = (len(tiles) + cols - 1) // cols
    cw, ch = W + pad, H + pad + label_h
    sheet = Image.new("RGB", (cols * cw + pad, rows * ch + pad), (24, 24, 28))
    d = ImageDraw.Draw(sheet)
    f = ImageFont.truetype(FONT, 11)
    for i, (name, prov, im) in enumerate(tiles):
        r, c = divmod(i, cols)
        x = pad + c * cw
        y = pad + r * ch
        sheet.paste(im, (x, y))
        label = name if len(name) <= 31 else name[:30] + "…"
        d.text((x, y + H + 5), label, font=f, fill=(228, 228, 232))
    sheet.save(path)


tiles = []
for i, e in enumerate(sel, 1):
    im = render(e)
    name = f"{i:02d}_{e['slug']}_218x288.webp"
    p = os.path.join(OUT, name)
    im.save(p, format="WEBP", quality=90, method=6, exact=True)
    im.save(os.path.join(PREV, name.replace(".webp", ".png")))
    print(f"{name:52s} {im.size} {os.path.getsize(p)/1024:5.1f}KB")
    tiles.append((e["game"], e.get("provider", ""), im))

contact_sheet(tiles, os.path.join(PREV, "contact_sheet.png"))
print("sheet:", os.path.join(PREV, "contact_sheet.png"))
