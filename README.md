# tupianchuli · Playtech 游戏图块批处理

把游戏厂商的竖版主视觉（key art）批量处理成 **218×288 WebP** 图块，带圆角、厂商名和统一的裁切规则。

## 产出规格

| 项 | 值 |
|---|---|
| 尺寸 | 218 × 288 px |
| 格式 | WebP，质量 92，method 6 |
| 通道 | RGBA（四角真透明，圆角 16px） |
| 体积 | 单张约 17–35 KB |

## 三种排版规则（按素材比例自动判定）

1. **竖版 / 比例 ≥ 0.70** → 以游戏 logo 为水平中心，左右对称裁切
2. **偏窄（< 0.70）** → 保持完整高度，左右用镜像边缘补齐
3. **正方形 / 横版，且 logo 宽度大于裁切宽度** → 保留完整 logo，用画面自身底色上下延展

特殊处理：

- 原图**已带 PLAYTECH** → 不再添加我们的厂商名
- 原图带**别家厂名**（RUBY PLAY / QUICKSPIN 等）→ 逐行取背景色覆盖后，再加 PLAYTECH
- logo 贴底 → 画面缩 20px，补一条同色带放厂商名

## 目录

```
config/
  games.json            游戏清单（顺序即输出编号）
  manifest_111.csv      产出清单：序号 / 游戏名 / 文件名 / 源文件 / 字节数
scripts/
  batch_compose.py      主批处理脚本（核心，读 games.json 全量出图）
  paths.py              统一解析素材根目录（TUPIAN_ROOT）
  fix_with_brand.py     单张修复：保留全图 + 加厂商名
  fix_nobrand.py        单张修复：保留全图 + 不加厂商名
  fix_cover_mark.py     单张修复：覆盖别家厂名 + 加我们的
  resolve.mjs           从素材 CDN 解析每个游戏的竖版图 URL
  fetch_portraits.mjs   批量下载竖版主视觉
  probe_cdn.mjs         素材源探测（CDN 路径规则验证）
  其它 *_test / fix_*   开发过程中的对比与单张修复脚本，保留作参考
```

## 用法

```bash
pip install -r requirements.txt

# 1. 把素材放进根目录的 raw/portrait/ 与 playtech/（文件名 = 游戏名）
# 2. 全量出图
python scripts/batch_compose.py

# 3. 单张修复
python scripts/fix_with_brand.py "游戏名"
python scripts/fix_nobrand.py "游戏名"
python scripts/fix_cover_mark.py "游戏名"
```

## 素材根目录

所有脚本共用一个根目录（原来的 `batch_218`），统一由 `scripts/paths.py` 解析：

1. 环境变量 `TUPIAN_ROOT`（优先）
2. 未设置时用仓库下的 `batch_218/`

```bash
# PowerShell
$env:TUPIAN_ROOT = "D:\素材\batch_218"
python scripts/batch_compose.py

# bash
export TUPIAN_ROOT=/data/batch_218
python scripts/batch_compose.py
```

## 依赖

- Python 3.11+，Pillow、numpy
- Node.js 18+（仅素材抓取脚本需要）

## 说明

素材版权归 Playtech 及各工作室所有，本仓库只包含处理脚本与配置，不含游戏美术素材与成品图。
