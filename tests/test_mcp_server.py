from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client


ROOT = Path(__file__).resolve().parents[1]


def run_mcp_flow(db_path: Path) -> dict:
    async def flow() -> dict:
        env = {**os.environ, "CHECKUP_DB_PATH": str(db_path), "PYTHONPATH": str(ROOT)}
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "app.mcp_server"],
            env=env,
        )
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()

                tools = await session.list_tools()
                names = sorted(tool.name for tool in tools.tools)

                manifest = await session.call_tool("get_platform_manifest", {})
                manifest_data = json.loads(manifest.content[0].text)

                created = await session.call_tool(
                    "create_checkup_project",
                    {
                        "hospital_name": "平阴县人民医院",
                        "hospital_level": "二级甲等",
                        "owner": "李工",
                        "start_date": "2026-12-01",
                        "end_date": "2026-12-12",
                        "data_mode": "file",
                        "systems": ["HIS", "EMR", "LIS", "HDR", "YB"],
                        "table_budget": 60,
                        "actor": "Claude Desktop",
                    },
                )
                project = json.loads(created.content[0].text)

                activated = await session.call_tool(
                    "activate_checkup_project",
                    {"project_id": project["id"], "actor": "Claude Desktop"},
                )
                active_project = json.loads(activated.content[0].text)

                audit = await session.call_tool(
                    "get_project_audit", {"project_id": project["id"]}
                )
                audit_data = json.loads(audit.content[0].text)

                resource = await session.read_resource(f"checkup://projects/{project['id']}")
                resource_data = json.loads(resource.contents[0].text)

                bad = await session.call_tool(
                    "create_checkup_project",
                    {
                        "hospital_name": "错误示例医院",
                        "hospital_level": "二级甲等",
                        "owner": "李工",
                        "start_date": "2026-12-01",
                        "end_date": "2026-12-12",
                        "data_mode": "file",
                        "systems": ["NOT_A_SYSTEM"],
                        "table_budget": 60,
                    },
                )

                templates = await session.list_resource_templates()

                return {
                    "tools": names,
                    "manifest_systems": len(manifest_data["systems"]),
                    "project": project,
                    "active_status": active_project["status"],
                    "audit_actions": [event["action"] for event in audit_data["items"]],
                    "audit_actors": {event["actor"] for event in audit_data["items"]},
                    "resource_id": resource_data["id"],
                    "bad_is_error": bad.is_error,
                    "bad_text": bad.content[0].text,
                    "templates": [item.uri_template for item in templates.resource_templates],
                }

    return asyncio.run(flow())


def test_mcp_exposes_project_tools_and_audits_agent(tmp_path: Path):
    result = run_mcp_flow(tmp_path / "mcp-test.db")

    assert result["tools"] == [
        "activate_checkup_project",
        "archive_checkup_project",
        "create_checkup_project",
        "get_platform_manifest",
        "get_project",
        "get_project_audit",
        "list_projects",
        "update_checkup_project",
    ]
    assert result["manifest_systems"] == 18
    assert result["project"]["status"] == "draft"
    assert result["active_status"] == "active"
    assert result["audit_actions"][:2] == ["project.activated", "project.created"]
    assert result["audit_actors"] == {"Claude Desktop"}
    assert result["resource_id"] == result["project"]["id"]
    assert result["bad_is_error"] is True
    assert "未知系统编码" in result["bad_text"]
    assert result["templates"] == ["checkup://projects/{project_id}"]
