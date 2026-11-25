"""Detect the baked provider line at the bottom of each supplied asset and report
where to cut, so the artwork can be cropped above it."""
import json, os
import numpy as np
from PIL import Image

SRC = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218\playtech"


def detect(path):
    im = Image.open(path).convert("L")
    w = 218
    h = max(1, round(im.height * w / im.width))
    a = np.asarray(im.resize((w, h), Image.BILINEAR), dtype=np.float32)
    e = np.abs(np.diff(a, axis=1)).mean(axis=1)          # per-row edge energy
    lo = int(h * 0.72)
    seg = e[lo:]
    med = float(np.median(e)) + 1e-6
    hot = seg > med * 1.8
    runs, cur, last = [], None, None
    for i, v in enumerate(hot):
        if v:
            if cur is None:
                cur = i
            last = i
        elif cur is not None:
            runs.append((cur + lo, last + lo))
            cur = None
    if cur is not None:
        runs.append((cur + lo, last + lo))
    # the provider line: short band (<= 7 % of height) sitting in the bottom 16 %
    for s, t in reversed(runs):
        height_ratio = (t - s) / h
        if 0.012 <= height_ratio <= 0.075 and t > h * 0.85:
            return (s / h) - 0.012, (s, t, h)
    return None, None


for f in sorted(os.listdir(SRC)):
    if os.path.splitext(f)[1].lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
        continue
    cut, info = detect(os.path.join(SRC, f))
    print(f"{f[:48]:50s} keep={cut if cut is None else round(cut,3)}  {info}")
