"""Final pass on the user-supplied artwork (34 titles).

Three treatments, picked per file:
  A. logo cut-out on a transparent background -> themed gradient card
  B. art close to the tile ratio            -> scale to height, mirror-pad the sides
  C. art far from the tile ratio            -> blurred cover backdrop + contained art
Everything then gets the same fade, brand line, 16 px rounding and WebP q90.
"""
import json, os, re
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np

ROOT = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218"
SRC_DIR = os.path.join(ROOT, "playtech")
OUT = os.path.join(ROOT, "output_final")
PREV = os.path.join(ROOT, "preview_final")
W, H = 218, 288
REG = r"C:\Windows\Fonts\arial.ttf"
BRAND, BRAND_SIZE, BRAND_TRACK = "PLAYTECH", 10, 3.4

ALIASES = {
    "gold hit o鈥檙eilly鈥檚 riches": "play gold hit: o鈥檙eilly鈥檚 riches",
    "gold trio leprechaun's luck race bonanzas": "gold trio: leprechaun's luck race bonanza",
    "gold trio leprechaun's lucks": "gold trio: leprechaun's luck",
    "leprechaun's luckmega cash collect,jpg": "leprechaun's luck: mega cash collect",
}


def norm(t):
    t = t.lower().replace("鈥?, "'").replace("&", " and ")
    return re.sub(r"[^a-z0-9]+", "", t)


def alpha_info(im):
    if im.mode not in ("RGBA", "LA", "P"):
        return 0.0
    a = np.asarray(im.convert("RGBA").getchannel("A"))
    return float((a < 10).mean())


def flatten(im, bg=(18, 16, 14)):
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        if im.getchannel("A").getextrema()[0] > 250:
            return im.convert("RGB")
        base = Image.new("RGB", im.size, bg)
        base.paste(im, (0, 0), im.getchannel("A"))
        return base
    return im.convert("RGB")


def dominant(im):
    rgba = im.convert("RGBA")
    small = rgba.resize((40, 40), Image.BILINEAR)
    arr = np.asarray(small, dtype=np.float32)
    flat = arr.reshape(-1, 4)
    opaque = flat[flat[:, 3] > 40]
    rgb = opaque[:, :3] if len(opaque) else flat[:, :3]
    return tuple(int(v) for v in rgb.mean(axis=0))


def mirror_pad(art, target_w, target_h):
    """Place `art` centred and close the gap by mirroring its edge columns/rows."""
    canvas = Image.new("RGB", (target_w, target_h))
    x = (target_w - art.width) // 2
    y = (target_h - art.height) // 2
    canvas.paste(art, (x, y))
    if x > 0:
        lb = art.crop((0, 0, min(6, art.width), art.height)).transpose(Image.FLIP_LEFT_RIGHT)
        canvas.paste(lb.resize((x, art.height), Image.LANCZOS), (0, y))
    if target_w - x - art.width > 0:
        rb = art.crop((max(0, art.width - 6), 0, art.width, art.height)).transpose(Image.FLIP_LEFT_RIGHT)
        canvas.paste(rb.resize((target_w - x - art.width, art.height), Image.LANCZOS), (x + art.width, y))
    if y > 0:
        tb = art.crop((0, 0, art.width, min(6, art.height))).transpose(Image.FLIP_TOP_BOTTOM)
        canvas.paste(tb.resize((art.width, y), Image.LANCZOS), (x, 0))
    if target_h - y - art.height > 0:
        bb = art.crop((0, max(0, art.height - 6), art.width, art.height)).transpose(Image.FLIP_TOP_BOTTOM)
        canvas.paste(bb.resize((art.width, target_h - y - art.height), Image.LANCZOS), (x, y + art.height))
    return canvas


def blurred_backdrop(art, target_w, target_h):
    scale = max(target_w / art.width, target_h / art.height)
    bg = art.resize((max(target_w, int(art.width * scale)), max(target_h, int(art.height * scale))), Image.LANCZOS)
    left = (bg.width - target_w) // 2
    top = (bg.height - target_h) // 2
    bg = bg.crop((left, top, left + target_w, top + target_h)).filter(ImageFilter.GaussianBlur(18))
    bg = Image.eval(bg, lambda v: int(v * 0.55))
    layer = Image.new("RGB", (target_w, target_h))
    ax = (target_w - art.width) // 2
    ay = (target_h - art.height) // 2
    layer.paste(art, (ax, ay))
    mask = Image.new("L", (target_w, target_h), 255)
    d = ImageDraw.Draw(mask)
    d.rectangle((ax, ay, ax + art.width, ay + art.height), fill=0)
    mask = mask.filter(ImageFilter.GaussianBlur(10))
    return Image.composite(bg, layer, mask)


def logo_card(im, logo):
    tint = dominant(logo)
    top = tuple(int(c * 1.25) for c in tint)
    grad = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(grad)
    for y in range(H):
        t = y / (H - 1)
        c = tuple(int(top[i] * (1 - t) + tint[i] * 0.55 * t) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    glow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(glow).ellipse((W * 0.05, H * 0.10, W * 0.95, H * 0.78), fill=70)
    glow = glow.filter(ImageFilter.GaussianBlur(40))
    grad = Image.composite(Image.new("RGB", (W, H), (255, 235, 200)), grad, glow)

    target_w = int(W * 0.86)
    scale = target_w / logo.width
    lg = logo.resize((target_w, max(1, int(logo.height * scale))), Image.LANCZOS)
    if lg.height > int(H * 0.72):
        scale = int(H * 0.72) / logo.height
        lg = logo.resize((max(1, int(logo.width * scale)), int(H * 0.72)), Image.LANCZOS)
    x = (W - lg.width) // 2
    y = int(H * 0.46 - lg.height / 2)
    grad.paste(lg, (x, y), lg if lg.mode == "RGBA" else None)
    return grad


def finish(canvas):
    arr = np.asarray(canvas.crop((0, H - 8, W, H)), dtype=np.float32).reshape(-1, 3).mean(axis=0)
    base = tuple(int(v) for v in np.clip(arr * 0.40, 10, 255))
    g = Image.new("L", (1, H), 0)
    gd = ImageDraw.Draw(g)
    y0 = int(H * 0.84)
    for y in range(H):
        t = 0.0 if y < y0 else min(1.0, (y - y0) / (H - y0))
        gd.point((0, y), fill=int(255 * (t ** 2.1) * 0.88))
    g = g.resize((W, H)).filter(ImageFilter.GaussianBlur(6))
    canvas = Image.composite(Image.new("RGB", (W, H), base), canvas, g)

    d = ImageDraw.Draw(canvas)
    f = ImageFont.truetype(REG, BRAND_SIZE)
    widths = [d.textlength(c, font=f) for c in BRAND]
    x = (W - (sum(widths) + BRAND_TRACK * (len(BRAND) - 1))) / 2
    for c, ww in zip(BRAND, widths):
        d.text((x, H - 14), c, font=f, fill=(255, 255, 255, 236), anchor="lm")
        x += ww + BRAND_TRACK

    S = 4
    mask = Image.new("L", (W * S, H * S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, W * S - 1, H * S - 1), radius=16 * S, fill=255)
    out = canvas.convert("RGBA")
    out.putalpha(mask.resize((W, H), Image.LANCZOS))
    return out


def build(path):
    raw = Image.open(path)
    kind = "art"
    if alpha_info(raw) > 0.15 and raw.width >= raw.height:
        kind = "logo"
    if kind == "logo":
        logo = raw.convert("RGBA")
        return finish(logo_card(raw, logo)), kind

    im = flatten(raw)
    im = im.crop((0, 0, im.width, int(im.height * 0.94)))

    # pick the cheaper of "crop the sides" vs "pad the sides"
    w1 = im.width * (H / im.height)
    loss_crop = max(0.0, (w1 - W) / w1)
    h2 = im.height * (W / im.width)
    loss_pad = max(0.0, (H - h2) / H)

    if loss_pad <= loss_crop:
        art = im.resize((W, max(1, int(h2))), Image.LANCZOS)
        if art.height > H:
            top = (art.height - H) // 2
            art = art.crop((0, top, W, top + H))
        canvas = mirror_pad(art, W, H) if loss_pad <= 0.15 else blurred_backdrop(art, W, H)
        kind = "pad" if loss_pad <= 0.15 else "blur-bg"
    else:
        art = im.resize((max(1, int(w1)), H), Image.LANCZOS)
        left = (art.width - W) // 2
        canvas = art.crop((left, 0, left + W, H))
        kind = "cover"
    return finish(canvas.filter(ImageFilter.UnsharpMask(radius=1.0, percent=55, threshold=3))), kind


games = json.load(open(os.path.join(ROOT, "games.json"), encoding="utf-8"))
res = json.load(open(os.path.join(ROOT, "raw", "resolve.json"), encoding="utf-8"))
have = {r["game"] for r in res if r.get("portrait")}
missing = [g for g in games if g not in have]

files = {f: norm(os.path.splitext(f)[0]) for f in os.listdir(SRC_DIR)
         if os.path.splitext(f)[1].lower() in {".jpg", ".jpeg", ".png", ".webp"}}
lookup = {}
for f, n in files.items():
    lookup[norm(ALIASES.get(os.path.splitext(f)[0].lower(), os.path.splitext(f)[0]))] = f

report = []
tiles = []
for g in missing:
    key = norm(g)
    f = lookup.get(key)
    if not f:
        import difflib
        cand = difflib.get_close_matches(key, list(lookup), n=1, cutoff=0.72)
        f = lookup[cand[0]] if cand else None
    if not f:
        report.append({"game": g, "status": "no-file"})
        print(f"MISS {g}")
        continue
    tile, kind = build(os.path.join(SRC_DIR, f))
    idx = games.index(g) + 1
    fn = f"{idx:03d}_{key[:40]}_218x288.webp"
    tile.save(os.path.join(OUT, fn), format="WEBP", quality=90, method=6, exact=True)
    report.append({"game": g, "status": "ok", "file": fn, "source": f, "mode": kind})
    tiles.append((g, tile))
    print(f"OK   {kind:8s} {g[:40]:42s} <- {f[:44]}")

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


contact_sheet(tiles, os.path.join(PREV, "provided_sheet2.png"))
print(f"\nbuilt {len(tiles)} / {len(missing)}")

