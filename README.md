# tupianchuli · 游戏图块批处理

把游戏厂商的竖版主视觉（key art）批量处理成 **218×288 WebP** 图块，带圆角、半透明遮盖色带、排版标题和厂商名。

## 产出规格

| 项 | 值 |
|---|---|
| 尺寸 | 218 × 288 px |
| 格式 | WebP，质量 92，method 6 |
| 通道 | RGBA（四角真透明，圆角 16px）|
| 体积 | 单张约 12–26 KB |

## 快速开始

```bash
# 1. 安装依赖（Python 3.10+）
pip install -r requirements.txt

# 2. 把素材放进 input/，文件名与 config/jobs.json 的 file 字段一致
#    例如 input/15 Diamonds.jpg

# 3. 生成图块 -> output/
python tiles/compose.py

# 4. 汇总预览图 + 打包
python tiles/collect.py
```

只跑单个游戏：

```bash
python tiles/compose.py --only "Cougar Blitz"
```

自定义目录（CI 或别的机器上路径不同也能用）：

```bash
python tiles/compose.py --input /data/art --output /data/out
python tiles/collect.py --output /data/out --zip /data/out.zip
```

## 目录结构

```
config/
  jobs.json             每张图的全部参数（素材名、裁切、遮盖、颜色）
  games.json            114 个游戏清单（历史数据）
  manifest_111.csv      早期 111 张的产出清单
fonts/
  Poppins.ttf           标题字体（OFL-1.1，随仓库分发）
  LICENSE-Poppins.txt
tiles/
  compose.py            主流程：裁切 → 遮盖 → 排版 → 输出 WebP
  collect.py            预览图 + 压缩包
scripts/
  fetch_assets.mjs      从素材 CDN 下载竖版主视觉
  （其余为历史脚本，见文件内注释）
input/                  素材目录（不入库）
output/                 产物目录（不入库）
```

## config/jobs.json 说明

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
        "ramp": 0.22,                 // 渐变区间长度（0.22 = 22% 画面高）
        "alpha": 0.97,                // 遮盖最大不透明度
        "text_shift": 0.045,          // 文字整体下移
        "colour": [25, 110, 175],     // 指定遮盖色（不填则取画面主色）
        "soft_end": 0.575,            // 可选：先半透明到 soft_end 再变实
        "soft_alpha": 0.50,
        "crop_top": 0.0,              // 缩放后从上往下裁的偏移比例
        "vendor": 0.918,              // 厂商名纵向位置
        "bottom": 0.878               // 标题区下边界
      }
    }
  ]
}
```

`mode: "plain"` 表示不做遮盖、原图直接缩放（用于本来就有完整官方排版素材）。

## 排版规则

1. **裁切**：按 3:4 铺满画布。可用 `crop` 先横向切出角色所在的一段，用 `crop_top` 控制纵向取景位置（0 = 保留顶部装饰框）。
2. **遮盖**：默认从 `band` 位置开始，用 `ramp` 长度渐变到 `alpha` 不透明度；`soft_end` + `soft_alpha` 可做「上部半透明、文字区不透明」的两段式。
3. **颜色**：不指定 `colour` 时，取画面高饱和像素的中位色，并把亮度归一到约 118，保证白字对比度。
4. **标题**：Poppins Bold，在 `band + 2%` 到 `bottom` 之间自动选最大字号，按词动态规划分 2–3 行，最宽行不超过画面 86%。
5. **厂商名**：默认 `PLAYTECH`，3.4% 字高、1.2% 字距，位于 91.8% 高度。

## 素材要求

模板效果取决于素材本身，最理想的结构是：

- 竖版、比例 0.70–0.80
- 主体（角色/符号）位于画面上半部
- 官方 logo 在 55% 以下，或画面中有可单独切出的主体

横版素材通常可以切出角色所在的一列（见 `crop` 参数）；纯 logo 横幅、游戏截屏、带转轴 UI 的图不适合。

## 素材获取

`scripts/fetch_assets.mjs` 从 Royal Panda 的素材 CDN 按规则抓取竖版主视觉：

```bash
node scripts/fetch_assets.mjs --out input "15 Diamonds" "Cougar Blitz"
```

该 CDN 是第三方运营站的宣传物料，仅供排版测试；商用请使用官方 press kit 并确认授权。

## 许可

- 代码：仓库内自用，无对外授权声明。
- 字体：Poppins，SIL Open Font License 1.1，见 `fonts/LICENSE-Poppins.txt`。
- 游戏美术素材：版权归各厂商所有，**不在本仓库内**。
