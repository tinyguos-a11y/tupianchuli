"""Single-tile fixer: rebuild one tile from its source without trimming and without
adding our brand line (use when the artwork already carries a provider mark).

    python fix_nobrand.py "Gold Hit: Viva Las Robot"
"""
import difflib, json, os, re, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

B = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218"
OUT = os.path.join(B, "output_final")
PREV = os.path.join(B, "preview_final")
SUPPLIED = os.path.join(B, "playtech")
W, H = 218, 288


def norm(t):
    t = t.lower().replace("\u2019", "'").replace("&", " and ")
    return re.sub(r"[^a-z0-9]+", "", t)


ALIASES = {
    "gold hit o\u2019reilly\u2019s riches": "play gold hit: o\u2019reilly\u2019s riches",
    "gold trio leprechaun's luck race bonanzas": "gold trio: leprechaun's luck race bonanza",
    "gold trio leprechaun's lucks": "gold trio: leprechaun's luck",
    "leprechaun's luckmega cash collect,jpg": "leprechaun's luck: mega cash collect",
}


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
        bg = Image.new("RGB", raw.size, (14, 12, 10))
        bg.paste(raw, (0, 0), raw.getchannel("A"))
        im = bg
    else:
        im = raw.convert("RGB")
    print("source", os.path.basename(src), im.size)

    scale = max(W / im.width, H / im.height)
    art = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    left = (art.width - W) // 2
    top = (art.height - H) // 2
    art = art.crop((left, top, left + W, top + H))
    art = art.filter(ImageFilter.UnsharpMask(radius=1.0, percent=55, threshold=3))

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
