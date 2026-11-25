"""Mad Hit Savannah - cover the RUBY PLAY line and put our brand in its place."""
import json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

B = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218"
SRC = os.path.join(B, "playtech", "Mad Hit Savannah.png")
OUT = os.path.join(B, "output_final")
PREV = os.path.join(B, "preview_final")
W, H = 218, 288
BOLD = r"C:\Windows\Fonts\arialbd.ttf"

raw = Image.open(SRC).convert("RGBA")
bg = Image.new("RGB", raw.size, (12, 20, 10))
bg.paste(raw, (0, 0), raw.getchannel("A"))
im = bg

scale = H / im.height
art = im.resize((round(im.width * scale), H), Image.LANCZOS)
if art.width >= W:
    left = (art.width - W) // 2
    art = art.crop((left, 0, left + W, H))
else:
    canvas = Image.new("RGB", (W, H))
    canvas.paste(art, ((W - art.width) // 2, 0))
    art = canvas
art = art.filter(ImageFilter.UnsharpMask(radius=1.0, percent=55, threshold=3))

# find the light provider lettering rows near the bottom
g = np.asarray(art.convert("L"), dtype=np.float32)
white = (g > 190).sum(axis=1)
rows = [y for y in range(int(H * 0.85), H) if white[y] > W * 0.06]
top = min(rows) - 6 if rows else int(H * 0.9)
top = max(int(H * 0.84), top)
print("cover from", top)

patch = art.crop((0, top - 14, W, top - 4))
a = np.asarray(patch, dtype=np.float32).mean(axis=0)
h = H - top
rows_arr = np.repeat(a[None, :, :], h, axis=0)
fade = np.linspace(1.0, 0.92, h, dtype=np.float32)[:, None, None]
band = Image.fromarray(np.clip(rows_arr * fade, 0, 255).astype(np.uint8), "RGB").filter(ImageFilter.GaussianBlur(3))
art.paste(band, (0, top))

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
