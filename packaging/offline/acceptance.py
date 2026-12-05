"""单机离线验收：A0–A7 一键跑通，不需要启动 Web 服务。"""

from __future__ import annotations

import json
import os
import sqlite3
import sys
import tempfile
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parent
while not (ROOT / "app").is_dir() and ROOT.parent != ROOT:
    ROOT = ROOT.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("CHECKUP_SECRET_KEY", "acceptance-only-secret")
workdir = Path(tempfile.mkdtemp(prefix="checkup-acceptance-"))
os.environ["CHECKUP_DATA_DIR"] = str(workdir)
os.environ["CHECKUP_DB_PATH"] = str(workdir / "acceptance.db")

from fastapi.testclient import TestClient  # noqa: E402

from app.factory import create_app  # noqa: E402


CSV_DIR = ROOT / "sample-data" / "csv"
SQLITE_DB = ROOT / "sample-data" / "hospital_demo.db"
FIVE_SYSTEM_DIR = ROOT / "sample-data" / "five-systems"
checks: list[dict] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    checks.append({"name": name, "passed": bool(condition), "detail": detail})
    print(("PASS " if condition else "FAIL ") + name + (f" · {detail}" if detail else ""))
    if not condition:
        raise SystemExit(1)


def activate(client: TestClient, payload: dict) -> dict:
    project = client.post("/api/projects", json=payload).json()
    client.post(
        f"/api/projects/{project['id']}/activate",
        json={"acknowledge_warnings": False},
    )
    return project


def confirm_source(client: TestClient, project_id: str, payload: dict) -> dict:
    source = client.post(f"/api/projects/{project_id}/sources", json=payload).json()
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
    if confirmed.status_code != 200:
        raise SystemExit(f"资产确认失败：{confirmed.text}")
    return {"source": source, "preview": preview, "assets": len(assets)}


def base_payload(name: str, mode: str) -> dict:
    return {
        "hospital_name": name,
        "hospital_level": "三级甲等",
        "owner": "验收工程师",
        "start_date": "2026-12-08",
        "end_date": "2026-12-19",
        "data_mode": mode,
        "systems": ["HIS", "EMR", "LIS", "HDR"],
        "table_budget": 80,
        "notes": "离线验收",
    }


def main() -> None:
    started = time.time()
    with TestClient(create_app(workdir / "acceptance.db", internal_token="")) as client:
        meta = client.get("/api/meta").json()
        check("系统目录可用", len(meta["systems"]) == 18, f"{len(meta['systems'])} 个系统")

        manifest = json.loads(
            (FIVE_SYSTEM_DIR / "manifest.json").read_text(encoding="utf-8")
        )
        check(
            "A0 五系统仿真包",
            set(manifest["systems"]) == {"HIS", "EMR", "LIS", "HDR", "INSURANCE"},
        )
        check(
            "A0 字段字典与勘察表",
            all(
                (FIVE_SYSTEM_DIR / system / "field_dictionary.csv").is_file()
                for system in manifest["systems"]
            )
            and (FIVE_SYSTEM_DIR / "docs" / "医院数据接入勘察表.xlsx").is_file(),
        )
        check(
            "A0 预置问题可复核",
            len(manifest["injected_issues"]) >= 10
            and all(
                issue["expected_rule_id"] and issue["evidence_file"] and issue["record_key"]
                for issue in manifest["injected_issues"]
            ),
            f"{len(manifest['injected_issues'])} 个问题",
        )
        five_conn = sqlite3.connect(FIVE_SYSTEM_DIR / "hospital_five_system.db")
        try:
            five_tables = five_conn.execute(
                "SELECT COUNT(*) FROM sqlite_master WHERE type = 'table'"
            ).fetchone()[0]
        finally:
            five_conn.close()
        check("A0 五系统 SQLite 12 张表", five_tables == 12, str(five_tables))

        five_project = activate(client, base_payload("验收医院·五系统", "file"))
        five_source = client.post(
            f"/api/projects/{five_project['id']}/sources",
            json={
                "name": "HIS GBK 导出",
                "system": "HIS",
                "source_type": "directory",
                "path": str(FIVE_SYSTEM_DIR / "HIS" / "data"),
                "owner": "验收工程师",
            },
        ).json()
        five_preview = client.post(
            f"/api/projects/{five_project['id']}/sources/{five_source['id']}/preview",
            json={"limit": 5},
        ).json()
        check(
            "A0 文件接入可读 GBK/BOM",
            len(five_preview["items"]) == 3
            and {"gb18030", "utf-8-sig"} <= {
                item["encoding"] for item in five_preview["items"]
            },
        )

        sqlite_project = activate(client, base_payload("验收医院·SQLite", "database"))
        sqlite_source = client.post(
            f"/api/projects/{sqlite_project['id']}/sources",
            json={
                "name": "合成 SQLite",
                "system": "HIS",
                "source_type": "database",
                "path": str(SQLITE_DB),
                "db_type": "sqlite",
                "owner": "验收工程师",
            },
        ).json()
        tested = client.post(
            f"/api/projects/{sqlite_project['id']}/sources/{sqlite_source['id']}/test"
        ).json()
        check("A1 SQLite 连接", tested.get("ok") is True, tested.get("version", ""))
        check("A1 识别 12 张表", tested.get("table_count") == 12, str(tested.get("table_count")))
        confirm_source(
            client,
            sqlite_project["id"],
            {
                "name": "合成 SQLite 资产",
                "system": "HIS",
                "source_type": "database",
                "path": str(SQLITE_DB),
                "db_type": "sqlite",
                "owner": "验收工程师",
            },
        )
        sqlite_scan = client.post(
            f"/api/projects/{sqlite_project['id']}/scans", json={}
        ).json()
        check("A1 SQLite 扫描完成", sqlite_scan["status"] == "completed")

        csv_project = activate(client, base_payload("验收医院·CSV", "file"))
        confirmed = confirm_source(
            client,
            csv_project["id"],
            {
                "name": "合成 CSV",
                "system": "HIS",
                "source_type": "directory",
                "path": str(CSV_DIR),
                "owner": "验收工程师",
            },
        )
        check("A2 CSV 导入 12 个资产", confirmed["assets"] == 12, str(confirmed["assets"]))
        scan = client.post(f"/api/projects/{csv_project['id']}/scans", json={}).json()
        findings = client.get(
            f"/api/projects/{csv_project['id']}/findings", params={"limit": 500}
        ).json()["items"]
        rule_ids = {item["rule_id"] for item in findings}
        expected = {
            "GEN-002", "GEN-004", "GEN-005", "GEN-007", "GEN-009", "GEN-011",
            "GEN-014", "GEN-016", "GEN-017", "HDR-001", "HDR-002", "HDR-003",
            "HDR-004", "HDR-005", "HDR-006", "HDR-007", "HDR-008", "HDR-009",
            "HDR-010", "HDR-011", "HDR-012",
        }
        hits = len(rule_ids & expected)
        check("A3 预置问题命中 ≥8 类", hits >= 8, f"{hits} 类")
        check("A3 12 条 HDR 规则全部命中", all(f"HDR-{i:03d}" in rule_ids for i in range(1, 13)))
        check(
            "A3 问题要素完整",
            all(item["recommendation"] and item["impact"] and item["owner"] and item["evidence"] for item in findings),
        )
        serialized = json.dumps(findings, ensure_ascii=False)
        check(
            "A3 无原始 PHI 泄漏",
            "110105198101010001X" not in serialized and "13800016621" not in serialized,
        )

        report = client.post(
            f"/api/projects/{csv_project['id']}/reports", json={"scan_id": scan["id"]}
        ).json()
        pdf_path = Path(report["pdf_path"])
        pdf_bytes = pdf_path.read_bytes()
        check("A4 报告生成", report["status"] == "completed", report["id"])
        check("A4 PDF 文件有效", pdf_bytes[:4] == b"%PDF" and len(pdf_bytes) > 50_000)
        try:
            from pypdf import PdfReader

            pages = len(PdfReader(str(pdf_path)).pages)
            check("A4 3 页正文 + 附录", pages >= 5, f"{pages} 页")
        except ImportError:
            print("WARN 未安装 pypdf，跳过 PDF 页数检查")

        high = next(item for item in findings if item["severity"] == "high")
        updated = client.patch(
            f"/api/projects/{csv_project['id']}/findings/{high['id']}",
            json={"status": "confirmed", "owner": "病案室", "due_date": "2026-12-20"},
        )
        check("A5 问题状态流转", updated.status_code == 200 and updated.json()["status"] == "confirmed")
        events = client.get(
            f"/api/projects/{csv_project['id']}/findings/{high['id']}/events"
        ).json()["items"]
        check("A5 状态历史", len(events) >= 2)

        delivery = client.post(
            f"/api/projects/{csv_project['id']}/reports/{report['id']}/delivery"
        ).json()
        page = client.get(f"/read/{delivery['token']}")
        public_payload = client.get(f"/api/delivery/{delivery['token']}").json()
        public_html = client.get(f"/api/delivery/{delivery['token']}/html").text
        internal_html = client.get(
            f"/api/projects/{csv_project['id']}/reports/{report['id']}/html"
        ).text
        check("A6 客户只读页可打开", page.status_code == 200 and "客户只读报告" in page.text)
        check("A6 客户页内容一致", public_html == internal_html)
        check(
            "A6 不暴露原始数据",
            "evidence" not in json.dumps(public_payload, ensure_ascii=False)
            and "110105198101010001X" not in json.dumps(public_payload, ensure_ascii=False),
        )
        confirmed_delivery = client.post(
            f"/api/delivery/{delivery['token']}/confirm",
            json={"customer_name": "李院长", "customer_title": "信息中心主任", "note": "验收确认"},
        ).json()
        check("A6 客户确认记录", confirmed_delivery["delivery"]["status"] == "confirmed")

        temp_dir = workdir / "tmp" / csv_project["id"]
        temp_dir.mkdir(parents=True, exist_ok=True)
        (temp_dir / "raw.csv").write_text("x\n1\n", encoding="utf-8")
        cleaned_scan = client.post(
            f"/api/projects/{csv_project['id']}/scans", json={}
        ).json()
        check("A7 临时文件清理", not temp_dir.exists())
        audit = client.get(
            "/api/audit", params={"entity_type": "scan", "entity_id": cleaned_scan["id"]}
        ).json()["items"]
        check(
            "A7 清理审计",
            any(item["action"] == "scan.cleaned" and item["detail"].get("removed_files") == 1 for item in audit),
        )
        check("A7 本地日志", (workdir / "logs" / "checkup.log").is_file())

        agent_project = activate(client, base_payload("验收医院·AI 接入", "file"))
        agent_headers = {"X-Actor": "Acceptance Agent"}
        agent_session = client.post(
            "/api/agent/sessions",
            json={"project_id": agent_project["id"]},
            headers=agent_headers,
        ).json()["session"]
        prepared = client.post(
            f"/api/agent/sessions/{agent_session['id']}/messages",
            json={"message": f"接入 HIS 的 CSV 目录 {CSV_DIR}"},
            headers=agent_headers,
        ).json()
        check(
            "A8 对话生成真实预览",
            prepared["stage"] == "preview_ready"
            and len(prepared["preview"]["items"]) == 12
            and prepared["confirmation"]["wrote_assets"] is False,
        )
        check(
            "A8 确认前无资产",
            client.get(f"/api/projects/{agent_project['id']}/assets").json()["total"] == 0,
        )
        agent_commit = client.post(
            f"/api/agent/confirmations/{prepared['confirmation']['id']}/commit",
            headers=agent_headers,
        ).json()
        check(
            "A8 确认后写入资产",
            agent_commit["stage"] == "committed"
            and client.get(f"/api/projects/{agent_project['id']}/assets").json()["total"] == 12,
        )
        agent_trace = client.get(
            "/api/agent/trace", params={"project_id": agent_project["id"]}
        ).json()["items"]
        check(
            "A8 工具轨迹完整",
            {"prepare_source_import", "commit_source_import"} <= {
                item["tool_name"] for item in agent_trace
            }
            and all(item["actor"] == "Acceptance Agent" for item in agent_trace),
        )

    elapsed = round(time.time() - started, 1)
    result = {
        "status": "passed",
        "checks": checks,
        "elapsed_seconds": elapsed,
        "workdir": str(workdir),
    }
    output = ROOT / "dist" / "acceptance-report.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n全部验收通过，用时 {elapsed}s；明细：{output}")


if __name__ == "__main__":
    main()
