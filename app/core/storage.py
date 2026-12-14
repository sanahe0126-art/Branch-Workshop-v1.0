"""工程存放位置相关：占用大小统计、搬家。"""
from __future__ import annotations

import os
import shutil
from pathlib import Path


def folder_size(path: str | Path) -> int:
    total = 0
    for root, _dirs, files in os.walk(str(path)):
        for name in files:
            try:
                total += os.path.getsize(os.path.join(root, name))
            except OSError:
                continue
    return total


def human_size(num: int) -> str:
    value = float(num)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.0f} {unit}" if unit in ("B", "KB") else f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} GB"


def move_project(root: str | Path, dest_parent: str | Path) -> Path:
    """把整个工程目录搬到另一个位置（可以跨盘）。

    返回新路径。只做文件移动，不动 Git 历史——.git 里没有绝对路径。
    """
    root = Path(root).resolve()
    dest_parent = Path(dest_parent).resolve()
    if not root.exists():
        raise FileNotFoundError(f"工程目录不存在：{root}")
    if not (root / ".git").exists():
        raise ValueError("这个目录不是 Git 仓库，不能移动")

    target = dest_parent / root.name
    if target == root:
        raise ValueError("新位置和当前位置一样，不用移动")
    if str(target).lower().startswith(str(root).lower() + os.sep):
        raise ValueError("不能把工程移动到它自己的子目录里")
    if str(root).lower().startswith(str(target).lower() + os.sep):
        raise ValueError("不能把工程移动到它自己的上级目录")
    if target.exists():
        if any(target.iterdir()):
            raise ValueError(f"目标位置已经有东西了：{target}")
        target.rmdir()

    dest_parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(root), str(target))
    return target
