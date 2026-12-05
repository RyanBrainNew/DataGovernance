from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient


ROOT = Path(__file__).resolve().parents[1]
CSV_DIR = ROOT / "sample-data" / "csv"
SQLITE_DB = ROOT / "sample-data" / "hospital_demo.db"


def active_project(client: TestClient, payload: dict) -> dict:
    response = client.post("/api/projects", json=payload)
    assert response.status_code == 201, response.text
    project = response.json()
    activated = client.post(
        f"/api/projects/{project['id']}/activate",
        json={"acknowledge_warnings": False},
    )
    assert activated.status_code == 200, activated.text
    return activated.json()


def confirm_file_assets(client: TestClient, project_id: str, path: Path, source_type: str = "directory") -> dict:
    source = client.post(
        f"/api/projects/{project_id}/sources",
        json={
            "name": "验收数据源",
            "system": "HIS",
            "source_type": source_type,
            "path": str(path),
            "owner": "王工",
        },
    )
    assert source.status_code == 201, source.text
    source_id = source.json()["id"]
    preview = client.post(
        f"/api/projects/{project_id}/sources/{source_id}/preview",
        json={"limit": 20},
    )
    assert preview.status_code == 200, preview.text
    data = preview.json()
    assets = []
    for item in data["items"]:
        assets.append(
            {
                "relative_path": item["relative_path"],
                "sheet_name": item["sheet_name"],
                "technical_name": item["asset_suggestion"]["technical_name"],
                "business_name": item["asset_suggestion"]["business_name"],
                "domain": item["asset_suggestion"]["domain"],
                "row_count": item["row_count"],
                "fields": [
                    {
                        "name": field["name"],
                        "business_name": field["name"],
                        "data_type": field["data_type"],
                        "nullable": field["nullable"],
                        "position": index,
                        "sensitivity_level": field["sensitivity_level"],
                        "null_rate": field["null_rate"],
                        "sample_masked": field["sample_masked"],
                    }
                    for index, field in enumerate(item["fields"])
                ],
            }
        )
    confirmed = client.post(
        f"/api/projects/{project_id}/sources/{source_id}/confirm",
        json={"preview_token": data["preview_token"], "assets": assets},
    )
    assert confirmed.status_code == 200, confirmed.text
    return {"source_id": source_id, "count": len(assets)}


def test_scan_runs_32_rules_and_hits_synthetic_issues(
    client: TestClient, project_payload: dict
):
    project = active_project(client, project_payload)
    confirm_file_assets(client, project["id"], CSV_DIR)

    response = client.post(f"/api/projects/{project['id']}/scans", json={})
    assert response.status_code == 200, response.text
    scan = response.json()
    assert scan["status"] == "completed"
    assert scan["stats"]["rules"] == 32
    assert scan["stats"]["rule_results"] >= 32
    assert scan["stats"]["findings"] >= 8
    assert scan["stats"]["errors"] == 0
    assert scan["stats"]["status_counts"]["pass"] > 0
    assert scan["stats"]["status_counts"]["fail"] >= 8

    findings = client.get(f"/api/projects/{project['id']}/findings").json()
    rule_ids = {item["rule_id"] for item in findings["items"]}
    assert {"GEN-002", "GEN-004", "GEN-005", "GEN-007", "GEN-009", "GEN-011", "GEN-014", "GEN-016", "GEN-017"} <= rule_ids
    assert {f"HDR-{index:03d}" for index in range(1, 13)} <= rule_ids
    assert findings["stats"]["high"] > 0
    for item in findings["items"]:
        assert item["recommendation"]
        assert item["owner"]
        assert item["evidence"]
        assert "110105198101010001X" not in str(item["evidence"])
        assert "13800016621" not in str(item["evidence"])

    runs = client.get(
        f"/api/projects/{project['id']}/scans/{scan['id']}/runs"
    ).json()["items"]
    assert {run["status"] for run in runs} >= {"pass", "fail"}
    assert len(runs) == scan["stats"]["rule_results"]


def test_repeat_scan_updates_without_duplicate_findings(
    client: TestClient, project_payload: dict
):
    project = active_project(client, project_payload)
    confirm_file_assets(client, project["id"], CSV_DIR)
    first_scan = client.post(f"/api/projects/{project['id']}/scans", json={}).json()
    first = client.get(f"/api/projects/{project['id']}/findings").json()
    first_ids = {item["id"] for item in first["items"]}

    second_scan = client.post(f"/api/projects/{project['id']}/scans", json={}).json()
    second = client.get(f"/api/projects/{project['id']}/findings").json()
    second_ids = {item["id"] for item in second["items"]}

    assert first_scan["stats"]["rules"] == 32
    assert second_scan["stats"]["rules"] == 32
    assert first_ids <= second_ids
    assert second["total"] >= first["total"]
    assert len(second_ids) == second["total"]
    updated = next(item for item in second["items"] if item["id"] in first_ids)
    assert updated["scan_id"] == second_scan["id"]


def test_minimal_asset_yields_not_applicable_rules(
    client: TestClient, project_payload: dict
):
    project = active_project(client, project_payload)
    confirm_file_assets(client, project["id"], CSV_DIR / "patient_master.csv", "file")
    scan = client.post(f"/api/projects/{project['id']}/scans", json={}).json()
    assert scan["stats"]["status_counts"]["not_applicable"] > 0


def test_sqlite_database_connector_preview_and_scan(
    client: TestClient, project_payload: dict
):
    project = active_project(client, project_payload)
    source = client.post(
        f"/api/projects/{project['id']}/sources",
        json={
            "name": "合成 SQLite",
            "system": "HIS",
            "source_type": "database",
            "path": str(SQLITE_DB),
            "db_type": "sqlite",
            "owner": "王工",
        },
    )
    assert source.status_code == 201, source.text
    source_id = source.json()["id"]

    tested = client.post(
        f"/api/projects/{project['id']}/sources/{source_id}/test"
    )
    assert tested.status_code == 200, tested.text
    assert tested.json()["ok"] is True
    assert tested.json()["table_count"] == 12
    assert tested.json()["read_only"] is True

    preview = client.post(
        f"/api/projects/{project['id']}/sources/{source_id}/preview",
        json={"limit": 20},
    )
    assert preview.status_code == 200, preview.text
    data = preview.json()
    assert len(data["items"]) == 12
    assert {item["encoding"] for item in data["items"]} == {"database"}

    assets = []
    for item in data["items"]:
        assets.append(
            {
                "relative_path": item["relative_path"],
                "sheet_name": "",
                "technical_name": item["technical_name"],
                "business_name": item["asset_suggestion"]["business_name"],
                "domain": item["asset_suggestion"]["domain"],
                "row_count": item["row_count"],
                "fields": [
                    {
                        "name": field["name"],
                        "business_name": field["name"],
                        "data_type": field["data_type"],
                        "nullable": field["nullable"],
                        "position": index,
                        "sensitivity_level": field["sensitivity_level"],
                        "null_rate": field["null_rate"],
                        "sample_masked": field["sample_masked"],
                    }
                    for index, field in enumerate(item["fields"])
                ],
            }
        )
    confirmed = client.post(
        f"/api/projects/{project['id']}/sources/{source_id}/confirm",
        json={"preview_token": data["preview_token"], "assets": assets},
    )
    assert confirmed.status_code == 200, confirmed.text
    scan = client.post(f"/api/projects/{project['id']}/scans", json={}).json()
    assert scan["status"] == "completed"
    assert scan["stats"]["assets"] == 12
    assert scan["stats"]["findings"] >= 8


def test_database_connection_failure_is_readable(
    client: TestClient, project_payload: dict
):
    project = active_project(client, project_payload)
    source = client.post(
        f"/api/projects/{project['id']}/sources",
        json={
            "name": "缺失 SQLite",
            "source_type": "database",
            "path": str(ROOT / "sample-data" / "missing.db"),
            "db_type": "sqlite",
        },
    )
    assert source.status_code == 201, source.text
    response = client.post(
        f"/api/projects/{project['id']}/sources/{source.json()['id']}/test"
    )
    assert response.status_code == 422
    assert "SQLite 文件不存在" in response.json()["error"]["message"]


def test_database_scan_uses_full_source_config(
    client: TestClient, project_payload: dict, monkeypatch
):
    monkeypatch.setenv("DEMO_DB_PASSWORD", "not-used-by-sqlite")
    project = active_project(client, project_payload)
    source = client.post(
        f"/api/projects/{project['id']}/sources",
        json={
            "name": "带凭据配置的库",
            "system": "HIS",
            "source_type": "database",
            "path": str(SQLITE_DB),
            "db_type": "sqlite",
            "credential_env": "DEMO_DB_PASSWORD",
            "owner": "王工",
        },
    ).json()
    preview = client.post(
        f"/api/projects/{project['id']}/sources/{source['id']}/preview",
        json={"limit": 20},
    ).json()
    assets = []
    for item in preview["items"]:
        assets.append(
            {
                "relative_path": item["relative_path"],
                "sheet_name": "",
                "technical_name": item["technical_name"],
                "business_name": item["asset_suggestion"]["business_name"],
                "domain": item["asset_suggestion"]["domain"],
                "row_count": item["row_count"],
                "fields": [
                    {
                        "name": field["name"],
                        "business_name": field["name"],
                        "data_type": field["data_type"],
                        "nullable": field["nullable"],
                        "position": index,
                        "sensitivity_level": field["sensitivity_level"],
                        "null_rate": field["null_rate"],
                        "sample_masked": field["sample_masked"],
                    }
                    for index, field in enumerate(item["fields"])
                ],
            }
        )
    confirmed = client.post(
        f"/api/projects/{project['id']}/sources/{source['id']}/confirm",
        json={"preview_token": preview["preview_token"], "assets": assets},
    )
    assert confirmed.status_code == 200, confirmed.text

    seen: list[dict] = []
    from app import database_reader

    def fake_read(source_row: dict, table: str) -> dict:
        seen.append(source_row)
        return {"fields": [], "rows": []}

    monkeypatch.setattr(database_reader, "read_database_table", fake_read)
    scan = client.post(f"/api/projects/{project['id']}/scans", json={})
    assert scan.status_code == 200, scan.text
    assert scan.json()["stats"]["errors"] == 0
    assert seen
    assert seen[0]["config"]["credential_env"] == "DEMO_DB_PASSWORD"


def test_finding_workflow_requires_reason_and_keeps_history(
    client: TestClient, project_payload: dict
):
    project = active_project(client, project_payload)
    confirm_file_assets(client, project["id"], CSV_DIR)
    client.post(f"/api/projects/{project['id']}/scans", json={})
    items = client.get(f"/api/projects/{project['id']}/findings").json()["items"]
    finding = next(item for item in items if item["severity"] == "high")
    url = f"/api/projects/{project['id']}/findings/{finding['id']}"

    updated = client.patch(
        url,
        json={
            "status": "confirmed",
            "owner": "李主任",
            "due_date": "2026-12-20",
            "note": "已与病案室确认",
        },
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["status"] == "confirmed"
    assert updated.json()["owner"] == "李主任"
    assert updated.json()["due_date"] == "2026-12-20"

    events = client.get(f"{url}/events").json()["items"]
    assert len(events) >= 2
    assert events[0]["to_status"] == "pending"
    assert events[-1]["to_status"] == "confirmed"
    assert events[-1]["actor"] == "交付负责人"

    invalid = client.patch(url, json={"status": "verified"})
    assert invalid.status_code == 409

    missing_reason = client.patch(url, json={"status": "false_positive"})
    assert missing_reason.status_code == 422
    assert "误报" in missing_reason.json()["error"]["message"]

    dismissed = client.patch(
        url,
        json={"status": "false_positive", "false_positive_reason": "源数据口径差异，已确认非质量问题"},
    )
    assert dismissed.status_code == 200, dismissed.text
    assert dismissed.json()["dismissed_reason"]

    history = client.get(f"{url}/events").json()["items"]
    assert history[-1]["to_status"] == "false_positive"


def test_findings_filter_by_source_system(client: TestClient, project_payload: dict):
    project = active_project(client, project_payload)
    confirm_file_assets(client, project["id"], CSV_DIR)
    client.post(f"/api/projects/{project['id']}/scans", json={})

    his = client.get(
        f"/api/projects/{project['id']}/findings", params={"system": "HIS"}
    ).json()
    emr = client.get(
        f"/api/projects/{project['id']}/findings", params={"system": "EMR"}
    ).json()
    assert his["total"] > 0
    assert {item["source_system"] for item in his["items"]} == {"HIS"}
    assert emr["total"] == 0


def test_report_selection_body_and_appendix(client: TestClient, project_payload: dict):
    project = active_project(client, project_payload)
    confirm_file_assets(client, project["id"], CSV_DIR)
    client.post(f"/api/projects/{project['id']}/scans", json={})
    items = client.get(f"/api/projects/{project['id']}/findings").json()["items"]
    confirmed = next(item for item in items if item["severity"] == "high")
    client.patch(
        f"/api/projects/{project['id']}/findings/{confirmed['id']}",
        json={"status": "confirmed", "owner": "李主任"},
    )
    selection = client.app.state.scans.report_selection(project["id"])
    body_ids = {item["id"] for item in selection["body"]}
    appendix_ids = {item["id"] for item in selection["appendix"]}
    assert confirmed["id"] in body_ids
    assert all(
        item["status"] == "confirmed"
        or (item["status"] == "pending" and item["severity"] == "high")
        for item in selection["body"]
    )
    assert body_ids.isdisjoint(appendix_ids)
    assert selection["summary"]["total"] == len(body_ids) + len(appendix_ids)


def test_scan_requires_active_project(client: TestClient, project_payload: dict):
    project = client.post("/api/projects", json=project_payload).json()
    response = client.post(f"/api/projects/{project['id']}/scans", json={})
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "PROJECT_NOT_ACTIVE"
