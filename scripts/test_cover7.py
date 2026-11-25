"""Cover crop that keeps the busiest part of the artwork.

Per-row detail energy is computed, then the crop window is placed where the most
detail survives (a sliding-sum maximum). Logos are the densest element in these
posters, so this keeps them without hand-tuning every title.
"""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np

SRC_DIR = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218\raw\portrait"
OUT = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218\test7"
os.makedirs(OUT, exist_ok=True)
W, H = 218, 288
RATIO = W / H
FONT = r"C:\Windows\Fonts\arialbd.ttf"


def row_energy(im):
    g = im.convert("L").resize((240, max(1, round(240 * im.height / im.width))), Image.BILINEAR)
    a = np.asarray(g, dtype=np.float32)
    dx = np.abs(np.diff(a, axis=1)).mean(axis=1)
    # normalise to the source height
    return dx * (im.height / len(dx))


def crop_cover(im):
    crop_h = int(round(im.width / RATIO))
    if crop_h >= im.height:
        return im, 0
    e = row_energy(im)
    # sliding window sums (window length in downscaled rows)
    n = len(e)
    win = int(round(crop_h / im.height * n))
    csum = np.concatenate([[0], np.cumsum(e)])
    sums = csum[win:] - csum[:-win]          # sums[i] = energy of rows i..i+win
    # slight bias to keeping the lower part (logos live there)
    idx = np.arange(len(sums))
    bias = 1 + 0.12 * (idx / max(1, len(sums) - 1))
    best = int(np.argmax(sums * bias))
    t = int(round(best / n * im.height))
    t = max(0, min(im.height - crop_h, t))
    return im.crop((0, t, im.width, t + crop_h)), t


def rounded(im, radius=16):
    S = 4
    mask = Image.new("L", (W * S, H * S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, W * S - 1, H * S - 1), radius=radius * S, fill=255)
    out = im.convert("RGBA")
    out.putalpha(mask.resize((W, H), Image.LANCZOS))
    return out


def build(slug, tag="PLAYTECH"):
    src = Image.open(os.path.join(SRC_DIR, f"media.royalpanda.com__{slug}-portrait.jpg")).convert("RGB")
    cropped, t = crop_cover(src)
    im = cropped.resize((W, H), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1.0, percent=55, threshold=3))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FONT, 10)
    tr = 2.6
    widths = [d.textlength(c, font=f) for c in tag]
    x, y = 10, 12
    for c, ww in zip(tag, widths):
        d.text((x, y), c, font=f, fill=(255, 255, 255, 250), anchor="lm",
               stroke_width=2, stroke_fill=(0, 0, 0, 150))
        x += ww + tr
    tile = rounded(im)
    p = os.path.join(OUT, f"{slug}.webp")
    tile.save(p, format="WEBP", quality=90, method=6, exact=True)
    tile.save(p.replace(".webp", ".png"))
    print(f"{slug:26s} top_crop={t:4d} ({t/src.height*100:4.1f}%)  {os.path.getsize(p)/1024:5.1f}KB")
    return tile


slugs = ["sakura-fortune", "buffalo-blitz", "piggies-and-diamonds",
         "eastern-emeralds", "azticons-chaos-clusters", "book-of-duat"]
tiles = [build(s) for s in slugs]

pad = 12
sheet = Image.new("RGB", (3 * (W + pad) + pad, 2 * (H + pad + 16) + pad), (246, 246, 248))
d = ImageDraw.Draw(sheet)
f = ImageFont.truetype(FONT, 11)
for i, (s, im) in enumerate(zip(slugs, tiles)):
    r, c = divmod(i, 3)
    x, y = pad + c * (W + pad), pad + r * (H + pad + 20)
    sheet.paste(im, (x, y), im)
    d.text((x, y + H + 4), s, font=f, fill=(40, 40, 45))
sheet.save(os.path.join(OUT, "preview7.png"))
print("ok")
