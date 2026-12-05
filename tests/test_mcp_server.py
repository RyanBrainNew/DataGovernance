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

                registered = await session.call_tool(
                    "register_file_source",
                    {
                        "project_id": project["id"],
                        "name": "合成 CSV 目录",
                        "system": "HIS",
                        "source_type": "directory",
                        "path": str(ROOT / "sample-data" / "csv"),
                        "actor": "Claude Desktop",
                    },
                )
                source = json.loads(registered.content[0].text)

                previewed = await session.call_tool(
                    "preview_source",
                    {"project_id": project["id"], "source_id": source["id"], "limit": 20},
                )
                preview_data = json.loads(previewed.content[0].text)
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

                confirmed = await session.call_tool(
                    "confirm_source_assets",
                    {
                        "project_id": project["id"],
                        "source_id": source["id"],
                        "preview_token": preview_data["preview_token"],
                        "assets": assets,
                        "actor": "Claude Desktop",
                    },
                )
                confirmed_data = json.loads(confirmed.content[0].text)

                asset_list = await session.call_tool(
                    "list_assets", {"project_id": project["id"]}
                )
                asset_list_data = json.loads(asset_list.content[0].text)
                asset_detail = await session.call_tool(
                    "get_asset",
                    {
                        "project_id": project["id"],
                        "asset_id": asset_list_data["items"][0]["id"],
                    },
                )
                asset_detail_data = json.loads(asset_detail.content[0].text)

                catalog = await session.call_tool("get_rule_catalog", {})
                catalog_data = json.loads(catalog.content[0].text)
                scan_result = await session.call_tool(
                    "run_checkup_scan",
                    {"project_id": project["id"], "actor": "Claude Desktop"},
                )
                scan_data = json.loads(scan_result.content[0].text)
                scan_detail = await session.call_tool(
                    "get_checkup_scan",
                    {"project_id": project["id"], "scan_id": scan_data["id"]},
                )
                scan_detail_data = json.loads(scan_detail.content[0].text)
                scans = await session.call_tool(
                    "list_checkup_scans", {"project_id": project["id"]}
                )
                scans_data = json.loads(scans.content[0].text)
                runs = await session.call_tool(
                    "get_scan_rule_runs",
                    {"project_id": project["id"], "scan_id": scan_data["id"]},
                )
                runs_data = json.loads(runs.content[0].text)
                findings = await session.call_tool(
                    "list_findings", {"project_id": project["id"]}
                )
                findings_data = json.loads(findings.content[0].text)
                finding_detail = await session.call_tool(
                    "get_finding",
                    {
                        "project_id": project["id"],
                        "finding_id": findings_data["items"][0]["id"],
                    },
                )
                finding_detail_data = json.loads(finding_detail.content[0].text)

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
                    "source_status": source["status"],
                    "preview_items": len(preview_data["items"]),
                    "preview_rows": len(preview_data["items"][0]["rows"]),
                    "confirmed_count": confirmed_data["asset_count"],
                    "asset_total": asset_list_data["total"],
                    "asset_fields": asset_detail_data["field_count"],
                    "rule_count": len(catalog_data["items"]),
                    "scan_status": scan_data["status"],
                    "scan_detail_status": scan_detail_data["status"],
                    "scan_rules": scan_data["stats"]["rules"],
                    "scan_findings": scan_data["stats"]["findings"],
                    "scan_total": scans_data["total"],
                    "run_statuses": {item["status"] for item in runs_data["items"]},
                    "finding_total": findings_data["total"],
                    "finding_rule": finding_detail_data["rule_id"],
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
        "confirm_source_assets",
        "create_checkup_project",
        "generate_checkup_report",
        "get_asset",
        "get_checkup_report",
        "get_checkup_scan",
        "get_finding",
        "get_platform_manifest",
        "get_project",
        "get_project_audit",
        "get_report_selection",
        "get_rule_catalog",
        "get_scan_rule_runs",
        "get_source",
        "list_assets",
        "list_audit_events",
        "list_checkup_reports",
        "list_checkup_scans",
        "list_finding_events",
        "list_findings",
        "list_projects",
        "list_sources",
        "preview_source",
        "register_file_source",
        "retry_checkup_report",
        "retry_checkup_scan",
        "run_checkup_scan",
        "suggest_field_mapping",
        "update_checkup_project",
        "update_finding",
    ]
    assert result["manifest_systems"] == 18
    assert result["project"]["status"] == "draft"
    assert result["active_status"] == "active"
    assert result["audit_actions"][:2] == ["project.activated", "project.created"]
    assert result["audit_actors"] == {"Claude Desktop"}
    assert result["source_status"] == "pending"
    assert result["preview_items"] == 12
    assert result["preview_rows"] == 20
    assert result["confirmed_count"] == 12
    assert result["asset_total"] == 12
    assert result["asset_fields"] > 0
    assert result["rule_count"] == 32
    assert result["scan_status"] == "completed"
    assert result["scan_detail_status"] == "completed"
    assert result["scan_rules"] == 32
    assert result["scan_findings"] >= 8
    assert result["scan_total"] == 1
    assert result["run_statuses"] >= {"pass", "fail"}
    assert result["finding_total"] >= 8
    assert result["finding_rule"].startswith("GEN-")
    assert result["resource_id"] == result["project"]["id"]
    assert result["bad_is_error"] is True
    assert "未知系统编码" in result["bad_text"]
    assert result["templates"] == ["checkup://projects/{project_id}"]
