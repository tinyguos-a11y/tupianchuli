"""Mad Hit Savannah - rebuilt from the new clean artwork supplied by the user."""
import json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

B = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218"
SRC = r"C:\Users\neo\.dsh\attachments\v1\objects\04\04e510f9a4cc53dd03a945b8e94f2b7f29ab2fb881c0f3f314ed687db3e8452e"
OUT = os.path.join(B, "output_final")
PREV = os.path.join(B, "preview_final")
W, H = 218, 288
BOLD = r"C:\Windows\Fonts\arialbd.ttf"

im = Image.open(SRC).convert("RGB")
print("source", im.size)

scale = H / im.height
art = im.resize((round(im.width * scale), H), Image.LANCZOS)
if art.width > W:
    left = (art.width - W) // 2
    art = art.crop((left, 0, left + W, H))
elif art.width < W:
    canvas = Image.new("RGB", (W, H))
    canvas.paste(art, ((W - art.width) // 2, 0))
    art = canvas
art = art.filter(ImageFilter.UnsharpMask(radius=1.0, percent=55, threshold=3))

scrim = Image.new("L", (1, H), 0)
sd = ImageDraw.Draw(scrim)
y0 = H - 44
for y in range(H):
    t = 0.0 if y < y0 else min(1.0, (y - y0) / (H - y0))
    sd.point((0, y), fill=int(255 * (t ** 1.5) * 0.55))
scrim = scrim.resize((W, H)).filter(ImageFilter.GaussianBlur(6))
art = Image.composite(Image.new("RGB", (W, H), (14, 12, 8)), art, scrim)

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
idx = games.index("Mad Hit Savannah") + 1
name = f"{idx:03d}_madhitsavannah_218x288.webp"
tile.save(os.path.join(OUT, name), format="WEBP", quality=92, method=6, exact=True)
tile.save(os.path.join(PREV, "fixed_" + name.replace(".webp", ".png")))
print("saved", name, round(os.path.getsize(os.path.join(OUT, name)) / 1024, 1), "KB")
