"""218x288 tiles from 3:5 portrait key art.

Strategy: trim only 8 % off the bottom (the empty foreground band), then fill the
remaining width by extending the artwork's own edge colours sideways, so the
logo is never clipped regardless of where it sits in the poster.
"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np

batch, sel_file = sys.argv[1], sys.argv[2]
sel = json.load(open(sel_file, encoding="utf-8"))
OUT, PREV = os.path.join(batch, "output"), os.path.join(batch, "preview")
os.makedirs(OUT, exist_ok=True); os.makedirs(PREV, exist_ok=True)

W, H = 218, 288
FONT = r"C:\Windows\Fonts\arialbd.ttf"
BOTTOM_TRIM = 0.08


def widen(im, width):
    """Scale to H, then widen to `width` by stretching the outer edge pixels."""
    h = H
    w = max(1, round(im.width * h / im.height))
    art = im.resize((w, h), Image.LANCZOS)
    if w == width:
        return art
    if w > width:                      # crop sides evenly
        left = (w - width) // 2
        return art.crop((left, 0, left + width, h))
    pad = width - w
    canvas = Image.new("RGB", (width, h))
    canvas.paste(art, (pad // 2, 0))
    # left bar from the leftmost column, right bar from the rightmost column
    lcol = art.crop((0, 0, 3, h)).resize((pad // 2 + 1, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(3))
    rcol = art.crop((w - 3, 0, w, h)).resize((pad - pad // 2 + 1, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(3))
    canvas.paste(lcol, (0, 0))
    canvas.paste(rcol, (w + pad // 2 - 1, 0))
    return canvas


def render(entry):
    src = Image.open(entry["portrait"]).convert("RGB")
    keep = int(src.height * (1 - BOTTOM_TRIM))
    src = src.crop((0, 0, src.width, keep))
    art = widen(src, W).filter(ImageFilter.UnsharpMask(radius=1.0, percent=50, threshold=3))

    grad = Image.new("L", (1, H), 0)
    gd = ImageDraw.Draw(grad)
    for y in range(H):
        t = max(0.0, (y - (H - 58)) / 58)
        gd.point((0, y), fill=int(255 * (t ** 1.4) * 0.78))
    grad = grad.resize((W, H)).filter(ImageFilter.GaussianBlur(7))
    canvas = Image.composite(Image.new("RGB", (W, H), (10, 8, 6)), art, grad)

    d = ImageDraw.Draw(canvas)
    prov = entry.get("provider") or ""
    if prov:
        f = ImageFont.truetype(FONT, 10)
        tr = 2.4
        widths = [d.textlength(c, font=f) for c in prov]
        total = sum(widths) + tr * (len(prov) - 1)
        x = (W - total) / 2
        y = H - 15
        for c, ww in zip(prov, widths):
            # 1px drop shadow keeps the tag readable on bright artwork
            d.text((x + 1, y + 1), c, font=f, fill=(0, 0, 0, 170), anchor="lm")
            d.text((x, y), c, font=f, fill=(255, 255, 255, 245), anchor="lm")
            x += ww + tr
    return canvas


def contact_sheet(tiles, path, cols=5):
    pad, label_h = 10, 24
    rows = (len(tiles) + cols - 1) // cols
    cw, ch = W + pad, H + pad + label_h
    sheet = Image.new("RGB", (cols * cw + pad, rows * ch + pad), (24, 24, 28))
    d = ImageDraw.Draw(sheet)
    f = ImageFont.truetype(FONT, 11)
    for i, (name, im) in enumerate(tiles):
        r, c = divmod(i, cols)
        x, y = pad + c * cw, pad + r * ch
        sheet.paste(im, (x, y))
        d.text((x, y + H + 5), name[:31], font=f, fill=(228, 228, 232))
    sheet.save(path)


tiles = []
for i, e in enumerate(sel, 1):
    im = render(e)
    name = f"{i:02d}_{e['slug']}_218x288.webp"
    p = os.path.join(OUT, name)
    im.save(p, format="WEBP", quality=90, method=6, exact=True)
    im.save(os.path.join(PREV, name.replace(".webp", ".png")))
    print(f"{name:52s} {im.size} {os.path.getsize(p)/1024:5.1f}KB")
    tiles.append((e["game"], im))

contact_sheet(tiles, os.path.join(PREV, "contact_sheet.png"))
print("sheet:", os.path.join(PREV, "contact_sheet.png"))
