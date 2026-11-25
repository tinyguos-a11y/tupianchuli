"""Gold Trio: Race Bonanza - plain centre crop of the original, bold brand line,
no bands / no blur / no fade."""
import json, os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218"
SRC = os.path.join(ROOT, "playtech", "Gold Trio Leprechaun's Luck Race Bonanzas.jpg")
OUT = os.path.join(ROOT, "output_final")
PREV = os.path.join(ROOT, "preview_final")
W, H = 218, 288
BOLD = r"C:\Windows\Fonts\arialbd.ttf"

im = Image.open(SRC).convert("RGB")
print("source", im.size)

scale = max(W / im.width, H / im.height)
art = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
left = (art.width - W) // 2
top = (art.height - H) // 2
art = art.crop((left, top, left + W, top + H))
art = art.filter(ImageFilter.UnsharpMask(radius=1.2, percent=70, threshold=3))

d = ImageDraw.Draw(art)
f = ImageFont.truetype(BOLD, 12)
text, tr = "PLAYTECH", 2.6
widths = [d.textlength(c, font=f) for c in text]
x = (W - (sum(widths) + tr * (len(text) - 1))) / 2
y = H - 13
for c, ww in zip(text, widths):
    d.text((x + 1, y + 1), c, font=f, fill=(0, 0, 0, 170), anchor="lm")
    d.text((x, y), c, font=f, fill=(255, 255, 255, 250), anchor="lm")
    x += ww + tr

S = 4
mask = Image.new("L", (W * S, H * S), 0)
ImageDraw.Draw(mask).rounded_rectangle((0, 0, W * S - 1, H * S - 1), radius=16 * S, fill=255)
tile = art.convert("RGBA")
tile.putalpha(mask.resize((W, H), Image.LANCZOS))

games = json.load(open(os.path.join(ROOT, "games.json"), encoding="utf-8"))
idx = games.index("Gold Trio: Leprechaun's Luck Race Bonanza") + 1
name = f"{idx:03d}_goldtrioleprechaunsluckracebonanza_218x288.webp"
tile.save(os.path.join(OUT, name), format="WEBP", quality=90, method=6, exact=True)
tile.save(os.path.join(PREV, "goldtrio_race_v2.png"))
print("saved", name, round(os.path.getsize(os.path.join(OUT, name)) / 1024, 1), "KB")
