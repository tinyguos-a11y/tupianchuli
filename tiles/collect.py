#!/usr/bin/env python3
"""collect.py — 把 output/ 里的图块汇总成预览图和压缩包。

    python tiles/collect.py
    python tiles/collect.py --output ./output --zip ./playtech_tiles.zip
"""
from __future__ import annotations

import argparse
import json
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    ap = argparse.ArgumentParser(description="生成预览图并打包")
    ap.add_argument("--config", default=str(ROOT / "config" / "jobs.json"))
    ap.add_argument("--output", default=str(ROOT / "output"))
    ap.add_argument("--zip", default=str(ROOT / "playtech_tiles.zip"))
    ap.add_argument("--sheet", default=str(ROOT / "preview.png"))
    ap.add_argument("--cols", type=int, default=4)
    args = ap.parse_args()

    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    out_dir = Path(args.output)
    w, h = cfg["tile"]["width"], cfg["tile"]["height"]

    files = sorted(p for p in out_dir.glob("*.webp"))
    if not files:
        raise SystemExit(f"{out_dir} 里没有 webp 文件，先运行 tiles/compose.py")

    with zipfile.ZipFile(args.zip, "w", zipfile.ZIP_DEFLATED) as z:
        for p in files:
            z.write(p, p.name)
    print(f"打包 {len(files)} 张 -> {args.zip}")

    label_font = None
    for cand in (ROOT / "fonts" / "Poppins.ttf",
                 Path("C:/Windows/Fonts/arial.ttf"),
                 Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")):
        if cand.exists():
            label_font = ImageFont.truetype(str(cand), 11)
            break

    cols, pad, lab = args.cols, 10, 20
    rows = (len(files) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (w + pad) + pad, rows * (h + pad + lab) + pad), (247, 247, 250))
    d = ImageDraw.Draw(sheet)
    for i, p in enumerate(files):
        tile = Image.open(p).convert("RGBA")
        r, c = divmod(i, cols)
        x = pad + c * (w + pad)
        y = pad + r * (h + pad + lab)
        sheet.paste(tile, (x, y), tile)
        if label_font:
            d.text((x, y + h + 3), p.stem[:32], font=label_font, fill=(30, 30, 35))
    sheet.save(args.sheet)
    print(f"预览图 -> {args.sheet}  ({sheet.width}x{sheet.height})")


if __name__ == "__main__":
    main()
