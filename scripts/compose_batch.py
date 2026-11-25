"""Compose 218x288 WebP tiles from resolved key art + build a contact sheet.

Usage: python compose_batch.py <batch_dir> <selection.json>
selection.json: [{"game": "...", "slug": "...", "provider": "...", "file": "..."}]
"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageFont
import numpy as np

batch = sys.argv[1]
sel_file = sys.argv[2]
sel = json.load(open(sel_file, encoding="utf-8"))

OUT = os.path.join(batch, "output")
PREV = os.path.join(batch, "preview")
os.makedirs(OUT, exist_ok=True)
os.makedirs(PREV, exist_ok=True)

W, H = 218, 288
ART = W                      # square art block
FOOT = H - ART               # 70px footer
FONT = r"C:\Windows\Fonts\arialbd.ttf"


def avg_bottom(im, band=12):
    a = np.asarray(im.crop((0, im.height - band, im.width, im.height)).resize((1, 1), Image.BOX))
    return tuple(int(v) for v in a[0, 0, :3])


def render(entry):
    src = Image.open(entry["file"]).convert("RGB")
    src = src.resize((ART, ART), Image.LANCZOS)
    src = src.filter(ImageFilter.UnsharpMask(radius=1.1, percent=60, threshold=3))

    base = avg_bottom(src)
    canvas = Image.new("RGB", (W, H), base)

    # art fades into the footer over its last 34 px
    layer = Image.new("RGB", (W, H), base)
    layer.paste(src, (0, 0))
    al = np.full((H, W), 255, dtype=np.float32)
    start, end = ART - 34, ART + 4
    ramp = np.clip(255 * (1 - (np.arange(start, H) - start) / (end - start)), 0, 255)
    al[start:, :] = ramp[:, None]
    alpha = Image.fromarray(al.astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))
    canvas = Image.composite(layer, canvas, alpha)

    d = ImageDraw.Draw(canvas)
    prov = entry.get("provider") or ""
    if prov:
        f = ImageFont.truetype(FONT, 11)
        tr = 2.6
        widths = [d.textlength(c, font=f) for c in prov]
        total = sum(widths) + tr * (len(prov) - 1)
        x = (W - total) / 2
        y = H - 30
        for c, w in zip(prov, widths):
            d.text((x, y), c, font=f, fill=(255, 255, 255, 225), anchor="lm")
            x += w + tr
        d.line([(W / 2 - 26, y - 14), (W / 2 + 26, y - 14)], fill=(255, 255, 255, 70), width=1)

    return canvas


def contact_sheet(tiles, path, cols=5):
    pad, label_h = 10, 26
    rows = (len(tiles) + cols - 1) // cols
    cw, ch = W + pad, H + pad + label_h
    sheet = Image.new("RGB", (cols * cw + pad, rows * ch + pad), (24, 24, 28))
    d = ImageDraw.Draw(sheet)
    f = ImageFont.truetype(FONT, 11)
    for i, (name, im) in enumerate(tiles):
        r, c = divmod(i, cols)
        x = pad + c * cw
        y = pad + r * ch
        sheet.paste(im, (x, y))
        label = name if len(name) <= 30 else name[:29] + "…"
        d.text((x, y + H + 6), label, font=f, fill=(225, 225, 230))
    sheet.save(path)


tiles = []
for i, e in enumerate(sel, 1):
    im = render(e)
    name = f"{i:02d}_{e['slug']}_218x288.webp"
    p = os.path.join(OUT, name)
    im.save(p, format="WEBP", quality=90, method=6, exact=True)
    im.save(os.path.join(PREV, name.replace(".webp", ".png")))
    kb = os.path.getsize(p) / 1024
    print(f"{name:52s} {im.size} {kb:5.1f}KB")
    tiles.append((e["game"], im))

contact_sheet(tiles, os.path.join(PREV, "contact_sheet.png"))
print("contact sheet:", os.path.join(PREV, "contact_sheet.png"))
