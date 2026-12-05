from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.factory import create_app


ROOT = Path(__file__).resolve().parents[1]
CSV_DIR = ROOT / "sample-data" / "csv"


def _prepare_report(client: TestClient, payload: dict) -> tuple[dict, dict]:
    project = client.post("/api/projects", json=payload).json()
    client.post(
        f"/api/projects/{project['id']}/activate",
        json={"acknowledge_warnings": False},
    )
    source = client.post(
        f"/api/projects/{project['id']}/sources",
        json={
            "name": "交付确认数据源",
            "system": "HIS",
            "source_type": "directory",
            "path": str(CSV_DIR),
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
    client.post(
        f"/api/projects/{project['id']}/sources/{source['id']}/confirm",
        json={"preview_token": preview["preview_token"], "assets": assets},
    )
    client.post(f"/api/projects/{project['id']}/scans", json={})
    report = client.post(
        f"/api/projects/{project['id']}/reports", json={}
    ).json()
    return project, report


def test_customer_read_only_delivery_and_confirmation(
    client: TestClient, project_payload: dict
):
    project, report = _prepare_report(client, project_payload)
    created = client.post(
        f"/api/projects/{project['id']}/reports/{report['id']}/delivery"
    )
    assert created.status_code == 201, created.text
    delivery = created.json()
    assert delivery["status"] == "pending"
    token = delivery["token"]
    assert delivery["read_only_url"].endswith(token)

    payload = client.get(f"/api/delivery/{token}").json()
    text = json.dumps(payload, ensure_ascii=False)
    assert payload["hospital_name"] == project["hospital_name"]
    assert payload["report"]["summary"]["findings"] > 0
    assert "evidence" not in text
    assert "110105198101010001X" not in text

    page = client.get(f"/read/{token}")
    assert page.status_code == 200
    assert "客户只读报告" in page.text

    public_html = client.get(f"/api/delivery/{token}/html")
    internal_html = client.get(
        f"/api/projects/{project['id']}/reports/{report['id']}/html"
    )
    assert public_html.text == internal_html.text

    public_pdf = client.get(f"/api/delivery/{token}/pdf")
    internal_pdf = client.get(
        f"/api/projects/{project['id']}/reports/{report['id']}/pdf"
    )
    assert public_pdf.content == internal_pdf.content

    confirmed = client.post(
        f"/api/delivery/{token}/confirm",
        json={
            "customer_name": "李院长",
            "customer_title": "信息中心主任",
            "note": "报告已收到，同意进入整改",
        },
    )
    assert confirmed.status_code == 200, confirmed.text
    body = confirmed.json()
    assert body["delivery"]["status"] == "confirmed"
    assert body["delivery"]["customer_name"] == "李院长"
    assert body["delivery"]["confirmed_at"]

    repeated = client.post(
        f"/api/delivery/{token}/confirm",
        json={"customer_name": "王主任"},
    )
    assert repeated.status_code == 409

    conn = client.app.state.db.connect()
    try:
        events = conn.execute(
            "SELECT action, actor FROM audit_events "
            "WHERE entity_type = 'delivery' AND entity_id = ? ORDER BY id",
            (delivery["id"],),
        ).fetchall()
    finally:
        conn.close()
    actions = [row["action"] for row in events]
    assert actions == ["delivery.created", "delivery.confirmed"]
    assert "李院长" in events[-1]["actor"]


def test_invalid_delivery_token_has_readable_error(client: TestClient):
    response = client.get("/api/delivery/not-a-real-token")
    assert response.status_code == 404
    assert "交付链接" in response.json()["error"]["message"]


def test_delivery_token_bypasses_internal_service_token(tmp_path: Path):
    with TestClient(create_app(tmp_path / "token.db", internal_token="secret")) as client:
        assert client.get("/api/projects").status_code == 401
        public = client.get("/api/delivery/not-a-real-token")
        assert public.status_code == 404
        assert "交付链接" in public.json()["error"]["message"]
