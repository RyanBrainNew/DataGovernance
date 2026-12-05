"""生成五系统医院数据治理仿真包。全部患者与业务记录均为合成数据。"""

from __future__ import annotations

import csv
import json
import shutil
import sqlite3
import sys
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


ROOT = Path(__file__).resolve().parents[2]
SAMPLE = ROOT / "sample-data"
TARGET = SAMPLE / "five-systems"
sys.path.insert(0, str(Path(__file__).parent))

import make_sample_data as base  # noqa: E402


PATIENT_COLUMNS = [
    "patient_id", "empi_id", "name", "id_card", "phone", "gender",
    "birth_date", "address", "created_at", "updated_at",
]
VISIT_COLUMNS = [
    "visit_id", "patient_id", "visit_type", "admit_date", "discharge_date",
    "dept_code", "dept_name", "attending_doctor", "diagnosis_code", "diagnosis_name",
]
OUTPATIENT_COLUMNS = [
    "outpatient_id", "patient_id", "visit_date", "dept_code", "dept_name",
    "doctor_name", "diagnosis_code", "diagnosis_name", "insurance_type",
]
NOTE_COLUMNS = [
    "note_id", "visit_id", "patient_id", "record_time", "record_type",
    "chief_complaint", "present_illness", "past_history", "physical_exam",
    "diagnosis", "treatment", "doctor_name", "dept_name",
]
EMR_DIAGNOSIS_COLUMNS = [
    "note_id", "visit_id", "patient_id", "diagnosis_type", "diagnosis_code",
    "diagnosis_name", "diagnosis_time", "doctor_name",
]
LAB_COLUMNS = [
    "report_id", "patient_id", "visit_id", "item_code", "item_name",
    "result_value", "unit", "reference_range", "report_time",
]
LAB_DICT_COLUMNS = [
    "item_code", "item_name", "standard_unit", "reference_range",
    "specimen_type", "effective_date",
]
HOMEPAGE_COLUMNS = [
    "visit_id", "patient_id", "admit_date", "discharge_date", "length_of_stay",
    "age", "primary_diagnosis_code", "primary_operation_code", "total_cost",
    "discharge_disposition", "death_flag", "transfer_flag",
]
HDR_DIAGNOSIS_COLUMNS = [
    "patient_id", "visit_id", "diagnosis_type", "diagnosis_code",
    "diagnosis_name", "admit_condition", "diagnosis_order", "doctor_name",
]
SURGERY_COLUMNS = [
    "surgery_id", "patient_id", "visit_id", "operation_code", "operation_name",
    "operation_start", "operation_end", "anesthesia_type", "asa_score", "surgeon",
]
SETTLEMENT_COLUMNS = [
    "settlement_id", "patient_id", "visit_id", "drg_code", "total_cost",
    "insurance_pay", "self_pay", "diagnosis_code", "admit_date", "discharge_date",
]
FEE_COLUMNS = ["settlement_id", "item_code", "item_name", "amount"]


FIELD_ROWS = [
    ("HIS", "patient_master", "patient_id", "患者主索引号", "text", "否", "medium", "信息中心", "院内唯一"),
    ("HIS", "patient_master", "empi_id", "主索引 ID", "text", "是", "medium", "信息中心", "跨系统患者匹配"),
    ("HIS", "patient_master", "name", "患者姓名", "text", "否", "high", "信息中心", "直接标识符"),
    ("HIS", "patient_master", "id_card", "身份证号", "text", "是", "high", "信息中心", "直接标识符"),
    ("HIS", "patient_master", "phone", "联系电话", "text", "是", "high", "信息中心", "直接标识符"),
    ("HIS", "patient_master", "birth_date", "出生日期", "date", "否", "high", "信息中心", "年龄校验依据"),
    ("HIS", "visit", "visit_id", "就诊号", "text", "否", "medium", "信息中心", "住院与门诊关联键"),
    ("HIS", "visit", "patient_id", "患者主索引号", "text", "否", "medium", "信息中心", "关联患者主索引"),
    ("HIS", "visit", "admit_date", "入院日期", "date", "否", "medium", "医务处", "核心日期"),
    ("HIS", "visit", "discharge_date", "出院日期", "date", "是", "medium", "医务处", "在院患者可为空"),
    ("HIS", "visit", "diagnosis_code", "主要诊断编码", "text", "是", "medium", "病案室", "需与首页核对"),
    ("EMR", "progress_note", "note_id", "病历文书号", "text", "否", "medium", "病案室", "文书唯一标识"),
    ("EMR", "progress_note", "visit_id", "就诊号", "text", "否", "medium", "病案室", "关联 HIS 就诊"),
    ("EMR", "progress_note", "chief_complaint", "主诉", "text", "是", "high", "临床科室", "病历自由文本"),
    ("EMR", "progress_note", "present_illness", "现病史", "text", "是", "high", "临床科室", "病历自由文本"),
    ("EMR", "progress_note", "diagnosis", "病历诊断", "text", "是", "medium", "病案室", "需结构化映射"),
    ("EMR", "emr_diagnosis", "diagnosis_code", "诊断编码", "text", "是", "medium", "病案室", "临床诊断编码"),
    ("LIS", "lab_result", "report_id", "检验报告号", "text", "否", "medium", "检验科", "报告唯一标识"),
    ("LIS", "lab_result", "item_code", "检验项目编码", "text", "否", "low", "检验科", "对接项目字典"),
    ("LIS", "lab_result", "result_value", "检验结果值", "text", "是", "high", "检验科", "结合单位解释"),
    ("LIS", "lab_result", "unit", "结果单位", "text", "否", "low", "检验科", "必须与字典一致"),
    ("LIS", "lab_result", "reference_range", "参考区间", "text", "是", "low", "检验科", "缺省时影响判读"),
    ("HDR", "hdr_homepage", "visit_id", "就诊号", "text", "否", "medium", "病案室", "首页主键之一"),
    ("HDR", "hdr_homepage", "primary_diagnosis_code", "主要诊断编码", "text", "否", "medium", "病案室", "ICD-10"),
    ("HDR", "hdr_homepage", "primary_operation_code", "主要手术编码", "text", "是", "medium", "病案室", "ICD-9-CM-3"),
    ("HDR", "hdr_homepage", "length_of_stay", "住院天数", "integer", "否", "low", "病案室", "应与日期差一致"),
    ("HDR", "hdr_homepage", "total_cost", "住院总费用", "decimal", "否", "medium", "财务处", "需与结算一致"),
    ("HDR", "hdr_diagnosis", "diagnosis_code", "诊断编码", "text", "否", "medium", "病案室", "诊断列表"),
    ("HDR", "surgery_anesthesia", "operation_start", "手术开始时间", "datetime", "否", "medium", "手术室", "必须落在住院期间"),
    ("INSURANCE", "billing_settlement", "settlement_id", "结算单号", "text", "否", "medium", "医保办", "结算唯一标识"),
    ("INSURANCE", "billing_settlement", "drg_code", "DRG/DIP 编码", "text", "是", "medium", "医保办", "结算分组结果"),
    ("INSURANCE", "billing_settlement", "total_cost", "结算总费用", "decimal", "否", "medium", "医保办", "与首页、明细核对"),
    ("INSURANCE", "billing_settlement", "insurance_pay", "医保支付金额", "decimal", "否", "medium", "医保办", "金额一致性"),
    ("INSURANCE", "billing_settlement", "self_pay", "个人自付金额", "decimal", "否", "medium", "医保办", "金额一致性"),
    ("INSURANCE", "billing_fee_detail", "settlement_id", "结算单号", "text", "否", "medium", "医保办", "关联结算"),
    ("INSURANCE", "billing_fee_detail", "item_code", "费用项目编码", "text", "否", "low", "财务处", "收费项目字典"),
    ("INSURANCE", "billing_fee_detail", "amount", "明细金额", "decimal", "否", "medium", "财务处", "汇总后应等于总费用"),
]


SYSTEM_META = {
    "HIS": {
        "name": "医院信息系统（HIS）",
        "vendors": "东华医为、卫宁健康、创业慧康等（现场核实）",
        "purpose": "患者主索引、住院/门诊就诊、科室与医师、临床诊断。",
        "tables": "patient_master、visit、outpatient_visit",
        "access": "优先申请只读库账号或视图；无法开库时导出 CSV，按日增量。",
    },
    "EMR": {
        "name": "电子病历系统（EMR）",
        "vendors": "嘉和美康、海泰医疗、东华医为等（现场核实）",
        "purpose": "入院记录、病程记录、病历诊断和临床自由文本。",
        "tables": "progress_note、emr_diagnosis",
        "access": "优先导出结构化诊断与文书元数据；自由文本需单独审批和脱敏。",
    },
    "LIS": {
        "name": "检验信息系统（LIS）",
        "vendors": "瑞美、杏和、智方等（现场核实）",
        "purpose": "检验报告、项目字典、结果值、单位和参考区间。",
        "tables": "lab_result、lab_item_dict",
        "access": "按项目字典导出；必须同时拿到单位与参考区间。",
    },
    "HDR": {
        "name": "病案首页系统",
        "vendors": "医院病案统计系统或 HIM 厂商（现场核实）",
        "purpose": "病案首页、ICD 诊断、手术操作、住院天数、离院方式。",
        "tables": "hdr_homepage、hdr_diagnosis、surgery_anesthesia",
        "access": "按月导出首页明细和诊断/手术子表；确认 ICD 版本。",
    },
    "INSURANCE": {
        "name": "医保结算清单",
        "vendors": "医院医保接口/银海等医保厂商（现场核实）",
        "purpose": "结算清单、DRG/DIP 编码、费用总额、医保支付与费用明细。",
        "tables": "billing_settlement、billing_fee_detail",
        "access": "优先取得结算清单和费用明细；确认跨月补结算与退费口径。",
    },
}


def write_csv(path: Path, columns: list[str], rows: list[dict], encoding: str, delimiter: str = ",") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding=encoding, newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, delimiter=delimiter)
        writer.writeheader()
        writer.writerows(rows)


def write_workbook(path: Path, sheets: list[tuple[str, list[str], list[dict] | list[list]]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    workbook = openpyxl.Workbook()
    for index, (title, columns, rows) in enumerate(sheets):
        sheet = workbook.active if index == 0 else workbook.create_sheet()
        sheet.title = title
        sheet.append(columns)
        for row in rows:
            if isinstance(row, dict):
                sheet.append([row.get(column, "") for column in columns])
            else:
                sheet.append(row)
        for cell in sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="0F766E")
            cell.alignment = Alignment(vertical="center")
        for column_index, column in enumerate(columns, start=1):
            width = max(12, min(32, len(column) * 2 + 6))
            sheet.column_dimensions[get_column_letter(column_index)].width = width
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
    workbook.save(path)


def make_outpatients(visits: list[dict]) -> list[dict]:
    rows = []
    for index, visit in enumerate(visits[:8], start=1):
        rows.append({
            "outpatient_id": f"O{index:05d}",
            "patient_id": visit["patient_id"],
            "visit_date": f"2026-{index % 9 + 1:02d}-{index + 2:02d}",
            "dept_code": visit["dept_code"],
            "dept_name": visit["dept_name"],
            "doctor_name": visit["attending_doctor"],
            "diagnosis_code": visit["diagnosis_code"],
            "diagnosis_name": visit["diagnosis_name"],
            "insurance_type": "城镇职工" if index % 3 else "城乡居民",
        })
    return rows


def make_emr_diagnoses(notes: list[dict]) -> list[dict]:
    rows = []
    for note in notes:
        parts = (note["diagnosis"] or "").split(" ", 1)
        rows.append({
            "note_id": note["note_id"],
            "visit_id": note["visit_id"],
            "patient_id": note["patient_id"],
            "diagnosis_type": "入院诊断" if note["record_type"] == "入院记录" else "病程诊断",
            "diagnosis_code": parts[0] if parts else "",
            "diagnosis_name": parts[1] if len(parts) > 1 else "",
            "diagnosis_time": note["record_time"],
            "doctor_name": note["doctor_name"],
        })
    return rows


def make_lab_dictionary() -> list[dict]:
    return [
        {"item_code": "WBC", "item_name": "白细胞计数", "standard_unit": "10^9/L", "reference_range": "3.5-9.5", "specimen_type": "静脉血", "effective_date": "2026-01-01"},
        {"item_code": "HGB", "item_name": "血红蛋白", "standard_unit": "g/L", "reference_range": "115-150", "specimen_type": "静脉血", "effective_date": "2026-01-01"},
        {"item_code": "CREA", "item_name": "肌酐", "standard_unit": "umol/L", "reference_range": "41-81", "specimen_type": "血清", "effective_date": "2026-01-01"},
        {"item_code": "PLT", "item_name": "血小板计数", "standard_unit": "10^9/L", "reference_range": "125-350", "specimen_type": "静脉血", "effective_date": "2026-01-01"},
    ]


def make_db(tables: dict[str, tuple[list[str], list[dict]]]) -> Path:
    db_path = TARGET / "hospital_five_system.db"
    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(db_path)
    for table, (columns, rows) in tables.items():
        definitions = ", ".join(f'"{column}" TEXT' for column in columns)
        conn.execute(f'CREATE TABLE "{table}" ({definitions})')
        if rows:
            placeholders = ", ".join("?" for _ in columns)
            conn.executemany(
                f'INSERT INTO "{table}" ({", ".join(chr(34) + c + chr(34) for c in columns)}) VALUES ({placeholders})',
                [[row.get(column, "") for column in columns] for row in rows],
            )
    conn.commit()
    conn.close()
    return db_path


def write_system_readmes(file_notes: dict[str, list[str]]) -> None:
    for code, meta in SYSTEM_META.items():
        lines = [
            f"# {meta['name']}",
            "",
            "> 本目录全部为合成数据，不含真实患者信息；厂商名称仅用于接入讨论，需现场核实。",
            "",
            "## 用途",
            "",
            meta["purpose"],
            "",
            "## 常见厂商",
            "",
            meta["vendors"],
            "",
            "## 主要对象",
            "",
            meta["tables"],
            "",
            "## 建议接入方式",
            "",
            meta["access"],
            "",
            "## 数据文件",
            "",
            "| 文件 | 编码/格式 | 说明 |",
            "| --- | --- | --- |",
        ]
        lines.extend(file_notes[code])
        lines.extend([
            "",
            "## 接入注意",
            "",
            "- 先确认字段字典、ICD/收费项目版本和统计口径，再谈全量数据。",
            "- 只申请体检所需字段；姓名、身份证号、电话、住址和病历自由文本单独审批。",
            "- 导出的数据应带导出时间、数据截止时间和抽取条件。",
            "- 真实接入前先用本目录完成字段映射、空值率和规则联调。",
            "",
        ])
        (TARGET / code / "README.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    if TARGET.exists():
        if TARGET.parent != SAMPLE:
            raise RuntimeError(f"拒绝清理非 sample-data 目录：{TARGET}")
        shutil.rmtree(TARGET)
    TARGET.mkdir(parents=True)

    patients = base.make_patients()
    visits = base.make_visits()
    outpatients = make_outpatients(visits)
    notes = base.make_progress_notes()
    emr_diagnoses = make_emr_diagnoses(notes)
    labs = base.make_labs()
    lab_dictionary = make_lab_dictionary()
    hdr_diagnoses = base.make_hdr()
    billing = base.make_billing()
    fees = base.make_fee_details(billing)
    surgery = base.make_surgery()
    homepage = base.make_hdr_homepage(visits, patients, billing, surgery)

    tables: dict[str, tuple[list[str], list[dict]]] = {
        "patient_master": (PATIENT_COLUMNS, patients),
        "visit": (VISIT_COLUMNS, visits),
        "outpatient_visit": (OUTPATIENT_COLUMNS, outpatients),
        "progress_note": (NOTE_COLUMNS, notes),
        "emr_diagnosis": (EMR_DIAGNOSIS_COLUMNS, emr_diagnoses),
        "lab_result": (LAB_COLUMNS, labs),
        "lab_item_dict": (LAB_DICT_COLUMNS, lab_dictionary),
        "hdr_homepage": (HOMEPAGE_COLUMNS, homepage),
        "hdr_diagnosis": (HDR_DIAGNOSIS_COLUMNS, hdr_diagnoses),
        "surgery_anesthesia": (SURGERY_COLUMNS, surgery),
        "billing_settlement": (SETTLEMENT_COLUMNS, billing),
        "billing_fee_detail": (FEE_COLUMNS, fees),
    }

    file_notes: dict[str, list[str]] = {code: [] for code in SYSTEM_META}

    dataset_files = [
        ("HIS", "patient_master.csv", PATIENT_COLUMNS, patients, "utf-8-sig", ",", "患者主索引，UTF-8 with BOM"),
        ("HIS", "visit.csv", VISIT_COLUMNS, visits, "gb18030", ",", "住院就诊，GBK/GB18030"),
        ("HIS", "outpatient_visit.csv", OUTPATIENT_COLUMNS, outpatients, "utf-8", ",", "门诊就诊，UTF-8"),
        ("EMR", "progress_note.csv", NOTE_COLUMNS, notes, "utf-8-sig", ",", "病程记录，UTF-8 with BOM"),
        ("EMR", "emr_diagnosis.csv", EMR_DIAGNOSIS_COLUMNS, emr_diagnoses, "gb18030", ",", "病历诊断，GBK/GB18030"),
        ("LIS", "lab_result.csv", LAB_COLUMNS, labs, "utf-8-sig", ",", "检验结果，UTF-8 with BOM"),
        ("LIS", "lab_item_dict.csv", LAB_DICT_COLUMNS, lab_dictionary, "utf-8", ",", "检验项目字典，UTF-8"),
        ("HDR", "hdr_homepage.csv", HOMEPAGE_COLUMNS, homepage, "utf-8-sig", ",", "病案首页，UTF-8 with BOM"),
        ("HDR", "hdr_diagnosis.csv", HDR_DIAGNOSIS_COLUMNS, hdr_diagnoses, "gb18030", ",", "首页诊断，GBK/GB18030"),
        ("HDR", "surgery_anesthesia.csv", SURGERY_COLUMNS, surgery, "utf-8", ",", "手术麻醉，UTF-8"),
        ("INSURANCE", "billing_settlement.csv", SETTLEMENT_COLUMNS, billing, "gb18030", ";", "医保结算，GBK 分号分隔"),
        ("INSURANCE", "billing_fee_detail.csv", FEE_COLUMNS, fees, "utf-8-sig", ",", "费用明细，UTF-8 with BOM"),
    ]

    for system, filename, columns, rows, encoding, delimiter, note in dataset_files:
        path = TARGET / system / "data" / filename
        write_csv(path, columns, rows, encoding, delimiter)
        label = "GBK/GB18030" if encoding == "gb18030" else ("UTF-8 BOM" if encoding == "utf-8-sig" else "UTF-8")
        if delimiter != ",":
            label += "，分号分隔"
        file_notes[system].append(f"| `data/{filename}` | {label} | {note}，{len(rows)} 行 |")

    write_workbook(
        TARGET / "HDR" / "data" / "病案首页导出.xlsx",
        [
            ("首页", HOMEPAGE_COLUMNS, homepage),
            ("诊断", HDR_DIAGNOSIS_COLUMNS, hdr_diagnoses),
            ("手术", SURGERY_COLUMNS, surgery),
        ],
    )
    file_notes["HDR"].append("| `data/病案首页导出.xlsx` | Excel，多 Sheet | 首页/诊断/手术三个 Sheet |")

    survey_rows = [
        {
            "系统": meta["name"],
            "常见厂商（现场核实）": meta["vendors"],
            "版本": "待确认",
            "建议接入方式": meta["access"],
            "目标对象": meta["tables"],
            "业务审批人": "信息中心/医务处/病案室/医保办",
            "字段责任人": "待现场确认",
            "脱敏要求": "姓名、证件号、电话、住址、病历文本单独审批",
            "备注": "先提供字段字典和 20 行脱敏样例",
        }
        for meta in SYSTEM_META.values()
    ]
    owner_rows = [
        ["HIS", "patient_master", "患者主索引", "信息中心", "数据管理员", "待确认", "未开始", "确认 EMPI 口径"],
        ["HIS", "visit", "住院就诊", "医务处", "统计员", "待确认", "未开始", "确认在院与出院口径"],
        ["EMR", "progress_note", "病程记录", "病案室", "病历质控", "待确认", "未开始", "自由文本单独授权"],
        ["LIS", "lab_result", "检验结果", "检验科", "检验信息管理员", "待确认", "未开始", "确认项目单位字典"],
        ["HDR", "hdr_homepage", "病案首页", "病案室", "编码员", "待确认", "未开始", "确认 ICD 版本"],
        ["INSURANCE", "billing_settlement", "医保结算", "医保办", "结算管理员", "待确认", "未开始", "确认 DRG/DIP 口径"],
    ]
    approval_rows = [
        ["数据出域", "是否允许脱敏后离开生产网", "信息中心", "待确认", "未开始", "明确存放位置和销毁方式"],
        ["最小必要", "仅提供体检规则需要的字段", "业务部门", "待确认", "未开始", "不允许整库复制"],
        ["直接标识符", "姓名/证件号/电话/住址", "信息中心", "待确认", "未开始", "优先不取；必要时不可逆脱敏"],
        ["病历文本", "主诉/现病史/病程记录", "病案室", "待确认", "未开始", "单独审批，禁止外部模型"],
        ["导出留痕", "导出人、时间、条件、行数", "信息中心", "待确认", "未开始", "随数据包提供导出说明"],
        ["销毁", "项目结束后的数据销毁", "信息中心", "待确认", "未开始", "提供销毁记录"],
    ]
    write_workbook(
        TARGET / "docs" / "医院数据接入勘察表.xlsx",
        [
            ("系统接入", list(survey_rows[0]), survey_rows),
            ("字段责任人", ["系统", "对象", "业务名称", "责任部门", "责任人角色", "联系方式", "确认状态", "备注"], owner_rows),
            ("审批与脱敏", ["事项", "要求", "责任部门", "证据", "状态", "备注"], approval_rows),
        ],
    )

    expected_issues = [
        {"id": "duplicate_patient", "system": "HIS", "evidence_file": "HIS/data/patient_master.csv", "record_key": "P0001/P0002", "field": "id_card", "expected_rule_id": "GEN-002", "expected_rule": "业务唯一键唯一", "description": "两个患者主索引共享同一身份证号"},
        {"id": "missing_discharge_date", "system": "HIS", "evidence_file": "HIS/data/visit.csv", "record_key": "V00003", "field": "discharge_date", "expected_rule_id": "GEN-004", "expected_rule": "核心日期非空", "description": "出院日期为空"},
        {"id": "invalid_date_order", "system": "HIS", "evidence_file": "HIS/data/visit.csv", "record_key": "V00002", "field": "admit_date,discharge_date", "expected_rule_id": "GEN-005", "expected_rule": "日期逻辑", "description": "出院日期早于入院日期"},
        {"id": "missing_primary_diagnosis", "system": "HDR", "evidence_file": "HDR/data/hdr_diagnosis.csv", "record_key": "V00003/V00008/V00014", "field": "diagnosis_code", "expected_rule_id": "HDR-001", "expected_rule": "主要诊断编码缺失", "description": "主要诊断编码为空"},
        {"id": "invalid_icd", "system": "HDR", "evidence_file": "HDR/data/hdr_diagnosis.csv", "record_key": "V00005", "field": "diagnosis_code", "expected_rule_id": "HDR-002", "expected_rule": "主要诊断编码格式/字典异常", "description": "C34 编码过短"},
        {"id": "unit_inconsistent", "system": "LIS", "evidence_file": "LIS/data/lab_result.csv", "record_key": "WBC/HGB/CREA", "field": "unit", "expected_rule_id": "GEN-011", "expected_rule": "单位一致性", "description": "同项目同时出现两套单位"},
        {"id": "drg_missing", "system": "INSURANCE", "evidence_file": "INSURANCE/data/billing_settlement.csv", "record_key": "S00004/S00011", "field": "drg_code", "expected_rule_id": "HDR-007", "expected_rule": "DRG/DIP 编码缺失", "description": "结算清单缺少 DRG/DIP 编码"},
        {"id": "billing_total_detail_mismatch", "system": "INSURANCE", "evidence_file": "INSURANCE/data/billing_settlement.csv + billing_fee_detail.csv", "record_key": "S00003/S00009", "field": "total_cost,amount", "expected_rule_id": "GEN-017", "expected_rule": "费用总额 vs 明细", "description": "总费用与费用明细汇总不一致"},
        {"id": "insurance_pay_mismatch", "system": "INSURANCE", "evidence_file": "INSURANCE/data/billing_settlement.csv", "record_key": "S00011", "field": "total_cost,insurance_pay,self_pay", "expected_rule_id": "HDR-006", "expected_rule": "医保支付+个人自付≠总费用", "description": "医保支付加个人自付不等于总费用"},
        {"id": "homepage_missing_operation", "system": "HDR", "evidence_file": "HDR/data/hdr_homepage.csv + surgery_anesthesia.csv", "record_key": "V00006", "field": "primary_operation_code", "expected_rule_id": "HDR-003", "expected_rule": "主要手术编码缺失", "description": "有手术记录但首页主要手术编码为空"},
        {"id": "homepage_dates", "system": "HDR", "evidence_file": "HDR/data/hdr_homepage.csv + HIS/data/visit.csv", "record_key": "V00002", "field": "admit_date,discharge_date", "expected_rule_id": "HDR-004", "expected_rule": "入院/出院日期与 HIS 不一致", "description": "首页日期与 HIS 住院日期不一致"},
        {"id": "homepage_los", "system": "HDR", "evidence_file": "HDR/data/hdr_homepage.csv", "record_key": "V00003", "field": "length_of_stay", "expected_rule_id": "HDR-005", "expected_rule": "住院天数与日期差不一致", "description": "住院天数与日期差计算值不一致"},
        {"id": "homepage_diagnosis_mismatch", "system": "HDR", "evidence_file": "HDR/data/hdr_homepage.csv + INSURANCE/data/billing_settlement.csv", "record_key": "V00008", "field": "primary_diagnosis_code,diagnosis_code", "expected_rule_id": "HDR-008", "expected_rule": "首页与结算清单主要诊断不一致", "description": "首页与结算清单主要诊断不同"},
        {"id": "homepage_cost_mismatch", "system": "HDR", "evidence_file": "HDR/data/hdr_homepage.csv + INSURANCE/data/billing_settlement.csv", "record_key": "V00007", "field": "total_cost", "expected_rule_id": "HDR-009", "expected_rule": "首页与结算清单总费用不一致", "description": "首页总费用与结算清单不一致"},
        {"id": "surgery_outside_stay", "system": "HDR", "evidence_file": "HDR/data/surgery_anesthesia.csv + HIS/data/visit.csv", "record_key": "V00012", "field": "operation_start", "expected_rule_id": "HDR-010", "expected_rule": "手术日期不在住院期间", "description": "手术日期不在住院期间"},
        {"id": "age_mismatch", "system": "HDR", "evidence_file": "HDR/data/hdr_homepage.csv + HIS/data/patient_master.csv", "record_key": "V00010", "field": "age,birth_date", "expected_rule_id": "HDR-011", "expected_rule": "年龄与出生日期不一致", "description": "首页年龄比出生日期计算值大 10 岁"},
        {"id": "discharge_mismatch", "system": "HDR", "evidence_file": "HDR/data/hdr_homepage.csv", "record_key": "V00001", "field": "discharge_disposition,death_flag", "expected_rule_id": "HDR-012", "expected_rule": "离院方式与死亡/转院记录不一致", "description": "离院方式为死亡但死亡标记为否"},
    ]

    write_system_readmes(file_notes)

    sftp_files = [
        ("HIS", "patient_master.csv", PATIENT_COLUMNS, patients, "utf-8-sig", ","),
        ("HIS", "visit.csv", VISIT_COLUMNS, visits, "gb18030", ","),
        ("EMR", "progress_note.csv", NOTE_COLUMNS, notes, "utf-8-sig", ","),
        ("LIS", "lab_result.csv", LAB_COLUMNS, labs, "utf-8-sig", ","),
        ("HDR", "hdr_homepage.csv", HOMEPAGE_COLUMNS, homepage, "utf-8-sig", ","),
        ("INSURANCE", "billing_settlement.csv", SETTLEMENT_COLUMNS, billing, "gb18030", ";"),
    ]
    for system, filename, columns, rows, encoding, delimiter in sftp_files:
        write_csv(TARGET / "sftp" / system / "2026-11" / filename, columns, rows, encoding, delimiter)

    db_path = make_db(tables)
    validation_sql = """-- 五系统仿真包预置问题验证。可对 hospital_five_system.db 执行。
SELECT id_card, COUNT(*) AS n FROM patient_master GROUP BY id_card HAVING n > 1;
SELECT visit_id FROM visit WHERE discharge_date = '';
SELECT visit_id FROM visit WHERE discharge_date <> '' AND discharge_date < admit_date;
SELECT visit_id FROM hdr_diagnosis WHERE diagnosis_type = '主要诊断' AND diagnosis_code = '';
SELECT visit_id FROM hdr_diagnosis WHERE diagnosis_code <> '' AND length(diagnosis_code) < 4;
SELECT item_code, COUNT(DISTINCT unit) AS units FROM lab_result GROUP BY item_code HAVING units > 1;
SELECT settlement_id FROM billing_settlement WHERE drg_code = '';
SELECT s.settlement_id, s.total_cost, SUM(f.amount) AS detail_total
FROM billing_settlement s JOIN billing_fee_detail f ON f.settlement_id = s.settlement_id
GROUP BY s.settlement_id HAVING ABS(s.total_cost - SUM(f.amount)) > 0.01;
SELECT settlement_id FROM billing_settlement WHERE ABS(total_cost - insurance_pay - self_pay) > 0.01;
SELECT h.visit_id FROM hdr_homepage h JOIN surgery_anesthesia o ON o.visit_id = h.visit_id
WHERE h.primary_operation_code = '';
SELECT h.visit_id FROM hdr_homepage h JOIN visit v ON v.visit_id = h.visit_id
WHERE h.admit_date <> v.admit_date OR h.discharge_date <> v.discharge_date;
SELECT visit_id FROM hdr_homepage
WHERE ABS(length_of_stay - (julianday(discharge_date) - julianday(admit_date) + 1)) > 0.01;
SELECT h.visit_id FROM hdr_homepage h JOIN billing_settlement s ON s.visit_id = h.visit_id
WHERE h.primary_diagnosis_code <> s.diagnosis_code;
SELECT h.visit_id FROM hdr_homepage h JOIN billing_settlement s ON s.visit_id = h.visit_id
WHERE ABS(h.total_cost - s.total_cost) > 0.01;
SELECT o.visit_id FROM surgery_anesthesia o JOIN visit v ON v.visit_id = o.visit_id
WHERE o.operation_start <> '' AND (o.operation_start < v.admit_date OR o.operation_start > v.discharge_date || ' 23:59:59');
SELECT h.visit_id FROM hdr_homepage h JOIN patient_master p ON p.patient_id = h.patient_id
WHERE ABS(h.age - (CAST(substr(h.admit_date, 1, 4) AS INTEGER) - CAST(substr(p.birth_date, 1, 4) AS INTEGER))) > 1;
SELECT visit_id FROM hdr_homepage WHERE discharge_disposition = '死亡' AND death_flag <> '是';
"""
    (TARGET / "validation_queries.sql").write_text(validation_sql, encoding="utf-8")

    sftp_readme = """# 模拟 SFTP 目录

真实医院 SFTP 常见结构：

```text
/interface/his/out/20261101/patient_master.csv
/interface/emr/out/20261101/progress_note.csv
/interface/lis/out/20261101/lab_result.csv
/interface/hdr/out/20261101/hdr_homepage.csv
/interface/insurance/out/20261101/billing_settlement.csv
```

本目录中的 `sftp/{系统}/2026-11/` 用于模拟按系统和月份分目录的导出方式。

## 真实接入注意

- 确认 SFTP 主机、端口、账号、密钥/密码、白名单和登录时段。
- 确认目录是“院方推送”还是“我们拉取”，以及失败重试和文件锁约定。
- 确认文件命名规则、到达时间、增量/全量、控制文件和 `.done` 标记。
- 同一文件可能被重复推送；必须按业务键去重，不能按文件名判断新数据。
- 不要在 SFTP 上直接打开正在写入的文件；先看 `.done` 或临时后缀。
- 账号只授予目标目录只读权限；禁止使用个人账号。
"""
    (TARGET / "sftp" / "README.md").write_text(sftp_readme, encoding="utf-8")

    one_page = """# 向医院要什么数据：一页清单

> 目标不是“把医院数据库搬出来”，而是用最小必要数据完成一次数据治理体检。

## 先要这 7 类

1. 患者主索引：患者 ID、EMPI、出生日期、性别、证件号（可脱敏）。
2. 就诊记录：就诊号、患者 ID、入院/出院日期、科室、主要诊断。
3. 病历诊断：就诊号、诊断编码、诊断名称、诊断类型。
4. 检验结果：报告号、项目编码、结果值、单位、参考区间。
5. 病案首页：就诊号、入院/出院日期、住院天数、主要诊断、主要手术、总费用、离院方式。
6. 医保结算：结算号、就诊号、DRG/DIP、总费用、医保支付、个人自付。
7. 费用明细：结算号、项目编码、金额。

## 先问这 5 个问题

- 数据截止到哪一天？是导出时点快照还是按月增量？
- 字段字典、ICD 版本、收费项目版本在哪里？
- 患者主索引以哪个系统为准？HIS 患者 ID 和 EMPI 如何对应？
- 病案首页、HIS、医保结算的日期和金额口径是否一致？
- 姓名、证件号、电话、住址、病历文本能否不导出，或只提供不可逆脱敏值？

## 导出格式

- 优先 CSV/Excel；字段名用英文或中文都可以，但必须有表头。
- 同时接受 UTF-8、UTF-8 BOM、GBK；CSV 逗号或分号分隔。
- 每个文件附：导出时间、数据截止时间、抽取条件、行数、字段说明。
- 能开只读库时优先只读库；不能开库时用 SFTP 定期导出。

## 第一轮不要要

- 不要整库、不要影像、不要全部病历原文。
- 不要生产库写权限，不要共享个人账号。
- 不要在没有字段字典和脱敏方案前传真实数据。

## 我们交付什么

- 数据接入勘察表（系统、厂商、审批人、字段责任人、脱敏要求）。
- 字段映射和资产目录。
- 规则扫描问题清单与证据位置。
- 3 页执行报告 + 完整附录。
"""
    (TARGET / "docs" / "向医院要什么数据.md").write_text(one_page, encoding="utf-8")

    readme = """# 医院五系统数据治理仿真包

> 全部为合成数据，不含真实患者信息。厂商名称仅用于接入讨论，需现场核实。

## 目录

```text
five-systems/
  HIS/                患者主索引、住院/门诊就诊
  EMR/                病程记录、病历诊断
  LIS/                检验结果、项目字典
  HDR/                病案首页、诊断、手术麻醉、多 Sheet Excel
  INSURANCE/          医保结算、费用明细
  sftp/               模拟按系统/月份分目录的 SFTP 导出
  docs/               接入勘察表、向医院要什么数据
  manifest.json       文件、表、编码、预置问题清单
  validation_queries.sql
  hospital_five_system.db
```

## 覆盖的数据形态

- UTF-8、UTF-8 with BOM、GBK/GB18030；
- 逗号分隔、分号分隔；
- 单文件 CSV、目录、多 Sheet Excel；
- SQLite 只读库；
- 模拟 SFTP 目录。

## 预置问题

`manifest.json` 的 `expected_issues` 列出了 17 个可控问题，包含证据文件、记录键、字段和期望规则 ID。运行 `validation_queries.sql` 可得到标准答案。

## 建议验证顺序

1. 把 `five-systems/HIS/data`、`EMR/data` 等分别登记为目录数据源，确认预览和字段脱敏。
2. 把 `hospital_five_system.db` 登记为 SQLite 数据源，确认 12 张表。
3. 对确认后的资产执行扫描，比较命中规则和 `expected_issues`。
4. 用 `docs/医院数据接入勘察表.xlsx` 和 `docs/向医院要什么数据.md` 做客户沟通。

## 重要限制

- 表结构是常见业务对象的示意，不代表任何厂商真实库表。
- 不包含 HL7/FHIR/DICOM、影像、PDF 报告和真实病历原文。
- 不能替代医院现场的字段字典核对、审批和 POC。
"""
    (TARGET / "README.md").write_text(readme, encoding="utf-8")

    manifest = {
        "project": "医院五系统数据治理仿真包",
        "version": "1.0.0",
        "disclaimer": "全部为合成数据，不含真实患者信息。厂商名称仅用于接入讨论，需现场核实。",
        "database": db_path.name,
        "systems": {
            code: {
                "name": meta["name"],
                "directory": code,
                "common_vendors": meta["vendors"],
                "tables": meta["tables"].split("、"),
                "readme": f"{code}/README.md",
                "field_dictionary": f"{code}/field_dictionary.csv",
            }
            for code, meta in SYSTEM_META.items()
        },
        "files": [
            {
                "system": system,
                "path": f"{system}/data/{filename}",
                "rows": len(rows),
                "encoding": "gb18030" if encoding == "gb18030" else ("utf-8-sig" if encoding == "utf-8-sig" else "utf-8"),
                "delimiter": delimiter,
            }
            for system, filename, _, rows, encoding, delimiter, _ in dataset_files
        ] + [{
            "system": "HDR",
            "path": "HDR/data/病案首页导出.xlsx",
            "rows": len(homepage),
            "encoding": "excel",
            "sheets": ["首页", "诊断", "手术"],
        }],
        "sftp": {
            "directory": "sftp",
            "layout": "sftp/{system}/2026-11/{filename}",
            "note": "模拟医院按系统、月份推送导出文件；真实接入需确认账号、目录、文件锁和重试约定。",
        },
        "documents": {
            "intake_workbook": "docs/医院数据接入勘察表.xlsx",
            "one_page": "docs/向医院要什么数据.md",
            "validation_queries": "validation_queries.sql",
        },
        "injected_issues": expected_issues,
    }
    (TARGET / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    field_header = ["system", "table", "field", "business_name", "data_type", "nullable", "sensitivity", "owner", "note"]
    for system in SYSTEM_META:
        rows = [
            dict(zip(field_header, row))
            for row in FIELD_ROWS
            if row[0] == system
        ]
        write_csv(TARGET / system / "field_dictionary.csv", field_header, rows, "utf-8-sig")

    print(f"created {TARGET}")
    print(f"tables={len(tables)} issues={len(expected_issues)} files={len(manifest['files'])}")
    print(f"database={db_path}")


if __name__ == "__main__":
    main()
