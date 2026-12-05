from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

import openpyxl
from fastapi.testclient import TestClient


ROOT = Path(__file__).resolve().parents[1]
CSV_DIR = ROOT / "sample-data" / "csv"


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


def create_source(client: TestClient, project_id: str, path: Path, **overrides) -> dict:
    payload = {
        "name": "合成 CSV 目录",
        "system": "HIS",
        "source_type": "directory",
        "path": str(path),
        "owner": "王工",
        **overrides,
    }
    response = client.post(f"/api/projects/{project_id}/sources", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def preview(client: TestClient, project_id: str, source_id: str, **payload) -> dict:
    response = client.post(
        f"/api/projects/{project_id}/sources/{source_id}/preview",
        json={"limit": 20, **payload},
    )
    assert response.status_code == 200, response.text
    return response.json()


def confirm_assets(client: TestClient, project_id: str, source_id: str, preview_data: dict) -> dict:
    assets = []
    for item in preview_data["items"]:
        assets.append(
            {
                "relative_path": item["relative_path"],
                "sheet_name": item["sheet_name"],
                "technical_name": item["technical_name"],
                "business_name": item["asset_suggestion"]["business_name"],
                "domain": item["asset_suggestion"]["domain"],
                "row_count": item["row_count"],
                "fields": [
                    {
                        "name": field["name"],
                        "business_name": field["business_name"],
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
    return client.post(
        f"/api/projects/{project_id}/sources/{source_id}/confirm",
        json={"preview_token": preview_data["preview_token"], "assets": assets},
    )


def test_source_preview_confirm_12_csv_and_audit(
    client: TestClient, project_payload: dict, db_file: Path
):
    project = active_project(client, project_payload)
    source = create_source(client, project["id"], CSV_DIR)
    assert source["status"] == "pending"

    data = preview(client, project["id"], source["id"])
    assert len(data["items"]) == 12
    assert data["errors"] == []
    assert data["preview_token"]
    assert all(item["row_count"] > 0 for item in data["items"])

    patient = next(item for item in data["items"] if item["relative_path"] == "patient_master.csv")
    fields = {field["name"]: field for field in patient["fields"]}
    assert fields["name"]["sensitivity_level"] == "high"
    assert fields["name"]["sample_masked"] != "张伟"
    assert fields["id_card"]["sensitivity_level"] == "high"
    assert fields["id_card"]["sample_masked"] != "110101199001011234"
    assert fields["phone"]["data_type"] == "text"

    stored = confirm_assets(client, project["id"], source["id"], data)
    assert stored.status_code == 200, stored.text
    result = stored.json()
    assert result["created"] == 12
    assert result["asset_count"] == 12
    assert result["source"]["status"] == "connected"

    assets = client.get(f"/api/projects/{project['id']}/assets").json()
    assert assets["total"] == 12
    assert assets["stats"]["rows"] > 0
    assert assets["stats"]["fields"] > 0

    detail = client.get(f"/api/projects/{project['id']}/assets/{assets['items'][0]['id']}").json()
    assert len(detail["fields"]) == detail["field_count"]

    source_audit = client.get(
        f"/api/projects/{project['id']}/sources/{source['id']}/audit"
    ).json()["items"]
    assert [event["action"] for event in source_audit[:3]] == [
        "source.assets_confirmed",
        "source.previewed",
        "source.created",
    ]

    conn = sqlite3.connect(db_file)
    try:
        samples = [row[0] for row in conn.execute("SELECT sample_masked FROM fields")]
    finally:
        conn.close()
    assert "张伟" not in samples
    assert "110101199001011234" not in samples


def test_preview_token_is_one_time(client: TestClient, project_payload: dict):
    project = active_project(client, project_payload)
    source = create_source(client, project["id"], CSV_DIR)
    data = preview(client, project["id"], source["id"])

    first = confirm_assets(client, project["id"], source["id"], data)
    assert first.status_code == 200
    second = confirm_assets(client, project["id"], source["id"], data)
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "PREVIEW_TOKEN_USED"


def test_gbk_csv_and_excel_are_supported(
    client: TestClient, project_payload: dict, tmp_path: Path
):
    project = active_project(client, project_payload)
    data_dir = tmp_path / "hospital-export"
    data_dir.mkdir()

    with (data_dir / "患者.csv").open("w", encoding="gbk", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["患者姓名", "身份证号", "就诊日期"])
        writer.writerow(["李明", "370101199001011234", "2026-01-02"])

    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "费用"
    sheet.append(["结算号", "总费用"])
    sheet.append(["S0001", 120.5])
    workbook.save(data_dir / "费用.xlsx")

    source = create_source(client, project["id"], data_dir)
    data = preview(client, project["id"], source["id"])
    assert len(data["items"]) == 2
    assert {item["encoding"] for item in data["items"]} == {"gb18030", "excel"}
    assert any(item["sheet_name"] == "费用" for item in data["items"])


def test_missing_path_has_readable_error(client: TestClient, project_payload: dict):
    project = active_project(client, project_payload)
    source = create_source(client, project["id"], Path("C:/definitely-not-a-hospital-export"))
    response = client.post(
        f"/api/projects/{project['id']}/sources/{source['id']}/preview",
        json={"limit": 20},
    )
    assert response.status_code == 422
    assert "目录不存在" in response.json()["error"]["message"]

    refreshed = client.get(f"/api/projects/{project['id']}/sources/{source['id']}").json()
    assert refreshed["status"] == "failed"
    assert "目录不存在" in refreshed["last_error"]


def test_source_requires_active_project(client: TestClient, project_payload: dict):
    project = client.post("/api/projects", json=project_payload).json()
    response = client.post(
        f"/api/projects/{project['id']}/sources",
        json={
            "name": "未启动项目",
            "source_type": "directory",
            "path": str(CSV_DIR),
        },
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "PROJECT_NOT_ACTIVE"


def test_sftp_config_requires_host_and_user(client: TestClient, project_payload: dict):
    project = active_project(client, project_payload)
    response = client.post(
        f"/api/projects/{project['id']}/sources",
        json={"name": "SFTP", "source_type": "sftp", "path": "/export"},
    )
    assert response.status_code == 422
    assert "SFTP" in response.json()["error"]["message"]
