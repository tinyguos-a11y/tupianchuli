"""Paint out leftover third-party provider marks on the finished tiles and lay our own
brand line on top."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

B = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218"
OUT = os.path.join(B, "output_final")
BOLD = r"C:\Windows\Fonts\arialbd.ttf"
W, H = 218, 288

TARGETS = {
    "033_orianasorbs_218x288.webp": (26, 40),
    "054_heheyang_218x288.webp": (26, 40),
    "074_catrinascoins_218x288.webp": (26, 40),
}


def clean(path, band_top, band_h):
    im = Image.open(path).convert("RGB")
    arr = np.asarray(im, dtype=np.float32)
    src = im.crop((0, band_top - 10, W, band_top - 2))
    a = np.asarray(src, dtype=np.float32)
    canvas = im.copy()
    band = Image.fromarray(np.repeat(a[[0], :, :], band_h, axis=0).astype(np.uint8), "RGB")
    band = band.filter(ImageFilter.GaussianBlur(6))
    canvas.paste(band, (0, band_top))
    # feather the join
    top_strip = im.crop((0, band_top, W, band_top + 10))
    mask = Image.new("L", (W, band_h), 255)
    md = ImageDraw.Draw(mask)
    for y in range(10):
        md.line([(0, y), (W, y)], fill=int(255 * y / 10))
    canvas.paste(top_strip, (0, band_top), mask.crop((0, 0, W, 10)).resize((W, 10)))
    canvas = canvas.filter(ImageFilter.GaussianBlur(0.4))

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


for fn, (top, h) in TARGETS.items():
    p = os.path.join(OUT, fn)
    if os.path.exists(p):
        clean(p, top, h)
    else:
        print("missing", fn)

