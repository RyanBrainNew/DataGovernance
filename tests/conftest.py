from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.factory import create_app  # noqa: E402


@pytest.fixture
def db_file(tmp_path: Path) -> Path:
    return tmp_path / "checkup-test.db"


@pytest.fixture
def client(db_file: Path):
    with TestClient(create_app(db_file)) as test_client:
        yield test_client


@pytest.fixture
def project_payload() -> dict:
    return {
        "hospital_name": "鲁中医科大学附属医院",
        "hospital_level": "三级甲等",
        "owner": "王工",
        "start_date": "2026-12-08",
        "end_date": "2026-12-19",
        "data_mode": "mixed",
        "systems": ["HIS", "EMR", "LIS", "HDR", "PACS"],
        "table_budget": 80,
        "notes": "",
    }

