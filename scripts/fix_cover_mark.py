"""Single-tile fixer: cover a baked provider line with the artwork's own background
and write our brand in its place.

    python fix_cover_mark.py "Mad Hit Diamonds"
"""
import difflib, json, os, re, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

B = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218"
OUT = os.path.join(B, "output_final")
PREV = os.path.join(B, "preview_final")
SUPPLIED = os.path.join(B, "playtech")
W, H = 218, 288
BOLD = r"C:\Windows\Fonts\arialbd.ttf"

ALIASES = {
    "gold hit o\u2019reilly\u2019s riches": "play gold hit: o\u2019reilly\u2019s riches",
    "gold trio leprechaun's luck race bonanzas": "gold trio: leprechaun's luck race bonanza",
    "gold trio leprechaun's lucks": "gold trio: leprechaun's luck",
    "leprechaun's luckmega cash collect,jpg": "leprechaun's luck: mega cash collect",
}


def norm(t):
    t = t.lower().replace("\u2019", "'").replace("&", " and ")
    return re.sub(r"[^a-z0-9]+", "", t)


def find_source(game):
    key = norm(game)
    files = [f for f in os.listdir(SUPPLIED) if os.path.splitext(f)[1].lower() in {".jpg", ".jpeg", ".png", ".webp"}]
    lookup = {}
    for f in files:
        stem = os.path.splitext(f)[0]
        lookup[norm(ALIASES.get(stem.lower(), stem))] = f
    if key in lookup:
        return os.path.join(SUPPLIED, lookup[key])
    cdn = {r["game"]: r for r in json.load(open(os.path.join(B, "raw", "resolve.json"), encoding="utf-8"))
           if r.get("portrait")}
    if game in cdn:
        return cdn[game]["portrait"]
    cand = difflib.get_close_matches(key, list(lookup), n=1, cutoff=0.90)
    return os.path.join(SUPPLIED, lookup[cand[0]]) if cand else None


def build(game):
    src = find_source(game)
    if not src:
        print("no source for", game)
        return
    raw = Image.open(src)
    if raw.mode in ("RGBA", "LA", "P"):
        raw = raw.convert("RGBA")
        bg = Image.new("RGB", raw.size, (12, 12, 16))
        bg.paste(raw, (0, 0), raw.getchannel("A"))
        im = bg
    else:
        im = raw.convert("RGB")
    print("source", os.path.basename(src), im.size)

    scale = H / im.height
    art = im.resize((round(im.width * scale), H), Image.LANCZOS)
    if art.width > W:
        left = (art.width - W) // 2
        art = art.crop((left, 0, left + W, H))
    elif art.width < W:
        canvas = Image.new("RGB", (W, H))
        canvas.paste(art, ((W - art.width) // 2, 0))
        art = canvas

    a = np.asarray(art, dtype=np.float32).copy()
    g = np.asarray(art.convert("L"), dtype=np.float32)
    bright = (g > 180).sum(axis=1)
    rows = [y for y in range(int(H * 0.80), H) if bright[y] > W * 0.03]
    text_top = min(rows) if rows else int(H * 0.88)
    top = max(int(H * 0.80), text_top - 12)
    print("text top", text_top, "cover from", top)

    for y in range(top, H):
        lcol = np.median(a[y, 4:24], axis=0)
        rcol = np.median(a[y, W - 24:W - 4], axis=0)
        a[y, :, :] = (lcol + rcol) / 2

    band = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB").filter(ImageFilter.GaussianBlur(7))
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    md.rectangle((0, top + 6, W, H), fill=255)
    for k in range(6):
        md.line([(0, top + k), (W, top + k)], fill=int(255 * k / 6))
    art = Image.composite(band, art, mask.filter(ImageFilter.GaussianBlur(3)))

    d = ImageDraw.Draw(art)
    f = ImageFont.truetype(BOLD, 13)
    text, tr = "PLAYTECH", 2.8
    widths = [d.textlength(c, font=f) for c in text]
    x = (W - (sum(widths) + tr * (len(text) - 1))) / 2
    for c, ww in zip(text, widths):
        d.text((x, H - 15), c, font=f, fill=(255, 255, 255, 252), anchor="lm")
        x += ww + tr

    S = 4
    m = Image.new("L", (W * S, H * S), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, W * S - 1, H * S - 1), radius=16 * S, fill=255)
    tile = art.convert("RGBA")
    tile.putalpha(m.resize((W, H), Image.LANCZOS))

    games = json.load(open(os.path.join(B, "games.json"), encoding="utf-8"))
    idx = games.index(game) + 1
    name = f"{idx:03d}_{norm(game)[:40]}_218x288.webp"
    tile.save(os.path.join(OUT, name), format="WEBP", quality=92, method=6, exact=True)
    tile.save(os.path.join(PREV, "fixed_" + name.replace(".webp", ".png")))
    print("saved", name, round(os.path.getsize(os.path.join(OUT, name)) / 1024, 1), "KB")


if __name__ == "__main__":
    build(sys.argv[1])
