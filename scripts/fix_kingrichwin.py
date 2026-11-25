"""King Richwin - the artwork already carries the PLAYTECH mark, so no brand line is
added and nothing is trimmed off the bottom."""
import json, os
from PIL import Image, ImageDraw, ImageFilter

B = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218"
SRC = os.path.join(B, "playtech", "King Richwin.jpg")
OUT = os.path.join(B, "output_final")
PREV = os.path.join(B, "preview_final")
W, H = 218, 288

im = Image.open(SRC).convert("RGB")
print("source", im.size)

scale = max(W / im.width, H / im.height)
art = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
left = (art.width - W) // 2
top = (art.height - H) // 2
art = art.crop((left, top, left + W, top + H))
art = art.filter(ImageFilter.UnsharpMask(radius=1.0, percent=55, threshold=3))

S = 4
m = Image.new("L", (W * S, H * S), 0)
ImageDraw.Draw(m).rounded_rectangle((0, 0, W * S - 1, H * S - 1), radius=16 * S, fill=255)
tile = art.convert("RGBA")
tile.putalpha(m.resize((W, H), Image.LANCZOS))

games = json.load(open(os.path.join(B, "games.json"), encoding="utf-8"))
idx = games.index("King Richwin") + 1
name = f"{idx:03d}_kingrichwin_218x288.webp"
tile.save(os.path.join(OUT, name), format="WEBP", quality=92, method=6, exact=True)
tile.save(os.path.join(PREV, "kingrichwin_fix.png"))
print("saved", name, round(os.path.getsize(os.path.join(OUT, name)) / 1024, 1), "KB")
