"""FashionTV: keep the face block and the logo block, stitch them after dropping the
middle band (the gown). The logo block position is detected so it is never cut."""
import json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218"
SRC = r"C:\Users\neo\.dsh\attachments\v1\objects\6e\6ecd96dd71457bee609d813d0f9109664eee70395f9761e545745f1037d697e4"
PREV = os.path.join(ROOT, "preview_final")
W, H = 218, 288
BOLD = r"C:\Windows\Fonts\arialbd.ttf"

im = Image.open(SRC).convert("RGB")
a = np.asarray(im, dtype=np.float32).mean(axis=2)
rows = [y for y in range(im.height) if a[y].std() > 12]
cols = [x for x in range(im.width) if a[:, x].std() > 12]
inner = im.crop((min(cols) + 8, min(rows) + 10, max(cols) - 8, max(rows) - 10))
iw, ih = inner.size
print("inner", inner.size)

need = int(round(iw / (W / H)))
drop = ih - need

# logo block: the bright, high-contrast plaque in the lower part of the art
grey = np.asarray(inner.convert("L"), dtype=np.float32)
row_std = grey.std(axis=1)
row_mean = grey.mean(axis=1)
logo_rows = [y for y in range(int(ih * 0.68), ih) if row_mean[y] > 70 and row_std[y] > 42]
logo_top = min(logo_rows) if logo_rows else int(ih * 0.78)
logo_top = max(int(ih * 0.68), logo_top - 6)
print("logo top", logo_top, "of", ih)

bottom_h = ih - logo_top
top_trim = 0
cut_top = max(int(ih * 0.25), need - bottom_h + top_trim)
cut_bot = logo_top
print("keep 0..%d + %d..%d  (drop %d)" % (cut_top, cut_bot, ih, cut_bot - cut_top))

top = inner.crop((0, top_trim, iw, cut_top))
bot = inner.crop((0, cut_bot, iw, ih))
seam = Image.new("RGB", (iw, cut_top + bot.height))
seam.paste(top, (0, 0))
mask = Image.new("L", (iw, bot.height), 255)
md = ImageDraw.Draw(mask)
feather = 12
for y in range(feather):
    md.line([(0, y), (iw, y)], fill=int(255 * (y + 1) / feather))
seam.paste(bot, (0, cut_top), mask.filter(ImageFilter.GaussianBlur(3)))

seam = seam.resize((W, H), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1.2, percent=65, threshold=3))

d = ImageDraw.Draw(seam)
f = ImageFont.truetype(BOLD, 12)
text, tr = "PLAYTECH", 2.6
widths = [d.textlength(c, font=f) for c in text]
x = (W - (sum(widths) + tr * (len(text) - 1))) / 2
for c, ww in zip(text, widths):
    d.text((x + 1, H - 9), c, font=f, fill=(0, 0, 0, 190), anchor="lm")
    d.text((x, H - 10), c, font=f, fill=(255, 255, 255, 250), anchor="lm")
    x += ww + tr

S = 4
m2 = Image.new("L", (W * S, H * S), 0)
ImageDraw.Draw(m2).rounded_rectangle((0, 0, W * S - 1, H * S - 1), radius=16 * S, fill=255)
tile = seam.convert("RGBA")
tile.putalpha(m2.resize((W, H), Image.LANCZOS))
tile.save(os.path.join(PREV, "fashiontv_seam2.png"))
print("preview written")



