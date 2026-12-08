from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient


ROOT = Path(__file__).resolve().parents[1]
CSV_DIR = ROOT / "sample-data" / "csv"


def _active_project(client: TestClient, payload: dict) -> dict:
    project = client.post("/api/projects", json=payload).json()
    activated = client.post(
        f"/api/projects/{project['id']}/activate",
        json={"acknowledge_warnings": False},
    )
    assert activated.status_code == 200, activated.text
    return project


def _confirm_assets(client: TestClient, project_id: str) -> dict:
    source = client.post(
        f"/api/projects/{project_id}/sources",
        json={
            "name": "工作台验收数据源",
            "system": "HIS",
            "source_type": "directory",
            "path": str(CSV_DIR),
            "owner": "王工",
        },
    ).json()
    preview = client.post(
        f"/api/projects/{project_id}/sources/{source['id']}/preview",
        json={"limit": 20},
    ).json()
    assets = [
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
        for item in preview["items"]
    ]
    confirmed = client.post(
        f"/api/projects/{project_id}/sources/{source['id']}/confirm",
        json={"preview_token": preview["preview_token"], "assets": assets},
    )
    assert confirmed.status_code == 200, confirmed.text
    return source


def test_workbench_aggregates_project_to_delivery(
    client: TestClient, project_payload: dict
):
    project = _active_project(client, project_payload)
    project_id = project["id"]
    _confirm_assets(client, project_id)

    scan = client.post(f"/api/projects/{project_id}/scans", json={}).json()
    report = client.post(
        f"/api/projects/{project_id}/reports", json={"scan_id": scan["id"]}
    ).json()
    delivery = client.post(
        f"/api/projects/{project_id}/reports/{report['id']}/delivery"
    ).json()

    response = client.get(f"/api/projects/{project_id}/workbench")
    assert response.status_code == 200, response.text
    data = response.json()

    assert data["project"]["id"] == project_id
    assert data["sources"]["total"] == 1
    assert data["sources"]["connected"] == 1
    assert data["assets"]["total"] == 12
    assert data["assets"]["fields"] > 0
    assert data["assets"]["sensitivity"]["high"] > 0
    assert data["scan"]["latest"]["id"] == scan["id"]
    assert data["scan"]["latest"]["status"] == "completed"
    assert data["findings"]["total"] == scan["stats"]["findings"]
    assert data["findings"]["severity"]["high"] > 0
    assert data["findings"]["by_rule"]
    assert data["findings"]["recent"][0]["id"]
    assert data["report"]["latest"]["id"] == report["id"]
    assert data["report"]["latest"]["status"] == "completed"
    assert data["delivery"]["status"] == "pending"
    assert data["delivery"]["item"]["id"] == delivery["id"]
    assert data["agent"]["project_id"] == project_id
    actions = {event["action"] for event in data["events"]}
    assert {"project.created", "scan.completed", "report.generated", "delivery.created"} <= actions


def test_workbench_empty_project_has_stable_shape(
    client: TestClient, project_payload: dict
):
    project = client.post("/api/projects", json=project_payload).json()
    response = client.get(f"/api/projects/{project['id']}/workbench")
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["project"]["status"] == "draft"
    assert data["sources"]["total"] == 0
    assert data["assets"]["total"] == 0
    assert data["scan"]["latest"] is None
    assert data["findings"]["total"] == 0
    assert data["report"]["latest"] is None
    assert data["delivery"]["status"] == "none"
    assert data["events"][0]["action"] == "project.created"


def test_workbench_missing_project_returns_404(client: TestClient):
    response = client.get("/api/projects/CKP-NOT-FOUND/workbench")
    assert response.status_code == 404
