# tupianchuli · 游戏图块批处理

把游戏厂商的竖版主视觉（key art）批量处理成 **218×288 WebP** 图块：圆角、半透明遮盖色带、排版标题、统一厂商名。

仓库里有两条流水线：

| 流水线 | 入口 | 适用 |
|---|---|---|
| **新版（推荐）** | `tiles/compose.py` + `config/jobs.json` | 逐图参数可控：裁切窗口、遮盖起点/透明度/渐变、遮盖色、字体缩放 |
| 旧版 | `scripts/batch_compose.py` + `config/games.json` | 早期 111 张的批量出图，按素材比例自动判定三种排版 |

## 产出规格

| 项 | 值 |
|---|---|
| 尺寸 | 218 × 288 px |
| 格式 | WebP，质量 92，method 6 |
| 通道 | RGBA（四角真透明，圆角 16px）|
| 体积 | 单张约 12–26 KB |

---

# 一、新版流水线

## 快速开始

```bash
# 1. 依赖（Python 3.10+）
pip install -r requirements.txt

# 2. 素材放进 input/，文件名与 config/jobs.json 的 file 字段一致
#    例如 input/15 Diamonds.jpg

# 3. 生成图块 -> output/
python tiles/compose.py

# 4. 汇总预览图 + 打包
python tiles/collect.py
```

只跑一款：

```bash
python tiles/compose.py --only "Cougar Blitz"
```

目录可自定义（换机器、CI 都适用）：

```bash
python tiles/compose.py --input /data/art --output /data/out
python tiles/collect.py --output /data/out --zip /data/out.zip
```

## config/jobs.json

```jsonc
{
  "tile":   { "width": 218, "height": 288, "radius": 16, "quality": 92 },
  "vendor": "PLAYTECH",
  "defaults": { "alpha": 0.96, "ramp": 0.20, "crop_top": 0.35 },
  "jobs": [
    {
      "game": "15 Diamonds",          // 图上显示的标题
      "file": "15 Diamonds.jpg",      // input/ 下的文件名
      "band": 0.52,                   // 遮盖起点（占画面高度）
      "crop": [0.5, 1.0],             // 可选：先横向裁出这一段再缩放
      "overrides": {
        "ramp": 0.22,                 // 渐变区间长度
        "alpha": 0.97,                // 遮盖最大不透明度
        "text_shift": 0.045,          // 文字整体下移
        "colour": [25, 110, 175],     // 指定遮盖色（不填则取画面主色）
        "soft_end": 0.575,            // 可选：先半透明到 soft_end 再变实
        "soft_alpha": 0.50,
        "crop_top": 0.0,              // 缩放后纵向取景偏移（0 = 保留顶部）
        "vendor": 0.918,              // 厂商名纵向位置
        "bottom": 0.878               // 标题区下边界
      }
    }
  ]
}
```

`"mode": "plain"` 表示不做遮盖、原图直接缩放（用于本身排版已完整的素材）。

## 排版规则

1. **裁切**：按 3:4 铺满。`crop` 先横向切出角色所在的一段，`crop_top` 控制纵向取景。
2. **遮盖**：从 `band` 起用 `ramp` 渐变到 `alpha`；`soft_end` + `soft_alpha` 可做「上部半透明、文字区不透明」两段式。
3. **颜色**：不指定 `colour` 时取画面高饱和像素的中位色，亮度归一到 ~118，保证白字对比度。
4. **标题**：Poppins Bold，在 `band + 2%` 到 `bottom` 之间选最大字号，按词动态规划分 2–3 行，最宽行 ≤ 画面 86%。
5. **厂商名**：默认 `PLAYTECH`，3.4% 字高、1.2% 字距，91.8% 高度。

## 素材要求

模板效果取决于素材本身，最理想的结构：

- 竖版、比例 0.70–0.80
- 主体（角色/符号）在画面上半部
- 官方 logo 在 55% 以下，或画面中有可单独切出的主体

横版素材一般能切出角色所在的一列（见 `crop`）；纯 logo 横幅、游戏截屏、带转轴 UI 的图不适合。

---

# 二、旧版流水线（111 张那一批）

## 三种排版规则（按素材比例自动判定）

1. **竖版 / 比例 ≥ 0.70** → 以游戏 logo 为水平中心，左右对称裁切
2. **偏窄（< 0.70）** → 保持完整高度，左右镜像边缘补齐
3. **正方形 / 横版，且 logo 宽度大于裁切宽度** → 保留完整 logo，用画面底色上下延展

特殊处理：

- 原图已带 PLAYTECH → 不再添加厂商名
- 原图带别家厂名（RUBY PLAY / QUICKSPIN 等）→ 逐行取背景色覆盖后加 PLAYTECH
- logo 贴底 → 画面缩 20px，补同色带放厂商名

## 用法

```bash
# 素材放进 $TUPIAN_ROOT/raw/portrait/ 与 $TUPIAN_ROOT/playtech/
python scripts/batch_compose.py                      # 全量
python scripts/fix_with_brand.py "游戏名"             # 单张：保留全图 + 厂商名
python scripts/fix_nobrand.py "游戏名"                # 单张：不加厂商名
python scripts/fix_cover_mark.py "游戏名"             # 单张：覆盖别家厂名
```

素材根目录由 `scripts/paths.py` 解析：优先环境变量 `TUPIAN_ROOT`，未设置时用仓库下 `batch_218/`。

```bash
# PowerShell
$env:TUPIAN_ROOT = "D:\素材\batch_218"
# bash
export TUPIAN_ROOT=/data/batch_218
```

---

## 目录结构

```
config/
  jobs.json             新版：每张图的全部参数
  games.json            旧版：114 个游戏清单
  manifest_111.csv      旧版：111 张的产出清单
fonts/
  Poppins.ttf           标题字体（OFL-1.1，随仓库分发）
  LICENSE-Poppins.txt
tiles/
  compose.py            新版主流程：裁切 → 遮盖 → 排版 → WebP
  collect.py            预览图 + 压缩包
scripts/
  batch_compose.py      旧版主批处理
  paths.py              素材根目录解析（TUPIAN_ROOT）
  fetch_assets.mjs      从素材 CDN 下载竖版主视觉
  resolve.mjs           CDN 路径解析
  fix_*.py              单张修复脚本
input/                  素材目录（不入库）
output/                 产物目录（不入库）
```

## 素材获取

```bash
node scripts/fetch_assets.mjs --out input "15 Diamonds" "Cougar Blitz"
```

该 CDN（Royal Panda）是第三方运营站的宣传物料，仅供排版测试；商用请走官方 press kit 并确认授权。

## 依赖

- Python 3.10+：Pillow、numpy
- Node.js 18+：仅素材抓取脚本需要

## 许可

- 字体：Poppins，SIL Open Font License 1.1（见 `fonts/LICENSE-Poppins.txt`）
- 游戏美术素材：版权归各厂商所有，**不在本仓库内**
