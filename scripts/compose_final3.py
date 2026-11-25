"""Batch composer v3 - keep the whole poster, trim only the empty foreground.

3:5 poster -> 3:4 tile: trim 8 % off the bottom, scale to the tile height, and
close the remaining ~11 px per side by mirroring the artwork's own edge columns
(invisible, nothing is stretched or re-sampled twice). Brand line sits in a soft
colour fade at the bottom; 16 px rounded alpha; WebP q90.
"""
import json, os
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np

ROOT = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218"
OUT = os.path.join(ROOT, "output_final")
PREV = os.path.join(ROOT, "preview_final")
os.makedirs(OUT, exist_ok=True); os.makedirs(PREV, exist_ok=True)

W, H = 218, 288
REG = r"C:\Windows\Fonts\arial.ttf"
BRAND, BRAND_SIZE, BRAND_TRACK = "PLAYTECH", 10, 3.4
BOTTOM_TRIM = 0.08


def widen(im):
    """Scale to tile height, then close the width gap by mirroring edges."""
    w = max(1, round(im.width * H / im.height))
    art = im.resize((w, H), Image.LANCZOS)
    if w == W:
        return art
    if w > W:
        left = (w - W) // 2
        return art.crop((left, 0, left + W, H))
    pad = W - w
    left = pad // 2
    canvas = Image.new("RGB", (W, H))
    canvas.paste(art, (left, 0))
    lbar = art.crop((0, 0, min(6, w), H)).transpose(Image.FLIP_LEFT_RIGHT)
    rbar = art.crop((max(0, w - 6), 0, w, H)).transpose(Image.FLIP_LEFT_RIGHT)
    canvas.paste(lbar.resize((left, H), Image.LANCZOS), (0, 0))
    canvas.paste(rbar.resize((pad - left, H), Image.LANCZOS), (w + left, 0))
    return canvas


def rounded(im, radius=16):
    S = 4
    mask = Image.new("L", (W * S, H * S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, W * S - 1, H * S - 1), radius=radius * S, fill=255)
    out = im.convert("RGBA")
    out.putalpha(mask.resize((W, H), Image.LANCZOS))
    return out


def build(entry):
    src = Image.open(entry["portrait"]).convert("RGB")
    src = src.crop((0, 0, src.width, int(src.height * (1 - BOTTOM_TRIM))))
    art = widen(src).filter(ImageFilter.UnsharpMask(radius=1.0, percent=55, threshold=3))

    arr = np.asarray(art.crop((0, H - 8, W, H)), dtype=np.float32).reshape(-1, 3).mean(axis=0)
    base = tuple(int(v) for v in np.clip(arr * 0.40, 10, 255))
    g = Image.new("L", (1, H), 0)
    gd = ImageDraw.Draw(g)
    y0 = int(H * 0.84)
    for y in range(H):
        t = 0.0 if y < y0 else min(1.0, (y - y0) / (H - y0))
        gd.point((0, y), fill=int(255 * (t ** 2.1) * 0.88))
    g = g.resize((W, H)).filter(ImageFilter.GaussianBlur(6))
    canvas = Image.composite(Image.new("RGB", (W, H), base), art, g)

    d = ImageDraw.Draw(canvas)
    f = ImageFont.truetype(REG, BRAND_SIZE)
    widths = [d.textlength(c, font=f) for c in BRAND]
    x = (W - (sum(widths) + BRAND_TRACK * (len(BRAND) - 1))) / 2
    for c, ww in zip(BRAND, widths):
        d.text((x, H - 14), c, font=f, fill=(255, 255, 255, 236), anchor="lm")
        x += ww + BRAND_TRACK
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
