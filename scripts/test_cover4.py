"""Final test: cover crop (no squeeze), no bottom bar, 16px rounded corners.

Three tag placements for Sakura Fortune + a validation row of other titles.
"""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np

SRC_DIR = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218\raw\portrait"
OUT = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218\test4"
os.makedirs(OUT, exist_ok=True)
W, H = 218, 288
RATIO = W / H
FONT = r"C:\Windows\Fonts\arialbd.ttf"
ANCHOR = 0.90          # logo bottom position in the frame
MAX_TOP = 0.12         # never crop more than 12 % off the top


def logo_bottom(im):
    g = im.convert("L").resize((240, max(1, round(240 * im.height / im.width))), Image.BILINEAR)
    a = np.asarray(g, dtype=np.float32)
    dx = np.abs(np.diff(a, axis=1)).mean(axis=1)
    h = len(dx)
    lo = int(h * 0.50)
    seg = dx[lo:]
    if seg.size < 20:
        return None
    thr = np.median(dx) * 1.45
    runs, cur, last = [], None, None
    for i, v in enumerate(seg):
        if v > thr:
            if cur is None:
                cur = i
            last = i
        elif cur is not None:
            if last - cur >= h * 0.035:
                runs.append((cur + lo, last + lo))
            cur = None
    if cur is not None and last - cur >= h * 0.035:
        runs.append((cur + lo, last + lo))
    if not runs:
        return None
    return runs[-1][1] / h * im.height


def crop_cover(im):
    crop_h = int(round(im.width / RATIO))
    if crop_h >= im.height:
        return im, 0
    slack = im.height - crop_h
    lb = logo_bottom(im)
    if lb is None:
        t = 0
    else:
        t = int(round(lb - ANCHOR * crop_h))
    t = max(0, min(slack, t, int(MAX_TOP * im.height)))
    return im.crop((0, t, im.width, t + crop_h)), t


def rounded(im, radius=16):
    S = 4
    mask = Image.new("L", (W * S, H * S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, W * S - 1, H * S - 1), radius=radius * S, fill=255)
    out = im.convert("RGBA")
    out.putalpha(mask.resize((W, H), Image.LANCZOS))
    return out


def draw_tag(im, place="bottom", tag="PLAYTECH"):
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FONT, 10)
    tr = 2.6
    widths = [d.textlength(c, font=f) for c in tag]
    total = sum(widths) + tr * (len(tag) - 1)
    if place == "bottom":
        x, y = (W - total) / 2, H - 12
    elif place == "top":
        x, y = 10, 10
    else:
        return im
    for c, ww in zip(tag, widths):
        d.text((x, y), c, font=f, fill=(255, 255, 255, 252), anchor="lm",
               stroke_width=2, stroke_fill=(0, 0, 0, 140))
        x += ww + tr
    return im


def build(slug, place, suffix):
    src = Image.open(os.path.join(SRC_DIR, f"media.royalpanda.com__{slug}-portrait.jpg")).convert("RGB")
    cropped, t = crop_cover(src)
    im = cropped.resize((W, H), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1.0, percent=55, threshold=3))
    im = draw_tag(im, place)
    tile = rounded(im)
    p = os.path.join(OUT, f"{slug}_{suffix}.webp")
    tile.save(p, format="WEBP", quality=90, method=6, exact=True)
    tile.save(p.replace(".webp", ".png"))
    print(f"{slug:24s} {suffix:12s} top_crop={t:4d} {os.path.getsize(p)/1024:5.1f}KB")
    return tile


row1 = [
    build("sakura-fortune", "bottom", "tag-bottom"),
    build("sakura-fortune", "top", "tag-top"),
    build("sakura-fortune", None, "no-tag"),
]
row2 = [
    build("buffalo-blitz", "bottom", "tag-bottom"),
    build("piggies-and-diamonds", "bottom", "tag-bottom"),
    build("eastern-emeralds", "bottom", "tag-bottom"),
    build("azticons-chaos-clusters", "top", "tag-top"),
]

pad = 12
sheet = Image.new("RGB", (4 * (W + pad) + pad, 2 * (H + pad + 16) + pad), (246, 246, 248))
d = ImageDraw.Draw(sheet)
f = ImageFont.truetype(FONT, 11)
labels = [("Sakura · tag bottom", 0, 0), ("Sakura · tag top", 1, 0), ("Sakura · no tag", 2, 0)]
for i, (name, im) in enumerate(zip(["Sakura · tag bottom", "Sakura · tag top", "Sakura · no tag"], row1)):
    x, y = pad + i * (W + pad), pad
    sheet.paste(im, (x, y), im)
    d.text((x, y + H + 4), name, font=f, fill=(40, 40, 45))
for i, (name, im) in enumerate(zip(["Buffalo Blitz", "Piggies and Diamonds", "Eastern Emeralds", "Azticons (tag top)"], row2)):
    x, y = pad + i * (W + pad), pad + H + pad + 20
    sheet.paste(im, (x, y), im)
    d.text((x, y + H + 4), name, font=f, fill=(40, 40, 45))
sheet.save(os.path.join(OUT, "preview4.png"))
print("ok")
