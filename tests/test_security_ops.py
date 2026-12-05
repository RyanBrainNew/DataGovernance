from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import data_dir
from app.crypto import decrypt_secret
from test_delivery_api import _prepare_report


def test_credential_secret_is_encrypted_at_rest(
    client: TestClient, project_payload: dict
):
    project = client.post("/api/projects", json=project_payload).json()
    client.post(
        f"/api/projects/{project['id']}/activate",
        json={"acknowledge_warnings": False},
    )
    source = client.post(
        f"/api/projects/{project['id']}/sources",
        json={
            "name": "加密凭据数据源",
            "system": "HIS",
            "source_type": "database",
            "path": str(Path("sample-data/hospital_demo.db").resolve()),
            "db_type": "sqlite",
            "credential_secret": "top-secret-value",
            "owner": "王工",
        },
    )
    assert source.status_code == 201, source.text
    body = source.json()
    assert body["config"]["secret_configured"] is True
    assert "secret_enc" not in body["config"]
    assert "top-secret-value" not in json.dumps(body, ensure_ascii=False)

    conn = client.app.state.db.connect()
    try:
        row = conn.execute(
            "SELECT config_json FROM data_sources WHERE id = ?", (body["id"],)
        ).fetchone()
    finally:
        conn.close()
    config = json.loads(row["config_json"])
    assert "top-secret-value" not in row["config_json"]
    assert config["secret_enc"].startswith("gAAAA")
    assert decrypt_secret(config["secret_enc"]) == "top-secret-value"


def test_scan_cleanup_and_retry_are_audited(
    client: TestClient, project_payload: dict
):
    project, _ = _prepare_report(client, project_payload)
    temp_dir = data_dir() / "tmp" / project["id"]
    temp_dir.mkdir(parents=True, exist_ok=True)
    (temp_dir / "raw-export.csv").write_text("patient_id\nP1\n", encoding="utf-8")

    scan = client.post(f"/api/projects/{project['id']}/scans", json={}).json()
    assert not temp_dir.exists()
    audit = client.get(
        "/api/audit", params={"entity_type": "scan", "entity_id": scan["id"]}
    ).json()["items"]
    cleaned = next(item for item in audit if item["action"] == "scan.cleaned")
    assert cleaned["detail"]["removed_files"] == 1

    blocked = client.post(
        f"/api/projects/{project['id']}/scans/{scan['id']}/retry"
    )
    assert blocked.status_code == 409

    conn = client.app.state.db.connect()
    try:
        conn.execute(
            "UPDATE scans SET status = 'failed' WHERE id = ?", (scan["id"],)
        )
    finally:
        conn.close()
    retried = client.post(
        f"/api/projects/{project['id']}/scans/{scan['id']}/retry"
    )
    assert retried.status_code == 200, retried.text
    assert retried.json()["id"] != scan["id"]
    assert retried.json()["status"] in {"completed", "partial"}


def test_report_retry_only_for_failed(client: TestClient, project_payload: dict):
    project, report = _prepare_report(client, project_payload)
    blocked = client.post(
        f"/api/projects/{project['id']}/reports/{report['id']}/retry"
    )
    assert blocked.status_code == 409

    conn = client.app.state.db.connect()
    try:
        conn.execute(
            "UPDATE reports SET status = 'failed' WHERE id = ?", (report["id"],)
        )
    finally:
        conn.close()
    retried = client.post(
        f"/api/projects/{project['id']}/reports/{report['id']}/retry"
    )
    assert retried.status_code == 201, retried.text
    assert retried.json()["status"] == "completed"
    assert retried.json()["id"] != report["id"]
