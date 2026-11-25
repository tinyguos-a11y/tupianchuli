"""Compose the user-supplied artwork for the 34 titles that had no CDN art.

Same spec as the approved batch: 3:5-ish art widened to 218x288 by mirroring the
edge columns, soft colour fade, 10px regular PLAYTECH, 16px rounded alpha, WebP q90.
"""
import difflib, json, os, re
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np

ROOT = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218"
SRC_DIR = os.path.join(ROOT, "playtech")
OUT = os.path.join(ROOT, "output_final")
PREV = os.path.join(ROOT, "preview_final")
os.makedirs(OUT, exist_ok=True); os.makedirs(PREV, exist_ok=True)

W, H = 218, 288
REG = r"C:\Windows\Fonts\arial.ttf"
BRAND, BRAND_SIZE, BRAND_TRACK = "PLAYTECH", 10, 3.4
BOTTOM_TRIM = 0.08

ALIASES = {
    "gold hit o’reilly’s riches": "play gold hit: o’reilly’s riches",
    "gold trio leprechaun's luck race bonanzas": "gold trio: leprechaun's luck race bonanza",
    "gold trio leprechaun's lucks": "gold trio: leprechaun's luck",
    "leprechaun's luckmega cash collect,jpg": "leprechaun's luck: mega cash collect",
}


def norm(t):
    t = t.lower().replace("’", "'").replace("&", " and ")
    return re.sub(r"[^a-z0-9]+", "", t)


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
    right = pad - left
    canvas = Image.new("RGB", (W, H))
    canvas.paste(art, (left, 0))
    if left > 0:
        lbar = art.crop((0, 0, min(6, w), H)).transpose(Image.FLIP_LEFT_RIGHT)
        canvas.paste(lbar.resize((left, H), Image.LANCZOS), (0, 0))
    if right > 0:
        rbar = art.crop((max(0, w - 6), 0, w, H)).transpose(Image.FLIP_LEFT_RIGHT)
        canvas.paste(rbar.resize((right, H), Image.LANCZOS), (w + left, 0))
    return canvas


def flatten(im):
    """Composite any alpha onto a neutral background so tiles stay opaque."""
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        alpha = im.getchannel("A")
        if alpha.getextrema()[0] > 250:
            return im.convert("RGB")
        bg = Image.new("RGB", im.size, (18, 16, 14))
        bg.paste(im, (0, 0), alpha)
        return bg
    return im.convert("RGB")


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


games = json.load(open(os.path.join(ROOT, "games.json"), encoding="utf-8"))
res = json.load(open(os.path.join(ROOT, "raw", "resolve.json"), encoding="utf-8"))
have = {r["game"] for r in res if r.get("portrait")}
missing = [g for g in games if g not in have]

files = [f for f in os.listdir(SRC_DIR) if os.path.splitext(f)[1].lower() in {".jpg", ".jpeg", ".png", ".webp"}]
by_norm = {}
for f in files:
    key = norm(ALIASES.get(norm(os.path.splitext(f)[0]), os.path.splitext(f)[0]))
    by_norm[key] = f

report, tiles = [], []
for g in missing:
    target = norm(g)
    match = by_norm.get(target)
    if not match:
        cand = difflib.get_close_matches(target, list(by_norm), n=1, cutoff=0.72)
        match = by_norm[cand[0]] if cand else None
    if not match:
        report.append({"game": g, "status": "no-file"})
        print(f"MISS {g}")
        continue
    im = flatten(Image.open(os.path.join(SRC_DIR, match)))
    tile = build(im)
    idx = games.index(g) + 1
    fn = f"{idx:03d}_{norm(g)[:40]}_218x288.webp"
    tile.save(os.path.join(OUT, fn), format="WEBP", quality=90, method=6, exact=True)
    report.append({"game": g, "status": "ok", "file": fn, "source": match, "source_size": im.size})
    tiles.append((g, tile))
    print(f"OK   {g[:44]:46s} <- {match[:40]:42s} {im.size}")

json.dump(report, open(os.path.join(ROOT, "provided_manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)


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


contact_sheet(tiles, os.path.join(PREV, "provided_sheet.png"))
print(f"\nbuilt {len(tiles)} / {len(missing)}")
