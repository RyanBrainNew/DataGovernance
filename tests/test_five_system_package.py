from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import openpyxl

from app.rules import RULE_BY_ID
from app.source_reader import preview_source


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "sample-data" / "five-systems"


def test_package_has_five_systems_and_requested_formats():
    manifest = json.loads((PACKAGE / "manifest.json").read_text(encoding="utf-8"))
    assert set(manifest["systems"]) == {"HIS", "EMR", "LIS", "HDR", "INSURANCE"}
    for system in manifest["systems"]:
        system_dir = PACKAGE / system
        assert (system_dir / "README.md").is_file()
        assert (system_dir / "field_dictionary.csv").is_file()
        assert (system_dir / "data").is_dir()

    assert (PACKAGE / "HIS" / "data" / "patient_master.csv").read_bytes().startswith(b"\xef\xbb\xbf")
    gbk_text = (PACKAGE / "HIS" / "data" / "visit.csv").read_text(encoding="gb18030")
    assert "V00003" in gbk_text

    workbook = openpyxl.load_workbook(PACKAGE / "HDR" / "data" / "病案首页导出.xlsx", read_only=True)
    assert set(workbook.sheetnames) == {"首页", "诊断", "手术"}
    workbook.close()

    assert (PACKAGE / "sftp" / "HIS" / "2026-11" / "patient_master.csv").is_file()
    assert (PACKAGE / "docs" / "医院数据接入勘察表.xlsx").is_file()
    assert (PACKAGE / "docs" / "向医院要什么数据.md").is_file()

    survey = openpyxl.load_workbook(
        PACKAGE / "docs" / "医院数据接入勘察表.xlsx", read_only=True
    )
    assert set(survey.sheetnames) == {"系统接入", "字段责任人", "审批与脱敏"}
    survey.close()


def test_expected_issues_map_to_existing_rules_with_evidence():
    manifest = json.loads((PACKAGE / "manifest.json").read_text(encoding="utf-8"))
    issues = manifest["injected_issues"]
    assert len(issues) >= 10
    for issue in issues:
        assert issue["expected_rule_id"] in RULE_BY_ID
        assert issue["evidence_file"]
        assert issue["record_key"]
        assert issue["field"]
        assert issue["description"]
    assert len({issue["id"] for issue in issues}) == len(issues)


def test_sqlite_contains_twelve_tables():
    conn = sqlite3.connect(PACKAGE / "hospital_five_system.db")
    try:
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name"
            )
        }
    finally:
        conn.close()
    assert tables == {
        "patient_master", "visit", "outpatient_visit", "progress_note",
        "emr_diagnosis", "lab_result", "lab_item_dict", "hdr_homepage",
        "hdr_diagnosis", "surgery_anesthesia", "billing_settlement",
        "billing_fee_detail",
    }


def test_connector_reads_gbk_and_semicolon_exports():
    his = preview_source(
        {
            "id": "SRC-HIS",
            "source_type": "directory",
            "access_mode": "local",
            "path": str(PACKAGE / "HIS" / "data"),
            "config": {},
        },
        limit=5,
    )
    assert his["errors"] == []
    assert len(his["items"]) == 3
    encodings = {item["encoding"] for item in his["items"]}
    assert {"gb18030", "utf-8-sig", "utf-8"} <= encodings

    insurance = preview_source(
        {
            "id": "SRC-INSURANCE",
            "source_type": "directory",
            "access_mode": "local",
            "path": str(PACKAGE / "INSURANCE" / "data"),
            "config": {},
        },
        limit=5,
    )
    assert insurance["errors"] == []
    assert len(insurance["items"]) == 2
    assert any(item["delimiter"] == ";" for item in insurance["items"])
