"""Batch composer - final rules.

Per tile:
  1. pick the source (user-supplied art in playtech/, else the CDN portrait)
  2. trim any baked provider strip at the bottom (per-file table)
  3. detect the game logo's horizontal extent
  4. if the logo fits inside the 3:4 crop -> centre crop on the logo
     else -> keep the whole logo and extend the background top/bottom
  5. bold PLAYTECH on a soft scrim (skipped when the art already carries one)
  6. 16 px rounded alpha, WebP q92
"""
import difflib, json, os, re
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from paths import ROOT

SUPPLIED = os.path.join(ROOT, "playtech")
CDN = os.path.join(ROOT, "raw", "portrait")
OUT = os.path.join(ROOT, "output_final")
PREV = os.path.join(ROOT, "preview_final")
W, H = 218, 288
RATIO = W / H
BOLD = r"C:\Windows\Fonts\arialbd.ttf"
BRAND, BRAND_SIZE, BRAND_TRACK = "PLAYTECH", 13, 2.8

# keep-fraction overrides for supplied art whose bottom carries someone else's brand
SUPPLIED_TRIM = {
    "fatchoychoysun": 1.0,
    "jmanialocohabanero": 1.0,
    "piggiesandthebankcashcollectandlink": 1.0,
    "stampederushtrident": 0.94,
}
SUPPLIED_DEFAULT_TRIM = 0.88

# art already carries the PLAYTECH mark -> do not add ours
NO_BRAND = {"madhitsavannah", "wolvescashcollectandlink"}

ALIASES = {
    "gold hit o\u2019reilly\u2019s riches": "play gold hit: o\u2019reilly\u2019s riches",
    "gold trio leprechaun's luck race bonanzas": "gold trio: leprechaun's luck race bonanza",
    "gold trio leprechaun's lucks": "gold trio: leprechaun's luck",
    "leprechaun's luckmega cash collect,jpg": "leprechaun's luck: mega cash collect",
}


def norm(t):
    t = t.lower().replace("\u2019", "'").replace("&", " and ")
    return re.sub(r"[^a-z0-9]+", "", t)


def logo_box(im):
    """Return (x0, x1, y0, y1) of the logo block in source pixels."""
    w = 400
    h = max(1, round(im.height * w / im.width))
    g = np.asarray(im.convert("L").resize((w, h), Image.BILINEAR), dtype=np.float32)
    rows = np.abs(np.diff(g, axis=1)).mean(axis=1)
    lo = int(h * 0.35)
    seg = rows[lo:]
    if seg.size < 10:
        return None
    thr = seg.max() * 0.55
    hot = [i + lo for i, v in enumerate(seg) if v > thr]
    if not hot:
        return None
    r0, r1 = min(hot), max(hot)
    band = g[max(0, r0 - 4):min(h, r1 + 5), :]
    cols = np.abs(np.diff(band, axis=0)).mean(axis=0)
    idx = [i for i, v in enumerate(cols) if v > cols.max() * 0.35]
    if not idx:
        return None
    return (min(idx) / w * im.width, max(idx) / w * im.width,
            r0 / h * im.height, r1 / h * im.height)


def flatten(im, bg=(18, 16, 14)):
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        if im.getchannel("A").getextrema()[0] > 250:
            return im.convert("RGB")
        base = Image.new("RGB", im.size, bg)
        base.paste(im, (0, 0), im.getchannel("A"))
        return base
    return im.convert("RGB")


def extend_band(edge_row, height, from_bottom, darken=0.80):
    base = np.asarray(edge_row, dtype=np.float32)
    t = np.linspace(0, 1, height, dtype=np.float32)[:, None, None]
    factor = 1.0 - (1.0 - darken) * (t if from_bottom else t[::-1])
    band = np.clip(base[None, :, :] * factor, 0, 255).astype(np.uint8)
    return Image.fromarray(band, "RGB").filter(ImageFilter.GaussianBlur(4))


def compose(im, box, trim, brand=True):
    if trim < 1.0:
        im = im.crop((0, 0, im.width, int(im.height * trim)))

    cx = (box[0] + box[1]) / 2 if box else im.width / 2
    logo_w = (box[1] - box[0]) if box else im.width

    scale_h = H / im.height
    w_at_full_h = im.width * scale_h

    if w_at_full_h >= W:
        # tall enough to fill: crop the sides (or extend up/down if the logo is wider)
        if logo_w * scale_h <= W * 0.985:
            art = im.resize((round(w_at_full_h), H), Image.LANCZOS)
            left = int(round(cx * scale_h - W / 2))
            left = max(0, min(art.width - W, left))
            art = art.crop((left, 0, left + W, H))
            mode = "crop"
        else:
            art = im.resize((W, round(im.height * (W / im.width))), Image.LANCZOS)
            pad = H - art.height
            canvas = Image.new("RGB", (W, H))
            if pad > 0:
                tp, bp = pad // 2, pad - pad // 2
                a = np.asarray(art, dtype=np.float32)
                canvas.paste(extend_band(a[1, :, :], tp, True), (0, 0))
                canvas.paste(art, (0, tp))
                canvas.paste(extend_band(a[a.shape[0] - 2, :, :], bp, False), (0, tp + art.height))
            else:
                top = (art.height - H) // 2
                canvas.paste(art.crop((0, top, W, top + H)), (0, 0))
            art = canvas
            mode = "extend"
    else:
        # narrower than 3:4 -> keep the height and close the sides with mirrored edges
        art = im.resize((round(w_at_full_h), H), Image.LANCZOS)
        pad = W - art.width
        lx = pad // 2
        canvas = Image.new("RGB", (W, H))
        canvas.paste(art, (lx, 0))
        if lx > 0:
            lb = art.crop((0, 0, min(6, art.width), H)).transpose(Image.FLIP_LEFT_RIGHT)
            canvas.paste(lb.resize((lx, H), Image.LANCZOS), (0, 0))
        if pad - lx > 0:
            rb = art.crop((max(0, art.width - 6), 0, art.width, H)).transpose(Image.FLIP_LEFT_RIGHT)
            canvas.paste(rb.resize((pad - lx, H), Image.LANCZOS), (lx + art.width, 0))
        art = canvas
        mode = "pad"

    art = art.filter(ImageFilter.UnsharpMask(radius=1.0, percent=55, threshold=3))

    # if the artwork's logo runs into the bottom edge, shorten the art by 20 px and
    # continue its own bottom colour as a thin strip that carries the brand line
    g = np.asarray(art.convert("L"), dtype=np.float32)
    energy = np.abs(np.diff(g, axis=1)).mean(axis=1)
    busy_bottom = energy[-14:].mean() > max(8.0, np.median(energy) * 1.20)
    logo_low = bool(box) and (box[3] / im.height) > 0.93
    if brand and (busy_bottom or logo_low):
        strip_h = 20
        small = art.resize((W, H - strip_h), Image.LANCZOS)
        a2 = np.asarray(small, dtype=np.float32)
        canvas2 = Image.new("RGB", (W, H))
        canvas2.paste(small, (0, 0))
        canvas2.paste(extend_band(a2[a2.shape[0] - 2, :, :], strip_h, False, darken=0.86), (0, H - strip_h))
        art = canvas2

    place = "bottom"
    if brand and place == "bottom":
        scrim = Image.new("L", (1, H), 0)
        sd = ImageDraw.Draw(scrim)
        y0 = H - 42
        for y in range(H):
            t = 0.0 if y < y0 else min(1.0, (y - y0) / (H - y0))
            sd.point((0, y), fill=int(255 * (t ** 1.5) * 0.62))
        scrim = scrim.resize((W, H)).filter(ImageFilter.GaussianBlur(6))
        art = Image.composite(Image.new("RGB", (W, H), (10, 8, 12)), art, scrim)

        d = ImageDraw.Draw(art)
        f = ImageFont.truetype(BOLD, BRAND_SIZE)
        widths = [d.textlength(c, font=f) for c in BRAND]
        x = (W - (sum(widths) + BRAND_TRACK * (len(BRAND) - 1))) / 2
        for c, ww in zip(BRAND, widths):
            d.text((x, H - 15), c, font=f, fill=(255, 255, 255, 252), anchor="lm")
            x += ww + BRAND_TRACK

    S = 4
    m = Image.new("L", (W * S, H * S), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, W * S - 1, H * S - 1), radius=16 * S, fill=255)
    tile = art.convert("RGBA")
    tile.putalpha(m.resize((W, H), Image.LANCZOS))
    return tile, mode + ("-topbrand" if (brand and place == "top") else "")


games = json.load(open(os.path.join(ROOT, "games.json"), encoding="utf-8"))
res = json.load(open(os.path.join(ROOT, "raw", "resolve.json"), encoding="utf-8"))
cdn = {r["game"]: r for r in res if r.get("portrait")}

files = [f for f in os.listdir(SUPPLIED) if os.path.splitext(f)[1].lower() in {".jpg", ".jpeg", ".png", ".webp"}]
lookup = {}
for f in files:
    stem = os.path.splitext(f)[0]
    lookup[norm(ALIASES.get(stem.lower(), stem))] = f

rows = []
for i, name in enumerate(games, 1):
    key = norm(name)
    src, trim = None, 1.0
    if key in lookup:
        src = os.path.join(SUPPLIED, lookup[key])
        trim = SUPPLIED_TRIM.get(key, SUPPLIED_DEFAULT_TRIM)
    elif name in cdn:
        # a fuzzy filename match must never shadow real CDN art for this title
        src = cdn[name]["portrait"]
        if not os.path.exists(src):
            # resolve.json 可能来自另一台机器，按文件名回落到本地 raw/portrait
            local = os.path.join(CDN, os.path.basename(src))
            if os.path.exists(local):
                src = local
        trim = 0.92
    else:
        cand = difflib.get_close_matches(key, list(lookup), n=1, cutoff=0.90)
        if cand:
            src = os.path.join(SUPPLIED, lookup[cand[0]])
            trim = SUPPLIED_TRIM.get(cand[0], SUPPLIED_DEFAULT_TRIM)
    if not src or not os.path.exists(src):
        rows.append({"index": i, "game": name, "status": "no-source"})
        continue

    im = flatten(Image.open(src))
    box = logo_box(im)
    # never let the bottom trim cut into the logo block
    if box:
        need = (box[3] + 0.02 * im.height) / im.height
        trim = min(1.0, max(trim, need))
    tile, mode = compose(im, box, trim, brand=(key not in NO_BRAND))
    fn = f"{i:03d}_{key[:40]}_218x288.webp"
    tile.save(os.path.join(OUT, fn), format="WEBP", quality=92, method=6, exact=True)
    rows.append({"index": i, "game": name, "status": "ok", "file": fn, "mode": mode,
                 "bytes": os.path.getsize(os.path.join(OUT, fn))})
    print(f"{mode:6s} {fn}")

json.dump(rows, open(os.path.join(ROOT, "batch_manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
ok = sum(1 for r in rows if r["status"] == "ok")
print(f"\nbuilt {ok}/{len(games)}  (crop {sum(1 for r in rows if r.get('mode')=='crop')}, extend {sum(1 for r in rows if r.get('mode')=='extend')})")



