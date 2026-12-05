from __future__ import annotations

import os
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT / "web"
PROTOTYPE_DIR = ROOT / "prototype"
DEFAULT_DB_PATH = ROOT / "data" / "checkup.db"
DEFAULT_DATA_DIR = ROOT / "data"

APP_NAME = "澄源 · 医院数据治理体检"
APP_VERSION = "0.1.0"


def db_path() -> Path:
    configured = os.environ.get("CHECKUP_DB_PATH")
    return Path(configured).expanduser() if configured else DEFAULT_DB_PATH


def data_dir() -> Path:
    configured = os.environ.get("CHECKUP_DATA_DIR")
    return Path(configured).expanduser() if configured else DEFAULT_DATA_DIR


def public_base_url() -> str:
    return os.environ.get("CHECKUP_PUBLIC_BASE_URL", "http://127.0.0.1:8000").rstrip("/")


def internal_token() -> str:
    """芋道 BFF 调用本服务时使用的共享令牌；为空时不做校验（仅本地开发）。"""
    return os.environ.get("CHECKUP_INTERNAL_TOKEN", "")

