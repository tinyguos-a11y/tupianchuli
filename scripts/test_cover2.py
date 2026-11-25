"""Cover-crop tiles, no padding, no bottom bar, rounded corners.

The crop window is anchored on the artwork's logo band: the bottom of the title
is placed at 86 % of the frame, so the title is never cut, and the leftover
height comes off the top (sky) and the empty foreground.
"""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np

SRC_DIR = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218\raw\portrait"
OUT = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218\test2"
os.makedirs(OUT, exist_ok=True)
W, H = 218, 288
RATIO = W / H
FONT = r"C:\Windows\Fonts\arialbd.ttf"
LOGO_BOTTOM_AT = 0.86


def logo_bottom(im):
    g = im.convert("L").resize((240, max(1, round(240 * im.height / im.width))), Image.BILINEAR)
    a = np.asarray(g, dtype=np.float32)
    dx = np.abs(np.diff(a, axis=1)).mean(axis=1)
    h = len(dx)
    lo = int(h * 0.42)
    seg = dx[lo:]
    if seg.size < 20:
        return None
    thr = np.median(dx) * 1.5
    runs, cur = [], None
    for i, v in enumerate(seg):
        if v > thr:
            if cur is None:
                cur = i
            last = i
        elif cur is not None:
            if last - cur >= h * 0.04:
                runs.append((cur + lo, last + lo))
            cur = None
    if cur is not None and last - cur >= h * 0.04:
        runs.append((cur + lo, last + lo))
    if not runs:
        # fall back to the single hottest row
        j = int(np.argmax(seg)) + lo
        return j / h * im.height
    return runs[-1][1] / h * im.height


def crop_cover(im):
    crop_h = int(round(im.width / RATIO))
    if crop_h >= im.height:
        return im, 0
    slack = im.height - crop_h
    lb = logo_bottom(im)
    if lb is None:
        return im.crop((0, int(slack * 0.6), im.width, int(slack * 0.6) + crop_h)), int(slack * 0.6)
    t = int(round(lb - LOGO_BOTTOM_AT * crop_h))
    t = max(0, min(slack, t))
    return im.crop((0, t, im.width, t + crop_h)), t


def rounded(im, radius=16):
    S = 4
    mask = Image.new("L", (W * S, H * S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, W * S - 1, H * S - 1), radius=radius * S, fill=255)
    out = im.convert("RGBA")
    out.putalpha(mask.resize((W, H), Image.LANCZOS))
    return out


def build(slug, text=True, tag="PLAYTECH"):
    src = Image.open(os.path.join(SRC_DIR, f"media.royalpanda.com__{slug}-portrait.jpg")).convert("RGB")
    cropped, t = crop_cover(src)
    im = cropped.resize((W, H), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1.0, percent=55, threshold=3))

    if text:
        d = ImageDraw.Draw(im)
        f = ImageFont.truetype(FONT, 10)
        tr = 2.6
        widths = [d.textlength(c, font=f) for c in tag]
        total = sum(widths) + tr * (len(tag) - 1)
        x = (W - total) / 2
        y = H - 15
        for c, ww in zip(tag, widths):
            d.text((x + 1, y + 1), c, font=f, fill=(0, 0, 0, 200), anchor="lm")
            d.text((x, y), c, font=f, fill=(255, 255, 255, 252), anchor="lm")
            x += ww + tr

    tile = rounded(im)
    name = f"{slug}{'' if text else '_notext'}"
    tile.save(os.path.join(OUT, name + ".webp"), format="WEBP", quality=90, method=6, exact=True)
    tile.save(os.path.join(OUT, name + ".png"))
    print(f"{name:38s} crop_top={t:4d}  {os.path.getsize(os.path.join(OUT, name + '.webp'))/1024:5.1f}KB")
    return tile


tiles = [build(*a) for a in [
    ("sakura-fortune", True),
    ("sakura-fortune", False),
    ("buffalo-blitz", True),
    ("piggies-and-diamonds", True),
    ("eastern-emeralds", True),
    ("azticons-chaos-clusters", True),
]]

pad = 12
sheet = Image.new("RGB", (len(tiles) * (W + pad) + pad, H + pad * 2), (248, 248, 250))
for i, im in enumerate(tiles):
    sheet.paste(im, (pad + i * (W + pad), pad), im)
sheet.save(os.path.join(OUT, "preview2.png"))
print("ok")
