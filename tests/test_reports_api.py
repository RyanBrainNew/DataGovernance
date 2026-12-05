from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient


ROOT = Path(__file__).resolve().parents[1]
CSV_DIR = ROOT / "sample-data" / "csv"


def _active_project(client: TestClient, payload: dict) -> dict:
    project = client.post("/api/projects", json=payload).json()
    client.post(
        f"/api/projects/{project['id']}/activate",
        json={"acknowledge_warnings": False},
    )
    return project


def _confirm_assets(client: TestClient, project_id: str) -> None:
    source = client.post(
        f"/api/projects/{project_id}/sources",
        json={
            "name": "报告验收数据源",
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
        f"/api/projects/{project_id}/sources/{source['id']}/confirm",
        json={"preview_token": preview["preview_token"], "assets": assets},
    )
    assert confirmed.status_code == 200, confirmed.text


def test_generate_report_html_pdf_and_reproducible(
    client: TestClient, project_payload: dict
):
    project = _active_project(client, project_payload)
    _confirm_assets(client, project["id"])
    scan = client.post(f"/api/projects/{project['id']}/scans", json={}).json()

    first = client.post(
        f"/api/projects/{project['id']}/reports", json={"scan_id": scan["id"]}
    )
    assert first.status_code == 201, first.text
    report = first.json()
    assert report["status"] == "completed"
    assert report["scan_id"] == scan["id"]
    assert report["rule_catalog_version"] == scan["rule_catalog_version"]
    assert report["summary"]["findings"] == scan["stats"]["findings"]
    assert report["summary"]["assets"] == 12

    html_path = Path(report["html_path"])
    pdf_path = Path(report["pdf_path"])
    html_text = html_path.read_text(encoding="utf-8")
    assert "数据治理体检执行报告" in html_text
    assert "附录：全部问题清单" in html_text
    assert html_text.count("Top 5 重点问题") == 1
    assert "110105198101010001X" not in html_text
    assert "13800016621" not in html_text
    assert pdf_path.read_bytes()[:4] == b"%PDF"
    assert pdf_path.stat().st_size > 50_000

    second = client.post(
        f"/api/projects/{project['id']}/reports", json={"scan_id": scan["id"]}
    ).json()
    assert second["summary"] == report["summary"]
    second_html = Path(second["html_path"]).read_text(encoding="utf-8")
    assert len(second_html) == len(html_text)

    listed = client.get(f"/api/projects/{project['id']}/reports").json()
    assert listed["total"] == 2
    detail = client.get(f"/api/projects/{project['id']}/reports/{report['id']}").json()
    assert detail["status"] == "completed"
    html_response = client.get(
        f"/api/projects/{project['id']}/reports/{report['id']}/html"
    )
    assert html_response.status_code == 200
    pdf_response = client.get(
        f"/api/projects/{project['id']}/reports/{report['id']}/pdf"
    )
    assert pdf_response.status_code == 200
    assert pdf_response.headers["content-type"] == "application/pdf"


def test_generate_report_without_scan_has_readable_error(
    client: TestClient, project_payload: dict
):
    project = _active_project(client, project_payload)
    response = client.post(f"/api/projects/{project['id']}/reports", json={})
    assert response.status_code == 409
    assert "先执行扫描" in response.json()["error"]["message"]
