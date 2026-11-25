"""素材根目录（原来的 batch_218）的统一解析。

优先级：
1. 环境变量 TUPIAN_ROOT
2. 仓库根目录下的 batch_218（即本文件上一级的 batch_218）

用法::

    from paths import ROOT
    SRC = os.path.join(ROOT, "raw", "portrait")
"""
import os
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
_DEFAULT = _REPO_ROOT / "batch_218"


def resolve_root() -> str:
    """返回素材根目录的绝对路径，字符串形式（便于 os.path.join 拼接）。"""
    raw = os.environ.get("TUPIAN_ROOT", "").strip().strip('"').strip("'")
    if not raw:
        return str(_DEFAULT)
    return str(Path(raw).expanduser().resolve())


ROOT = resolve_root()
