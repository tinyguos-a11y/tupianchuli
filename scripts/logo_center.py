"""Find the horizontal centre of the game logo so the crop can be centred on it."""
import os
import numpy as np
from PIL import Image

SRC = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218\playtech"


def logo_center(im):
    w = 400
    h = max(1, round(im.height * w / im.width))
    a = np.asarray(im.convert("L").resize((w, h), Image.BILINEAR), dtype=np.float32)

    rows = np.abs(np.diff(a, axis=1)).mean(axis=1)      # horizontal edges -> text rows
    lo = int(h * 0.35)
    seg = rows[lo:]
    if seg.size < 10:
        return im.width / 2
    thr = seg.max() * 0.55
    hot = [i + lo for i, v in enumerate(seg) if v > thr]
    if not hot:
        return im.width / 2
    r0, r1 = min(hot), max(hot)

    band = a[max(0, r0 - 4):min(h, r1 + 5), :]
    cols = np.abs(np.diff(band, axis=0)).mean(axis=0)   # vertical edges -> letters
    cthr = cols.max() * 0.35
    idx = [i for i, v in enumerate(cols) if v > cthr]
    if not idx:
        return im.width / 2
    center = (min(idx) + max(idx)) / 2 / w * im.width
    return center, (min(idx) / w * im.width, max(idx) / w * im.width, r0 / h * im.height, r1 / h * im.height)


if __name__ == "__main__":
    for f in sorted(os.listdir(SRC)):
        if os.path.splitext(f)[1].lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
            continue
        im = Image.open(os.path.join(SRC, f)).convert("RGB")
        res = logo_center(im)
        if isinstance(res, tuple):
            c, ext = res
            print(f"{f[:44]:46s} {im.size} logo_center={c:6.1f}  img_center={im.width/2:6.1f}  shift={c-im.width/2:+6.1f}  band={tuple(round(v) for v in ext)}")
        else:
            print(f"{f[:44]:46s} {im.size} no logo detected")
