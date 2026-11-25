"""Cover-crop tiles: no padding (no squeeze), no bottom bar, rounded corners.

Crop window is positioned on the artwork's logo band when one can be detected,
so the title survives the crop; otherwise the window is centred.
"""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np

SRC_DIR = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218\raw\portrait"
BASE = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218"
OUT = os.path.join(BASE, "test2")
os.makedirs(OUT, exist_ok=True)
W, H = 218, 288
RATIO = W / H
FONT = r"C:\Windows\Fonts\arialbd.ttf"


def logo_band(im):
    """Find the row band with the strongest horizontal edge energy in the lower 3/4."""
    g = im.convert("L").resize((240, max(1, round(240 * im.height / im.width))), Image.BILINEAR)
    a = np.asarray(g, dtype=np.float32)
    dx = np.abs(np.diff(a, axis=1)).mean(axis=1)
    h = len(dx)
    lo, hi = int(h * 0.30), int(h * 0.97)
    seg = dx[lo:hi]
    if seg.size < 20:
        return None
    med = np.median(dx) + 1e-6
    hot = seg > med * 1.55
    # longest run of hot rows
    best, cur, start = (0, 0, 0), 0, None
    for i, v in enumerate(hot):
        if v and cur == 0:
            start = i
        if v:
            cur += 1
            if cur > best[0]:
                best = (cur, start, i)
        else:
            cur = 0
    run, s, e = best
    if run < h * 0.03:
        return None
    top = (lo + s) / h * im.height
    bot = (lo + e) / h * im.height
    return top, bot


def crop_cover(im):
    crop_h = int(round(im.width / RATIO))
    if crop_h >= im.height:
        return im
    slack = im.height - crop_h
    band = logo_band(im)
    if band:
        top, bot = band
        want = (top + bot) / 2 - 0.68 * crop_h
        t = int(round(min(max(want, 0), slack)))
        # keep the whole band inside the frame if possible
        t = int(min(t, max(0, top - 0.015 * im.height)))
        if t + crop_h < bot + 0.02 * im.height:
            t = int(max(0, min(slack, bot + 0.02 * im.height - crop_h)))
    else:
        t = slack // 2
    return im.crop((0, t, im.width, t + crop_h))


def rounded(im, radius):
    S = 4
    mask = Image.new("L", (W * S, H * S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, W * S - 1, H * S - 1), radius=radius * S, fill=255)
    out = im.convert("RGBA")
    out.putalpha(mask.resize((W, H), Image.LANCZOS))
    return out


def build(slug, text=True, radius=16, tag="PLAYTECH"):
    src = Image.open(os.path.join(SRC_DIR, f"media.royalpanda.com__{slug}-portrait.jpg")).convert("RGB")
    band = logo_band(src)
    im = crop_cover(src).resize((W, H), Image.LANCZOS)
    im = im.filter(ImageFilter.UnsharpMask(radius=1.0, percent=55, threshold=3))

    if text:
        d = ImageDraw.Draw(im)
        f = ImageFont.truetype(FONT, 10)
        tr = 2.6
        widths = [d.textlength(c, font=f) for c in tag]
        total = sum(widths) + tr * (len(tag) - 1)
        x = (W - total) / 2
        y = H - 15
        for c, ww in zip(tag, widths):
            d.text((x + 1, y + 1), c, font=f, fill=(0, 0, 0, 190), anchor="lm")
            d.text((x, y), c, font=f, fill=(255, 255, 255, 250), anchor="lm")
            x += ww + tr

    tile = rounded(im, radius)
    name = f"{slug}{'' if text else '_notext'}"
    tile.save(os.path.join(OUT, name + ".webp"), format="WEBP", quality=90, method=6, exact=True)
    tile.save(os.path.join(OUT, name + ".png"))
    info = f"band={tuple(round(v) for v in band) if band else None}"
    print(f"{name:34s} {os.path.getsize(os.path.join(OUT, name + '.webp'))/1024:5.1f}KB  {info}")
    return tile


tiles = [
    ("sakura-fortune", True),
    ("sakura-fortune", False),
    ("buffalo-blitz", True),
    ("piggies-and-diamonds", True),
]
imgs = [build(s, t) for s, t in tiles]

pad = 12
sheet = Image.new("RGB", (len(imgs) * (W + pad) + pad, H + pad * 2), (248, 248, 250))
for i, im in enumerate(imgs):
    sheet.paste(im, (pad + i * (W + pad), pad), im)
sheet.save(os.path.join(OUT, "preview.png"))
print("preview written")
