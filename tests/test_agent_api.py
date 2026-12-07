from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

from fastapi.testclient import TestClient


ROOT = Path(__file__).resolve().parents[1]
CSV_DIR = ROOT / "sample-data" / "csv"


def active_project(client: TestClient, payload: dict) -> dict:
    project = client.post("/api/projects", json=payload).json()
    activated = client.post(
        f"/api/projects/{project['id']}/activate",
        json={"acknowledge_warnings": False},
    )
    assert activated.status_code == 200, activated.text
    return activated.json()


def create_session(client: TestClient, project_id: str, actor: str = "王工") -> str:
    response = client.post(
        "/api/agent/sessions",
        json={"project_id": project_id},
        headers={"X-Actor": quote(actor)},
    )
    assert response.status_code == 201, response.text
    return response.json()["session"]["id"]


def test_conversation_prepares_real_canvas_and_commits_once(
    client: TestClient, project_payload: dict
):
    project = active_project(client, project_payload)
    session_id = create_session(client, project["id"])
    response = client.post(
        f"/api/agent/sessions/{session_id}/messages",
        json={"message": f"接入 HIS 的 CSV 目录 {CSV_DIR}"},
        headers={"X-Actor": quote("王工")},
    )
    assert response.status_code == 200, response.text
    turn = response.json()
    assert turn["stage"] == "preview_ready"
    assert turn["preview"]["items"]
    assert len(turn["assets"]) == 12
    assert turn["confirmation"]["status"] == "pending"
    assert turn["confirmation"]["wrote_assets"] is False
    assert [item["tool_name"] for item in turn["trace"]] == [
        "register_file_source",
        "preview_source",
        "suggest_field_mapping",
        "prepare_source_import",
    ]
    assert turn["trace"][-1]["result"]["wrote_assets"] is False

    assets = client.get(f"/api/projects/{project['id']}/assets").json()
    assert assets["total"] == 0
    status = client.get(f"/api/projects/{project['id']}/agent-status").json()
    assert status["last_session_stage"] == "preview_ready"
    assert status["pending_confirmations"] == 1
    assert "12 个资产" in status["last_suggestion"]

    mcp = client.get("/api/agent/mcp-status").json()
    assert mcp["services"][0]["name"] == "checkup-mcp"
    assert mcp["services"][0]["tool_count"] >= 30

    wrong_actor = client.post(
        f"/api/agent/confirmations/{turn['confirmation']['id']}/commit",
        headers={"X-Actor": quote("其他人")},
    )
    assert wrong_actor.status_code == 403
    assert wrong_actor.json()["error"]["code"] == "CONFIRMATION_ACTOR_MISMATCH"

    committed = client.post(
        f"/api/agent/confirmations/{turn['confirmation']['id']}/commit",
        headers={"X-Actor": quote("王工")},
    )
    assert committed.status_code == 200, committed.text
    assert committed.json()["stage"] == "committed"
    assert len(committed.json()["assets"]) == 12
    assert client.get(f"/api/projects/{project['id']}/assets").json()["total"] == 12
    committed_status = client.get(f"/api/projects/{project['id']}/agent-status").json()
    assert committed_status["pending_confirmations"] == 0
    assert committed_status["last_session_stage"] == "committed"

    again = client.post(
        f"/api/agent/confirmations/{turn['confirmation']['id']}/commit",
        headers={"X-Actor": quote("王工")},
    )
    assert again.status_code == 409
    assert again.json()["error"]["code"] == "CONFIRMATION_ALREADY_USED"

    audit = client.get("/api/audit", params={"entity_type": "agent_confirmation"}).json()
    actions = [item["action"] for item in audit["items"]]
    assert "agent.prepared" in actions
    assert "agent.committed" in actions


def test_sftp_intent_is_collected_before_connection(
    client: TestClient, project_payload: dict
):
    project = active_project(client, project_payload)
    session_id = create_session(client, project["id"])
    first = client.post(
        f"/api/agent/sessions/{session_id}/messages",
        json={"message": "我要接 SFTP 的病案首页"},
        headers={"X-Actor": quote("王工")},
    ).json()
    assert first["stage"] == "sftp_collecting"
    assert set(first["missing"]) == {"path", "sftp_host", "sftp_username"}
    assert first["confirmation"] is None

    second = client.post(
        f"/api/agent/sessions/{session_id}/messages",
        json={"message": "host=10.0.0.8 user=his path=/export/hdr"},
        headers={"X-Actor": quote("王工")},
    ).json()
    assert second["stage"] == "sftp_ready"
    assert second["source"]["system"] == "HDR"
    assert second["source"]["sftp_host"] == "10.0.0.8"
    assert second["source"]["sftp_username"] == "his"
    assert second["source"]["path"] == "/export/hdr"
    assert second["confirmation"] is None
    assert client.get(f"/api/projects/{project['id']}/assets").json()["total"] == 0


def test_manual_form_uses_the_same_confirmation_gate(
    client: TestClient, project_payload: dict
):
    project = active_project(client, project_payload)
    prepared = client.post(
        "/api/agent/prepare",
        json={
            "project_id": project["id"],
            "source": {
                "name": "手工 CSV 目录",
                "system": "HIS",
                "source_type": "directory",
                "path": str(CSV_DIR),
                "owner": "王工",
            },
            "limit": 20,
        },
        headers={"X-Actor": quote("王工")},
    )
    assert prepared.status_code == 201, prepared.text
    data = prepared.json()
    assert data["stage"] == "preview_ready"
    assert len(data["assets"]) == 12
    assert client.get(f"/api/projects/{project['id']}/assets").json()["total"] == 0

    committed = client.post(
        f"/api/agent/confirmations/{data['confirmation']['id']}/commit",
        headers={"X-Actor": quote("王工")},
    )
    assert committed.status_code == 200
    assert client.get(f"/api/projects/{project['id']}/assets").json()["total"] == 12


def test_agent_session_is_bound_to_actor(client: TestClient, project_payload: dict):
    project = active_project(client, project_payload)
    session_id = create_session(client, project["id"], actor="王工")
    response = client.post(
        f"/api/agent/sessions/{session_id}/messages",
        json={"message": "接入 HIS 的 CSV 目录"},
        headers={"X-Actor": quote("其他人")},
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "AGENT_SESSION_ACTOR_MISMATCH"
