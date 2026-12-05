from __future__ import annotations

import shutil
from pathlib import Path

from app.config import data_dir


def cleanup_project_temp(project_id: str) -> dict:
    """清理项目临时工作区，返回删除数量与字节数。"""
    base = (data_dir() / "tmp").resolve()
    target = (base / project_id).resolve()
    if base != target and base not in target.parents:
        raise RuntimeError("临时目录越界，已拒绝清理")
    if not target.exists():
        return {"removed_files": 0, "removed_bytes": 0, "path": str(target)}
    files = [item for item in target.rglob("*") if item.is_file()]
    removed_bytes = sum(item.stat().st_size for item in files)
    shutil.rmtree(target)
    return {
        "removed_files": len(files),
        "removed_bytes": removed_bytes,
        "path": str(target),
    }
