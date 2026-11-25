"""FashionTV Bank Cash Collect (224x462, very tall) -> two candidate treatments.

A: trim the white margin + phone bezel, then crop to 3:4 anchored at the bottom
   (keeps the logo and the outfit, loses the head)
B: trim the same, keep the whole figure, close the width by mirroring the dark
   interior background (keeps everything, adds narrow side bars)
"""
import json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218"
SRC = r"C:\Users\neo\.dsh\attachments\v1\objects\6e\6ecd96dd71457bee609d813d0f9109664eee70395f9761e545745f1037d697e4"
PREV = os.path.join(ROOT, "preview_final")
OUT = os.path.join(ROOT, "output_final")
W, H = 218, 288
BOLD = r"C:\Windows\Fonts\arialbd.ttf"

im = Image.open(SRC).convert("RGB")
print("source", im.size)

# --- strip the white margin + black bezel ---------------------------------
a = np.asarray(im, dtype=np.float32).mean(axis=2)
rows = [y for y in range(im.height) if a[y].std() > 12]
cols = [x for x in range(im.width) if a[:, x].std() > 12]
top, bot = min(rows), max(rows)
left, right = min(cols), max(cols)
inner = im.crop((left + 8, top + 10, right - 8, bot - 10))
print("inner", inner.size)


def brand(art):
    d = ImageDraw.Draw(art)
    f = ImageFont.truetype(BOLD, 12)
    text, tr = "PLAYTECH", 2.6
    widths = [d.textlength(c, font=f) for c in text]
    x = (W - (sum(widths) + tr * (len(text) - 1))) / 2
    for c, ww in zip(text, widths):
        d.text((x + 1, H - 11), c, font=f, fill=(0, 0, 0, 190), anchor="lm")
        d.text((x, H - 12), c, font=f, fill=(255, 255, 255, 250), anchor="lm")
        x += ww + tr
    return art


def rounded(art):
    S = 4
    mask = Image.new("L", (W * S, H * S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, W * S - 1, H * S - 1), radius=16 * S, fill=255)
    t = art.convert("RGBA")
    t.putalpha(mask.resize((W, H), Image.LANCZOS))
    return t


# --- A: cover crop, anchored to the bottom --------------------------------
scale = max(W / inner.width, H / inner.height)
a1 = inner.resize((round(inner.width * scale), round(inner.height * scale)), Image.LANCZOS)
leftx = (a1.width - W) // 2
a1 = a1.crop((leftx, a1.height - H, leftx + W, a1.height))
a1 = a1.filter(ImageFilter.UnsharpMask(radius=1.1, percent=60, threshold=3))
A = rounded(brand(a1))

# --- B: contain + mirror the dark sides -----------------------------------
scale = H / inner.height
b = inner.resize((round(inner.width * scale), H), Image.LANCZOS)
canvas = Image.new("RGB", (W, H))
pad = W - b.width
lx = pad // 2
canvas.paste(b, (lx, 0))
lb = b.crop((0, 0, min(8, b.width), H)).transpose(Image.FLIP_LEFT_RIGHT)
rb = b.crop((max(0, b.width - 8), 0, b.width, H)).transpose(Image.FLIP_LEFT_RIGHT)
canvas.paste(lb.resize((lx, H), Image.LANCZOS), (0, 0))
canvas.paste(rb.resize((pad - lx, H), Image.LANCZOS), (lx + b.width, 0))
canvas = canvas.filter(ImageFilter.UnsharpMask(radius=1.1, percent=60, threshold=3))
B = rounded(brand(canvas))

# softer alternative: blurred cover backdrop instead of mirrored bars
scale2 = max(W / inner.width, H / inner.height)
bg = inner.resize((round(inner.width * scale2), round(inner.height * scale2)), Image.LANCZOS)
bg = bg.crop(((bg.width - W) // 2, (bg.height - H) // 2, (bg.width - W) // 2 + W, (bg.height - H) // 2 + H))
bg = bg.filter(ImageFilter.GaussianBlur(16))
bg = Image.eval(bg, lambda v: int(v * 0.55))
canvas2 = bg.copy()
canvas2.paste(b, (lx, 0))
canvas2 = canvas2.filter(ImageFilter.UnsharpMask(radius=1.1, percent=60, threshold=3))
B2 = rounded(brand(canvas2))

games = json.load(open(os.path.join(ROOT, "games.json"), encoding="utf-8"))
idx = games.index("FashionTV Bank Cash Collect") + 1
A.save(os.path.join(PREV, "fashiontv_A.png"))
B.save(os.path.join(OUT, f"{idx:03d}_fashiontvbankcashcollect_218x288.webp"), format="WEBP", quality=90, method=6, exact=True)
B.save(os.path.join(PREV, "fashiontv_B.png"))
B2.save(os.path.join(PREV, "fashiontv_B2.png"))
print("B saved as the default; A kept as preview")

