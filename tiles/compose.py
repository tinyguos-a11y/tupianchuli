#!/usr/bin/env python3
"""compose.py — 把游戏主视觉做成 218x288 的 WebP 图块（带遮盖色带 + 排版字 + 厂商名）。

用法（在仓库根目录执行）:

    python tiles/compose.py                     # 处理 config/jobs.json 里的全部任务
    python tiles/compose.py --only "15 Diamonds"
    python tiles/compose.py --input ./input --output ./output

素材放在 input/ 目录，文件名必须和 config/jobs.json 里的 file 字段一致。
产物写到 output/ ，命名规则为 <序号>_<游戏名>_218x288.webp。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent

FONT_CANDIDATES = [
    ROOT / "fonts" / "Poppins.ttf",
    Path("C:/Windows/Fonts/arialbd.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
]
VENDOR_FONT_CANDIDATES = [
    ROOT / "fonts" / "Poppins.ttf",
    Path("C:/Windows/Fonts/arial.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
]


def pick_font(candidates) -> Path:
    for p in candidates:
        if p.exists():
            return p
    raise SystemExit("找不到可用字体，请把 Poppins.ttf 放到 fonts/ 目录下")


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", text.lower())[:36]


def key_colour(im: Image.Image) -> np.ndarray:
    """画面主色：取高饱和像素的中位色。"""
    small = im.resize((160, max(1, round(160 * im.height / im.width))), Image.LANCZOS)
    a = np.asarray(small, dtype=np.float32) / 255.0
    mx, mn = a.max(axis=2), a.min(axis=2)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    mask = (sat > 0.45) & (mx > 0.25)
    px = a[mask] if mask.sum() > 50 else a.reshape(-1, 3)
    return np.median(px, axis=0) * 255


def smoothstep(t: float) -> float:
    return t * t * (3 - 2 * t)


def build_band_mask(H: int, start: float, ramp: float, alpha: float,
                    soft_end: float | None, soft_alpha: float) -> Image.Image:
    """遮盖的不透明度曲线：0 → (可选半透明段) → alpha。"""
    grad = Image.new("L", (1, H), 0)
    gd = ImageDraw.Draw(grad)
    a0 = int(H * start)
    a1 = int(H * (start + ramp))
    s_end = int(H * soft_end) if soft_end else None
    for y in range(H):
        if y < a0:
            v = 0.0
        elif s_end and y < s_end:
            v = soft_alpha * smoothstep((y - a0) / max(1, s_end - a0))
        elif s_end and y < a1:
            v = soft_alpha + (alpha - soft_alpha) * smoothstep((y - s_end) / max(1, a1 - s_end))
        elif y < a1:
            v = alpha * smoothstep((y - a0) / max(1, a1 - a0))
        else:
            v = alpha
        gd.point((0, y), fill=int(255 * v))
    return grad


def split_lines(words: list[str], k: int, font, probe: ImageDraw.ImageDraw) -> list[str] | None:
    """把词分成 k 行，使最宽的一行尽量窄（动态规划）。"""
    n = len(words)
    k = min(k, n)
    wid = [[0.0] * (n + 1) for _ in range(n + 1)]
    for i in range(n):
        for j in range(i + 1, n + 1):
            wid[i][j] = probe.textlength(" ".join(words[i:j]), font=font)
    INF = float("inf")
    dp = [[INF] * (k + 1) for _ in range(n + 1)]
    cut = [[0] * (k + 1) for _ in range(n + 1)]
    dp[0][0] = 0
    for j in range(1, k + 1):
        for i in range(1, n + 1):
            for p in range(i):
                if dp[p][j - 1] == INF:
                    continue
                cost = max(dp[p][j - 1], wid[p][i])
                if cost < dp[i][j]:
                    dp[i][j] = cost
                    cut[i][j] = p
    if dp[n][k] == INF:
        return None
    lines, i, j = [], n, k
    while j > 0:
        p = cut[i][j]
        lines.append(" ".join(words[p:i]))
        i, j = p, j - 1
    return lines[::-1]


def layout_title(text: str, font_path: Path, W: int, H: int,
                 top_limit: int, bottom_limit: int, probe: ImageDraw.ImageDraw):
    """在给定纵向空间里挑最大字号，行数 2~3。"""
    words = text.upper().replace("\u2122", "").split()
    budget = bottom_limit - top_limit
    best = None
    for k in (2, 3):
        lo, hi = int(H * 0.040), int(H * 0.115)
        while lo < hi:
            mid = (lo + hi + 1) // 2
            f = ImageFont.truetype(str(font_path), mid)
            lines = split_lines(words, k, f, probe)
            if not lines:
                hi = mid - 1
                continue
            widest = max(probe.textlength(l, font=f) for l in lines)
            block_h = mid * 1.16 * (len(lines) - 1) + mid
            if widest <= W * 0.86 and block_h <= budget:
                lo = mid
            else:
                hi = mid - 1
        f = ImageFont.truetype(str(font_path), lo)
        lines = split_lines(words, k, f, probe)
        if not lines:
            continue
        widest = max(probe.textlength(l, font=f) for l in lines)
        block_h = lo * 1.16 * (len(lines) - 1) + lo
        if widest <= W * 0.86 and block_h <= budget:
            if best is None or lo > best[2]:
                best = (f, lines, lo)
    return best


def render(job: dict, cfg: dict, in_dir: Path, out_dir: Path, index: int) -> dict | None:
    tile_cfg = cfg["tile"]
    W0, H0 = tile_cfg["width"], tile_cfg["height"]
    S = tile_cfg.get("supersample", 3)
    W, H = W0 * S, H0 * S

    src = in_dir / job["file"]
    if not src.exists():
        print(f"  [skip] 缺少素材: {src}")
        return None

    im = Image.open(src).convert("RGB")

    # ---- plain 模式：原图直接缩放，不加遮盖 ----
    if job.get("mode") == "plain":
        sc = max(W / im.width, H / im.height)
        art = im.resize((round(im.width * sc), round(im.height * sc)), Image.LANCZOS)
        lx = (art.width - W) // 2
        ty = int((art.height - H) * job.get("crop_top", 0.5))
        canvas = art.crop((lx, ty, lx + W, ty + H))
    else:
        ov = {**cfg.get("defaults", {}), **job.get("overrides", {})}
        band_start = job.get("band", ov.get("band", 0.60))
        alpha = ov.get("alpha", 0.96)
        ramp = ov.get("ramp", 0.20)

        work = im
        crop = job.get("crop")
        if crop:
            work = im.crop((int(im.width * crop[0]), 0, int(im.width * crop[1]), im.height))

        sc = max(W / work.width, H / work.height)
        work = work.resize((round(work.width * sc), round(work.height * sc)), Image.LANCZOS)
        lx = (work.width - W) // 2
        ty = int((work.height - H) * ov.get("crop_top", 0.35))
        work = work.crop((lx, ty, lx + W, ty + H))
        work = work.filter(ImageFilter.UnsharpMask(radius=2.0, percent=50, threshold=2))

        col = key_colour(im)
        col = np.clip(col * float(np.clip(118.0 / max(float(col.mean()), 1.0), 0.5, 2.2)), 0, 255)
        m = float(col.mean())
        col = np.clip(m + (col - m) * 1.3, 0, 255)
        band_col = tuple(ov.get("colour") or (int(v) for v in col))

        grad = build_band_mask(H, band_start, ramp, alpha,
                               ov.get("soft_end"), ov.get("soft_alpha", 0.45))
        grad = grad.resize((W, H)).filter(ImageFilter.GaussianBlur(4 * S))
        frost = work.filter(ImageFilter.GaussianBlur(int(ov.get("frost", 6)) * S))
        base = Image.composite(frost, work, grad)
        canvas = Image.composite(Image.new("RGB", (W, H), band_col), base, grad)

        # ---- 文字 ----
        d = ImageDraw.Draw(canvas)
        probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        top_limit = int(H * band_start) + int(H * 0.02)
        bottom_limit = int(H * ov.get("bottom", 0.878))
        font_path = pick_font(FONT_CANDIDATES)
        best = layout_title(job.get("title", job["game"]), font_path, W, H,
                            top_limit, bottom_limit, probe)
        if best is None:
            f = ImageFont.truetype(str(font_path), int(H * 0.05))
            lines = [job.get("title", job["game"]).upper()]
        else:
            f, lines, _ = best

        size = f.size
        lead = size * 1.16
        block_h = lead * (len(lines) - 1) + size
        top = top_limit + max(0.0, (bottom_limit - top_limit - block_h) / 2)
        shift = ov.get("text_shift", 0.0) * H
        if shift:
            top = min(top + shift, bottom_limit - block_h)

        off = max(1, int(H * 0.004))
        for i, line in enumerate(lines):
            y = top + size / 2 + i * lead
            wid = d.textlength(line, font=f)
            x = (W - wid) / 2
            d.text((x + off, y + off), line, font=f, fill=(50, 30, 0, 90), anchor="lm")
            d.text((x, y), line, font=f, fill=(255, 255, 255, 255), anchor="lm")

        # ---- 厂商名 ----
        vendor = job.get("vendor", cfg.get("vendor", "PLAYTECH"))
        f_vend = ImageFont.truetype(str(pick_font(VENDOR_FONT_CANDIDATES)), int(H * 0.034))
        tr = int(W * 0.012)
        tw = sum(d.textlength(c, font=f_vend) for c in vendor) + tr * (len(vendor) - 1)
        x = (W - tw) / 2
        for ch in vendor:
            d.text((x, H * ov.get("vendor", 0.918)), ch, font=f_vend,
                   fill=(255, 255, 255, 235), anchor="lm")
            x += d.textlength(ch, font=f_vend) + tr

    # ---- 输出 ----
    final = canvas.resize((W0, H0), Image.LANCZOS)
    radius = tile_cfg.get("radius", 16)
    m = Image.new("L", (W0 * 4, H0 * 4), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, W0 * 4 - 1, H0 * 4 - 1), radius=radius * 4, fill=255)
    out = final.convert("RGBA")
    out.putalpha(m.resize((W0, H0), Image.LANCZOS))

    name = f"{index:02d}_{slug(job['game'])}_{W0}x{H0}.webp"
    out_dir.mkdir(parents=True, exist_ok=True)
    out.save(out_dir / name, format="WEBP", quality=tile_cfg.get("quality", 92),
             method=6, exact=True)
    out.save(out_dir / name.replace(".webp", ".png"))
    print(f"  {name}  {(out_dir / name).stat().st_size // 1024} KB")
    return {"index": index, "game": job["game"], "file": name}


def main() -> None:
    ap = argparse.ArgumentParser(description="生成 218x288 游戏图块")
    ap.add_argument("--config", default=str(ROOT / "config" / "jobs.json"))
    ap.add_argument("--input", default=str(ROOT / "input"))
    ap.add_argument("--output", default=str(ROOT / "output"))
    ap.add_argument("--only", default=None, help="只处理某一款游戏")
    args = ap.parse_args()

    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    in_dir, out_dir = Path(args.input), Path(args.output)

    done, skipped = [], []
    for i, job in enumerate(cfg["jobs"], start=1):
        if args.only and job["game"] != args.only:
            continue
        print(f"[{i:02d}] {job['game']}")
        rec = render(job, cfg, in_dir, out_dir, i)
        (done if rec else skipped).append(rec or job["game"])

    print(f"\n完成 {len(done)} 张，跳过 {len(skipped)} 张")
    if skipped:
        print("缺少素材：", "、".join(s if isinstance(s, str) else s["game"] for s in skipped))


if __name__ == "__main__":
    sys.exit(main())
