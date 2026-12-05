from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.factory import create_app


def create_project(client: TestClient, payload: dict, headers: dict | None = None) -> dict:
    response = client.post("/api/projects", json=payload, headers=headers or {})
    assert response.status_code == 201, response.text
    return response.json()


def test_meta_exposes_scope_catalog(client: TestClient):
    body = client.get("/api/meta").json()
    assert body["catalog_version"] == "v0.1"
    assert len(body["systems"]) == 18
    assert body["scope_limits"] == {
        "max_systems": 5,
        "min_tables": 50,
        "max_tables": 100,
        "max_days": 14,
    }
    assert [mode["value"] for mode in body["data_modes"]] == ["database", "file", "mixed"]


def test_create_project_generates_id_and_audit(client: TestClient, project_payload: dict):
    project = create_project(client, project_payload)
    assert project["id"].startswith("CKP-")
    assert project["id"].endswith("-001")
    assert project["status"] == "draft"
    assert project["can_activate"] is True
    assert project["warnings"] == []
    assert [system["code"] for system in project["scope"]["systems"]] == [
        "HIS",
        "EMR",
        "LIS",
        "HDR",
        "PACS",
    ]
    assert project["scope"]["table_budget"] == 80
    assert project["scope"]["catalog_version"] == "v0.1"

    audit = client.get(f"/api/projects/{project['id']}/audit").json()["items"]
    assert len(audit) == 1
    assert audit[0]["action"] == "project.created"
    assert audit[0]["actor"] == "交付负责人"


def test_create_requires_required_fields(client: TestClient):
    response = client.post("/api/projects", json={})
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert "hospital_name" in error["fields"]
    assert "owner" in error["fields"]
    assert "医院名称" in error["message"]


def test_rejects_unknown_system_and_invalid_period(client: TestClient, project_payload: dict):
    bad_system = {**project_payload, "systems": ["HIS", "NOT_A_SYSTEM"]}
    response = client.post("/api/projects", json=bad_system)
    assert response.status_code == 422
    assert "未知系统编码" in response.json()["error"]["fields"]["systems"]

    bad_period = {**project_payload, "end_date": "2026-12-01"}
    response = client.post("/api/projects", json=bad_period)
    assert response.status_code == 422
    assert "结束日期" in response.json()["error"]["message"]


def test_scope_warnings_gate_activation(client: TestClient, project_payload: dict):
    out_of_scope = {
        **project_payload,
        "systems": ["HIS", "EMR", "LIS", "HDR", "PACS", "YB"],
        "table_budget": 140,
        "start_date": "2026-12-01",
        "end_date": "2026-12-25",
    }
    project = create_project(client, out_of_scope)
    codes = {warning["code"] for warning in project["warnings"]}
    assert codes == {"SYSTEMS_OVER_LIMIT", "TABLES_ABOVE_MAX", "DURATION_OVER_LIMIT"}

    blocked = client.post(
        f"/api/projects/{project['id']}/activate",
        json={"acknowledge_warnings": False},
    )
    assert blocked.status_code == 409
    assert blocked.json()["error"]["code"] == "SCOPE_WARNINGS_UNACKNOWLEDGED"
    assert len(blocked.json()["error"]["detail"]["warnings"]) == 3

    activated = client.post(
        f"/api/projects/{project['id']}/activate",
        json={"acknowledge_warnings": True},
    )
    assert activated.status_code == 200
    assert activated.json()["status"] == "active"

    again = client.post(
        f"/api/projects/{project['id']}/activate",
        json={"acknowledge_warnings": True},
    )
    assert again.status_code == 409
    assert again.json()["error"]["code"] == "PROJECT_ALREADY_ACTIVE"

    actions = [event["action"] for event in client.get(f"/api/projects/{project['id']}/audit").json()["items"]]
    assert actions[:2] == ["project.activated", "project.created"]


def test_search_filter_and_stats(client: TestClient, project_payload: dict):
    first = create_project(client, project_payload)
    second_payload = {
        **project_payload,
        "hospital_name": "平阴县人民医院",
        "hospital_level": "二级甲等",
        "owner": "李工",
        "data_mode": "file",
    }
    second = create_project(client, second_payload)
    client.post(f"/api/projects/{second['id']}/activate", json={"acknowledge_warnings": False})

    by_name = client.get("/api/projects", params={"q": "平阴"}).json()
    assert by_name["total"] == 1
    assert by_name["items"][0]["id"] == second["id"]

    by_owner = client.get("/api/projects", params={"q": "王工"}).json()
    assert by_owner["total"] == 1
    assert by_owner["items"][0]["id"] == first["id"]

    active_only = client.get("/api/projects", params={"status": "active"}).json()
    assert active_only["total"] == 1
    assert active_only["stats"] == {"draft": 1, "active": 1, "archived": 0}


def test_update_writes_audit_and_freezes_scope_after_activation(
    client: TestClient, project_payload: dict
):
    project = create_project(client, project_payload)
    updated = client.patch(
        f"/api/projects/{project['id']}",
        json={"owner": "李工", "notes": "PACS 审批可能超期"},
        headers={"X-Operator": "%E6%9D%8E%E5%B7%A5"},
    )
    assert updated.status_code == 200
    assert updated.json()["owner"] == "李工"

    audit = client.get(f"/api/projects/{project['id']}/audit").json()["items"]
    assert audit[0]["action"] == "project.updated"
    assert audit[0]["actor"] == "李工"
    assert set(audit[0]["detail"]["changed"]) == {"owner", "notes"}

    client.post(f"/api/projects/{project['id']}/activate", json={"acknowledge_warnings": False})

    frozen = client.patch(f"/api/projects/{project['id']}", json={"systems": ["HIS"]})
    assert frozen.status_code == 409
    assert frozen.json()["error"]["code"] == "SCOPE_FROZEN"

    allowed = client.patch(
        f"/api/projects/{project['id']}",
        json={"end_date": "2026-12-20", "notes": "报告评审会改期"},
    )
    assert allowed.status_code == 200
    assert allowed.json()["end_date"] == "2026-12-20"


def test_rejects_null_patch_field(client: TestClient, project_payload: dict):
    project = create_project(client, project_payload)
    response = client.patch(f"/api/projects/{project['id']}", json={"owner": None})
    assert response.status_code == 422
    assert response.json()["error"]["detail"]["fields"] == {"owner": "不能为空"}


def test_patch_rejects_end_before_start(client: TestClient, project_payload: dict):
    project = create_project(client, project_payload)
    response = client.patch(
        f"/api/projects/{project['id']}",
        json={"start_date": "2026-12-10", "end_date": "2026-12-01"},
    )
    assert response.status_code == 422
    assert "结束日期不能早于开始日期" in response.json()["error"]["message"]


def test_put_alias_updates_project(client: TestClient, project_payload: dict):
    project = create_project(client, project_payload)
    response = client.put(f"/api/projects/{project['id']}", json={"owner": "赵工"})
    assert response.status_code == 200
    assert response.json()["owner"] == "赵工"


def test_archive_makes_project_read_only(client: TestClient, project_payload: dict):
    project = create_project(client, project_payload)
    archived = client.post(f"/api/projects/{project['id']}/archive")
    assert archived.status_code == 200
    assert archived.json()["status"] == "archived"
    assert archived.json()["can_activate"] is False

    response = client.patch(f"/api/projects/{project['id']}", json={"notes": "迟到修改"})
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "PROJECT_ARCHIVED"


def test_missing_project_returns_404(client: TestClient):
    response = client.get("/api/projects/CKP-19990101-001")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "PROJECT_NOT_FOUND"


def test_projects_survive_app_restart(tmp_path: Path, project_payload: dict):
    db_path = tmp_path / "restart.db"
    first_app = create_app(db_path)
    with TestClient(first_app) as first:
        project = create_project(first, project_payload)

    second_app = create_app(db_path)
    with TestClient(second_app) as second:
        response = second.get(f"/api/projects/{project['id']}")
        assert response.status_code == 200
        assert response.json()["hospital_name"] == project_payload["hospital_name"]
        assert response.json()["scope"]["table_budget"] == 80


def test_internal_token_guard(tmp_path: Path):
    app = create_app(tmp_path / "guarded.db", internal_token="test-secret")
    with TestClient(app) as guarded:
        assert guarded.get("/api/health").status_code == 200
        assert guarded.get("/api/projects").status_code == 401
        assert (
            guarded.get(
                "/api/projects",
                headers={"X-Checkup-Internal-Token": "test-secret"},
            ).status_code
            == 200
        )


def test_tenant_isolation(client: TestClient, project_payload: dict):
    tenant_one = create_project(client, project_payload)
    other_tenant = {"X-Tenant-Id": "2"}

    assert client.get(f"/api/projects/{tenant_one['id']}", headers=other_tenant).status_code == 404
    assert client.get("/api/projects", headers=other_tenant).json()["total"] == 0

    tenant_two = create_project(
        client,
        {**project_payload, "hospital_name": "租户二医院"},
        headers=other_tenant,
    )
    assert tenant_two["tenant_id"] == "2"
    assert client.get("/api/projects").json()["total"] == 1
    assert client.get("/api/projects", headers=other_tenant).json()["total"] == 1

    audit = client.get(f"/api/projects/{tenant_two['id']}/audit", headers=other_tenant).json()
    assert len(audit["items"]) == 1
    assert client.get(
        f"/api/projects/{tenant_two['id']}/audit",
        headers={"X-Tenant-Id": "1"},
    ).status_code == 404


def test_actor_header_from_yudao_wins(client: TestClient, project_payload: dict):
    project = create_project(
        client,
        project_payload,
        headers={
            "X-Operator": "%E4%BA%A4%E4%BB%98%E8%B4%9F%E8%B4%A3%E4%BA%BA",
            "X-Actor": "%E6%9D%8E%E5%B7%A5%231001",
        },
    )
    audit = client.get(f"/api/projects/{project['id']}/audit").json()["items"]
    assert audit[0]["actor"] == "李工#1001"

