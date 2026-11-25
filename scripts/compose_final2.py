"""Batch composer v2 - art block + 26 px gradient band carrying the brand line.

Cropping less height (the band takes 26 px) also means less of the poster is cut,
so titles that sit low in the artwork stop colliding with the brand line.
"""
import json, os
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np

ROOT = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218"
OUT = os.path.join(ROOT, "output_final")
PREV = os.path.join(ROOT, "preview_final")
os.makedirs(OUT, exist_ok=True); os.makedirs(PREV, exist_ok=True)

W, H = 218, 288
BAND = 26
ART_H = H - BAND
RATIO = W / ART_H
REG = r"C:\Windows\Fonts\arial.ttf"
BRAND = "PLAYTECH"


def logo_bottom(im):
    g = im.convert("L").resize((240, max(1, round(240 * im.height / im.width))), Image.BILINEAR)
    a = np.asarray(g, dtype=np.float32)
    dx = np.abs(np.diff(a, axis=1)).mean(axis=1)
    h = len(dx)
    lo = int(h * 0.50)
    seg = dx[lo:]
    if seg.size < 20:
        return None
    thr = np.median(dx) * 1.45
    runs, cur, last = [], None, None
    for i, v in enumerate(seg):
        if v > thr:
            if cur is None:
                cur = i
            last = i
        elif cur is not None:
            if last - cur >= h * 0.035:
                runs.append((cur + lo, last + lo))
            cur = None
    if cur is not None and last - cur >= h * 0.035:
        runs.append((cur + lo, last + lo))
    if not runs:
        return None
    return runs[-1][1] / h * im.height


def crop_art(im):
    crop_h = int(round(im.width / RATIO))
    if crop_h >= im.height:
        return im
    slack = im.height - crop_h
    lb = logo_bottom(im)
    t = 0 if lb is None else int(round(lb - 0.95 * crop_h))
    t = max(0, min(slack, t))
    return im.crop((0, t, im.width, t + crop_h))


def rounded(im, radius=16):
    S = 4
    mask = Image.new("L", (W * S, H * S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, W * S - 1, H * S - 1), radius=radius * S, fill=255)
    out = im.convert("RGBA")
    out.putalpha(mask.resize((W, H), Image.LANCZOS))
    return out


def build(entry):
    src = Image.open(entry["portrait"]).convert("RGB")
    art = crop_art(src).resize((W, ART_H), Image.LANCZOS)
    art = art.filter(ImageFilter.UnsharpMask(radius=1.0, percent=55, threshold=3))

    edge = np.asarray(art.crop((0, ART_H - 6, W, ART_H)), dtype=np.float32).reshape(-1, 3).mean(axis=0)
    band_base = np.clip(edge * 0.62, 10, 255)

    canvas = Image.new("RGB", (W, H), tuple(int(v) for v in band_base))
    # gradient band that continues the artwork's last row
    strip = Image.new("RGB", (W, BAND))
    sd = ImageDraw.Draw(strip)
    for y in range(BAND):
        t = y / max(1, BAND - 1)
        c = tuple(int(v) for v in (edge * (1 - t * 0.45) + band_base * (t * 0.45)))
        sd.line([(0, y), (W, y)], fill=c)
    canvas.paste(art, (0, 0))
    canvas.paste(strip, (0, ART_H))

    d = ImageDraw.Draw(canvas)
    f = ImageFont.truetype(REG, 10)
    tr = 3.4
    widths = [d.textlength(c, font=f) for c in BRAND]
    x = (W - (sum(widths) + tr * (len(BRAND) - 1))) / 2
    y = ART_H + BAND / 2 + 1
    for c, w in zip(BRAND, widths):
        d.text((x, y), c, font=f, fill=(255, 255, 255, 232), anchor="lm")
        x += w + tr
    return rounded(canvas)


def contact_sheet(items, path, cols=7):
    pad, lab = 8, 20
    rows = (len(items) + cols - 1) // cols
    cw, ch = W + pad, H + pad + lab
    sheet = Image.new("RGB", (cols * cw + pad, rows * ch + pad), (26, 26, 30))
    d = ImageDraw.Draw(sheet)
    f = ImageFont.truetype(REG, 9)
    for i, (name, im) in enumerate(items):
        r, c = divmod(i, cols)
        x, y = pad + c * cw, pad + r * ch
        sheet.paste(im, (x, y), im)
        d.text((x, y + H + 4), name[:30], font=f, fill=(226, 226, 232))
    sheet.save(path)


games = json.load(open(os.path.join(ROOT, "games.json"), encoding="utf-8"))
res = json.load(open(os.path.join(ROOT, "raw", "resolve.json"), encoding="utf-8"))
manifest, items = [], []
for i, name in enumerate(games, 1):
    e = next((r for r in res if r["game"] == name), None)
    if not e or not e.get("portrait"):
        manifest.append({"index": i, "game": name, "status": "no-art"})
        continue
    tile = build(e)
    fn = f"{i:03d}_{e['slug']}_218x288.webp"
    p = os.path.join(OUT, fn)
    tile.save(p, format="WEBP", quality=90, method=6, exact=True)
    items.append((name, tile))
    manifest.append({"index": i, "game": name, "status": "ok", "file": fn,
                     "bytes": os.path.getsize(p), "slug": e["slug"]})

with open(os.path.join(ROOT, "manifest.csv"), "w", encoding="utf-8-sig", newline="") as fh:
    fh.write("index,game,status,file,bytes,slug\n")
    for m in manifest:
        fh.write(f"{m['index']},\"{m['game']}\",{m['status']},{m.get('file','')},{m.get('bytes','')},{m.get('slug','')}\n")

for n in range(0, len(items), 28):
    contact_sheet(items[n:n + 28], os.path.join(PREV, f"sheet_{n//28+1}.png"))

print(f"built {len(items)}; no-art {sum(1 for m in manifest if m['status']!='ok')}")
