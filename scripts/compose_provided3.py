"""Final pass on the user-supplied artwork for the 34 titles.

Treatments:
  logo  - transparent logo cut-out -> themed gradient card
  pad   - small gap  -> mirror-extend the edges
  blur  - larger gap -> blurred cover backdrop + contained art
  cover - very wide art -> centre crop
"""
import difflib, json, os, re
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
    "gold hit o\u2019reilly\u2019s riches": "play gold hit: o\u2019reilly\u2019s riches",
    "gold trio leprechaun's luck race bonanzas": "gold trio: leprechaun's luck race bonanza",
    "gold trio leprachaun's lucks": "gold trio: leprechaun's luck",
    "gold trio leprechaun's lucks": "gold trio: leprechaun's luck",
    "leprechaun's luckmega cash collect,jpg": "leprechaun's luck: mega cash collect",
}


def norm(t):
    t = t.lower().replace("\u2019", "'").replace("&", " and ")
    return re.sub(r"[^a-z0-9]+", "", t)


def alpha_transparency(im):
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
    rgba = im.convert("RGBA").resize((40, 40), Image.BILINEAR)
    arr = np.asarray(rgba, dtype=np.float32).reshape(-1, 4)
    opaque = arr[arr[:, 3] > 40]
    rgb = opaque[:, :3] if len(opaque) else arr[:, :3]
    return tuple(int(v) for v in rgb.mean(axis=0))


def mirror_pad(art, tw, th):
    canvas = Image.new("RGB", (tw, th))
    x, y = (tw - art.width) // 2, (th - art.height) // 2
    canvas.paste(art, (x, y))
    if x > 0:
        b = art.crop((0, 0, min(6, art.width), art.height)).transpose(Image.FLIP_LEFT_RIGHT)
        canvas.paste(b.resize((x, art.height), Image.LANCZOS), (0, y))
    if tw - x - art.width > 0:
        w2 = tw - x - art.width
        b = art.crop((max(0, art.width - 6), 0, art.width, art.height)).transpose(Image.FLIP_LEFT_RIGHT)
        canvas.paste(b.resize((w2, art.height), Image.LANCZOS), (x + art.width, y))
    if y > 0:
        b = art.crop((0, 0, art.width, min(6, art.height))).transpose(Image.FLIP_TOP_BOTTOM)
        canvas.paste(b.resize((art.width, y), Image.LANCZOS), (x, 0))
    if th - y - art.height > 0:
        h2 = th - y - art.height
        b = art.crop((0, max(0, art.height - 6), art.width, art.height)).transpose(Image.FLIP_TOP_BOTTOM)
        canvas.paste(b.resize((art.width, h2), Image.LANCZOS), (x, y + art.height))
    return canvas


def blurred_backdrop(art, tw, th):
    scale = max(tw / art.width, th / art.height)
    bg = art.resize((max(tw, int(art.width * scale)), max(th, int(art.height * scale))), Image.LANCZOS)
    l, t = (bg.width - tw) // 2, (bg.height - th) // 2
    bg = bg.crop((l, t, l + tw, t + th)).filter(ImageFilter.GaussianBlur(18))
    bg = Image.eval(bg, lambda v: int(v * 0.55))
    layer = Image.new("RGB", (tw, th))
    ax, ay = (tw - art.width) // 2, (th - art.height) // 2
    layer.paste(art, (ax, ay))
    mask = Image.new("L", (tw, th), 255)
    ImageDraw.Draw(mask).rectangle((ax, ay, ax + art.width - 1, ay + art.height - 1), fill=0)
    return Image.composite(bg, layer, mask.filter(ImageFilter.GaussianBlur(10)))


def logo_card(logo):
    tint = dominant(logo)
    top = tuple(min(255, int(c * 1.35)) for c in tint)
    grad = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(grad)
    for y in range(H):
        t = y / (H - 1)
        c = tuple(int(top[i] * (1 - t) + tint[i] * 0.45 * t) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    glow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(glow).ellipse((W * 0.05, H * 0.08, W * 0.95, H * 0.80), fill=80)
    glow = glow.filter(ImageFilter.GaussianBlur(40))
    grad = Image.composite(Image.new("RGB", (W, H), (255, 238, 205)), grad, glow)

    max_w = int(W * 0.88)
    max_h = int(H * 0.66)
    scale = min(max_w / logo.width, max_h / logo.height)
    lg = logo.resize((max(1, int(logo.width * scale)), max(1, int(logo.height * scale))), Image.LANCZOS)
    grad.paste(lg, ((W - lg.width) // 2, int(H * 0.44 - lg.height / 2)), lg)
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
    if alpha_transparency(raw) > 0.15 and raw.width >= raw.height:
        return finish(logo_card(raw.convert("RGBA"))), "logo"

    im = flatten(raw)
    im = im.crop((0, 0, im.width, int(im.height * 0.94)))

    w_after_height = im.width * (H / im.height)
    loss_crop = max(0.0, (w_after_height - W) / w_after_height)
    h_after_width = im.height * (W / im.width)
    loss_pad = max(0.0, (H - h_after_width) / H)

    if loss_pad <= loss_crop:
        art = im.resize((W, max(1, int(round(h_after_width)))), Image.LANCZOS)
        if art.height > H:
            top = (art.height - H) // 2
            art = art.crop((0, top, W, top + H))
        if loss_pad <= 0.15:
            canvas, kind = mirror_pad(art, W, H), "pad"
        else:
            canvas, kind = blurred_backdrop(art, W, H), "blur"
    else:
        art = im.resize((max(1, int(round(w_after_height))), H), Image.LANCZOS)
        left = (art.width - W) // 2
        canvas, kind = art.crop((left, 0, left + W, H)), "cover"
    return finish(canvas.filter(ImageFilter.UnsharpMask(radius=1.0, percent=55, threshold=3))), kind


games = json.load(open(os.path.join(ROOT, "games.json"), encoding="utf-8"))
res = json.load(open(os.path.join(ROOT, "raw", "resolve.json"), encoding="utf-8"))
have = {r["game"] for r in res if r.get("portrait")}
missing = [g for g in games if g not in have]

files = [f for f in os.listdir(SRC_DIR) if os.path.splitext(f)[1].lower() in {".jpg", ".jpeg", ".png", ".webp"}]
lookup = {}
for f in files:
    stem = os.path.splitext(f)[0]
    key = norm(ALIASES.get(stem.lower(), stem))
    lookup[key] = f

report, tiles = [], []
for g in missing:
    key = norm(g)
    f = lookup.get(key)
    if not f:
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
    print(f"OK   {kind:5s} {g[:40]:42s} <- {f[:46]}")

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
