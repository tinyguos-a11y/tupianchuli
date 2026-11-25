"""Cover leftover third-party provider marks at the bottom of a tile and put our own
brand line in their place."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

B = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218"
OUT = os.path.join(B, "output_final")
BOLD = r"C:\Windows\Fonts\arialbd.ttf"
W, H = 218, 288

TARGETS = ["033_orianasorbs_218x288.webp", "054_heheyang_218x288.webp", "074_catrinascoins_218x288.webp"]
BAND_TOP = 244


def clean(path):
    im = Image.open(path).convert("RGB")
    patch = im.crop((0, BAND_TOP - 12, W, BAND_TOP - 2))
    a = np.asarray(patch, dtype=np.float32)
    base = a.mean(axis=0)                       # one colour per column
    h = H - BAND_TOP
    rows = np.repeat(base[None, :, :], h, axis=0)
    # fade slightly darker towards the bottom for depth
    fade = np.linspace(1.0, 0.90, h, dtype=np.float32)[:, None, None]
    band = Image.fromarray(np.clip(rows * fade, 0, 255).astype(np.uint8), "RGB")
    band = band.filter(ImageFilter.GaussianBlur(3))
    canvas = im.copy()
    canvas.paste(band, (0, BAND_TOP))

    d = ImageDraw.Draw(canvas)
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
    tile = canvas.convert("RGBA")
    tile.putalpha(m.resize((W, H), Image.LANCZOS))
    tile.save(path, format="WEBP", quality=92, method=6, exact=True)
    print("cleaned", os.path.basename(path))


for fn in TARGETS:
    p = os.path.join(OUT, fn)
    if os.path.exists(p):
        clean(p)
    else:
        print("missing", fn)
