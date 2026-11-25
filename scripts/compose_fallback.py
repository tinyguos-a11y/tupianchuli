"""Compose the 218x288 tiles for titles whose art came from image search.

Picks the best candidate per game (largest, closest to portrait), builds the tile
with the same spec, and lays out a review sheet.
"""
import json, os
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np

ROOT = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218"
SRC = os.path.join(ROOT, "raw_fallback")
OUT = os.path.join(ROOT, "output_fallback")
PREV = os.path.join(ROOT, "preview_fallback")
os.makedirs(OUT, exist_ok=True); os.makedirs(PREV, exist_ok=True)

W, H = 218, 288
REG = r"C:\Windows\Fonts\arial.ttf"
BRAND, BRAND_SIZE, BRAND_TRACK = "PLAYTECH", 10, 3.4
BOTTOM_TRIM = 0.08

report = json.load(open(os.path.join(SRC, "fallback.json"), encoding="utf-8"))


def widen(im):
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


def build(im):
    im = im.crop((0, 0, im.width, int(im.height * (1 - BOTTOM_TRIM))))
    art = widen(im).filter(ImageFilter.UnsharpMask(radius=1.0, percent=55, threshold=3))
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


def score(im):
    w, h = im.size
    if w < 260 or h < 260:
        return -1
    ar = h / w
    bonus = 1.0 if 1.0 <= ar <= 1.8 else (0.82 if 0.85 <= ar < 1.0 else (0.6 if 1.8 < ar <= 2.4 else 0.45))
    if w < 480:
        bonus *= 0.8
    return w * h * bonus


def contact_sheet(items, path, cols=6):
    pad, lab = 8, 22
    rows = (len(items) + cols - 1) // cols
    cw, ch = W + pad, H + pad + lab
    sheet = Image.new("RGB", (cols * cw + pad, rows * ch + pad), (26, 26, 30))
    d = ImageDraw.Draw(sheet)
    f = ImageFont.truetype(REG, 10)
    for i, (name, im) in enumerate(items):
        r, c = divmod(i, cols)
        x, y = pad + c * cw, pad + r * ch
        sheet.paste(im, (x, y), im)
        d.text((x, y + H + 5), name[:28], font=f, fill=(228, 228, 232))
    sheet.save(path)


tiles, rows = [], []
for entry in report:
    s = entry["slug"]
    best, best_score = None, -1
    for cand in entry["candidates"]:
        p = os.path.join(SRC, f"{s}__{entry['candidates'].index(cand) + 1}.img")
        if not os.path.exists(p):
            continue
        try:
            im = Image.open(p).convert("RGB")
            im.load()
        except Exception:
            continue
        sc = score(im)
        if sc > best_score:
            best, best_score, best_path = im, sc, p
    if best is None:
        rows.append({"game": entry["game"], "status": "fail"})
        continue
    tile = build(best)
    fn = f"{s}_218x288.webp"
    tile.save(os.path.join(OUT, fn), format="WEBP", quality=90, method=6, exact=True)
    rows.append({"game": entry["game"], "status": "ok", "file": fn, "src": best_path,
                 "size": best.size, "score": round(best_score)})
    tiles.append((entry["game"], tile))

contact_sheet(tiles, os.path.join(PREV, "fallback_sheet.png"))
json.dump(rows, open(os.path.join(ROOT, "fallback_manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
ok = sum(1 for r in rows if r["status"] == "ok")
print(f"tiles {ok}, failed {len(rows) - ok}")
for r in rows:
    print(f"  {r['status']:4s} {r['game'][:42]:44s} {r.get('size', '')}")
