import csv
import json
import os
import random
import sqlite3
from datetime import date
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2] / "sample-data"
CSV_DIR = ROOT / "csv"
random.seed(42)


def write_csv(name, columns, rows):
    path = CSV_DIR / name
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows):>3} rows  {path}")


def make_patients():
    names = [
        "张伟", "张玮", "李娜", "王强", "刘洋", "陈静", "杨帆", "赵敏", "黄磊", "周婷",
        "吴昊", "徐丽", "孙浩", "马雪", "朱琳", "胡军", "郭敏", "何平", "高洁", "林峰",
    ]
    rows = []
    for index, name in enumerate(names, start=1):
        patient_id = f"P{index:04d}"
        id_card = f"110105198{index % 10}0101{index:04d}X"
        phone = f"138{index:04d}6621"
        if index == 2:
            id_card = "11010519880101482X"
        if index == 3:
            phone = ""
        if index == 4:
            id_card = "11010519850101"
        if index == 5:
            id_card = ""
        rows.append(
            {
                "patient_id": patient_id,
                "empi_id": f"E{index:04d}",
                "name": name,
                "id_card": id_card,
                "phone": phone,
                "gender": "女" if index % 2 == 0 else "男",
                "birth_date": f"19{60 + index % 30}-0{index % 9 + 1}-1{index % 9}",
                "address": f"北京市海淀区示例路 {index} 号",
                "created_at": f"2026-{index % 9 + 1:02d}-{index % 20 + 1:02d} 09:00:00",
                "updated_at": f"2026-11-{index % 20 + 1:02d} 10:30:00",
            }
        )
    # 同一身份证号、两个患者 ID：患者主索引重复
    rows[1]["id_card"] = rows[0]["id_card"]
    rows[1]["phone"] = rows[0]["phone"]
    return rows


def make_visits():
    depts = [("0301", "呼吸内科"), ("0302", "心血管内科"), ("0303", "消化内科"), ("0304", "神经内科")]
    diagnoses = [
        ("J18.900", "肺炎，未特指"),
        ("I10.x00", "原发性高血压"),
        ("K29.500", "慢性胃炎"),
        ("I63.900", "脑梗死，未特指"),
        ("E11.900", "2型糖尿病，未特指"),
    ]
    rows = []
    for index in range(1, 26):
        patient_id = f"P{(index - 1) % 20 + 1:04d}"
        dept_code, dept_name = depts[index % len(depts)]
        diagnosis_code, diagnosis_name = diagnoses[index % len(diagnoses)]
        admit = f"2026-{index % 9 + 1:02d}-{index % 20 + 1:02d}"
        discharge = f"2026-{index % 9 + 1:02d}-{min(28, index % 20 + 6):02d}"
        if index == 2:
            discharge = "2026-11-01"  # 出院早于入院
            admit = "2026-11-03"
        if index == 3:
            discharge = ""
        if index == 4:
            diagnosis_code = ""
            diagnosis_name = ""
        rows.append(
            {
                "visit_id": f"V{index:05d}",
                "patient_id": patient_id,
                "visit_type": "住院" if index % 3 else "门诊",
                "admit_date": admit,
                "discharge_date": discharge,
                "dept_code": dept_code,
                "dept_name": dept_name,
                "attending_doctor": f"医生{index % 8 + 1}",
                "diagnosis_code": diagnosis_code,
                "diagnosis_name": diagnosis_name,
            }
        )
    return rows


def make_progress_notes():
    texts = [
        ("反复胸闷 3 天", "患者 3 天前无明显诱因出现胸闷，休息后缓解。否认高血压、糖尿病病史。", "否认高血压、糖尿病。父亲死于肺癌。", "双肺呼吸音清，未闻及干湿啰音。", "J18.900 肺炎", "给予抗感染、对症支持治疗。"),
        ("发现肺部结节 1 月", "患者 1 月前体检发现右肺上叶结节，无咳嗽、咯血。", "既往体健，否认吸烟史。", "右下肺呼吸音略低。", "C34.900 肺恶性肿瘤", "完善胸部 CT，择期手术。"),
        ("突发胸痛 3 小时", "患者 3 小时前突发胸痛，向左肩放射，伴大汗。", "高血压病史 10 年，规律服药。", "心率 96 次/分，血压 150/90 mmHg。", "I21.900 急性心肌梗死", "急诊 PCI，术后抗血小板治疗。"),
    ]
    rows = []
    for index in range(1, 16):
        chief, present, past, exam, diagnosis, treatment = texts[index % len(texts)]
        rows.append(
            {
                "note_id": f"N{index:05d}",
                "visit_id": f"V{index:05d}",
                "patient_id": f"P{(index - 1) % 20 + 1:04d}",
                "record_time": f"2026-{index % 9 + 1:02d}-{index % 20 + 1:02d} 10:{index % 60:02d}:00",
                "record_type": "病程记录" if index % 2 else "入院记录",
                "chief_complaint": chief,
                "present_illness": present,
                "past_history": past,
                "physical_exam": exam,
                "diagnosis": diagnosis,
                "treatment": treatment,
                "doctor_name": f"医生{index % 8 + 1}",
                "dept_name": "呼吸内科" if index % 3 else "心血管内科",
            }
        )
    return rows


def make_labs():
    items = [
        ("WBC", "白细胞计数", "10^9/L", "3.5-9.5"),
        ("WBC", "白细胞计数", "/uL", "3500-9500"),
        ("HGB", "血红蛋白", "g/L", "115-150"),
        ("HGB", "血红蛋白", "g/dL", "11.5-15.0"),
        ("CREA", "肌酐", "umol/L", "41-81"),
        ("CREA", "肌酐", "mg/dL", "0.5-1.1"),
        ("PLT", "血小板计数", "10^9/L", "125-350"),
    ]
    rows = []
    for index in range(1, 31):
        code, name, unit, ref = items[index % len(items)]
        if index in (4, 9, 17):
            ref = ""
        value = {
            "WBC": f"{random.uniform(3.2, 12.5):.2f}" if unit == "10^9/L" else f"{random.randint(3200, 12500)}",
            "HGB": f"{random.uniform(95, 165):.0f}" if unit == "g/L" else f"{random.uniform(9.5, 16.5):.1f}",
            "CREA": f"{random.uniform(40, 130):.0f}" if unit == "umol/L" else f"{random.uniform(0.4, 1.5):.2f}",
            "PLT": f"{random.uniform(80, 380):.0f}",
        }[code]
        rows.append(
            {
                "report_id": f"L{index:06d}",
                "patient_id": f"P{(index - 1) % 20 + 1:04d}",
                "visit_id": f"V{index:05d}",
                "item_code": code,
                "item_name": name,
                "result_value": value,
                "unit": unit,
                "reference_range": ref,
                "report_time": f"2026-{index % 9 + 1:02d}-{index % 20 + 1:02d} 08:{index % 60:02d}:00",
            }
        )
    return rows


def make_hdr():
    rows = []
    for index in range(1, 21):
        code = "J18.900"
        name = "肺炎，未特指"
        if index in (3, 8, 14):
            code = ""
            name = ""
        if index == 5:
            code = "C34"
            name = "肺恶性肿瘤"
        if index % 4 == 0:
            code = "E11.900"
            name = "2型糖尿病，未特指"
        rows.append(
            {
                "patient_id": f"P{index:04d}",
                "visit_id": f"V{index:05d}",
                "diagnosis_type": "主要诊断" if index % 3 else "其他诊断",
                "diagnosis_code": code,
                "diagnosis_name": name,
                "admit_condition": "有" if index % 2 else "无",
                "diagnosis_order": 1 if index % 3 else 2,
                "doctor_name": f"医生{index % 8 + 1}",
            }
        )
    return rows


def make_billing():
    rows = []
    diagnoses = ["J18.900", "I10.x00", "K29.500", "I63.900", "E11.900"]
    for index in range(1, 16):
        total = round(random.uniform(8000, 45000), 2)
        insurance_pay = round(total * 0.65, 2)
        self_pay = round(total * 0.35, 2)
        diagnosis_code = diagnoses[index % len(diagnoses)]
        if index == 8:
            diagnosis_code = "K29.500"
        if index == 11:
            self_pay = round(self_pay - 100, 2)
        rows.append(
            {
                "settlement_id": f"S{index:05d}",
                "patient_id": f"P{index:04d}",
                "visit_id": f"V{index:05d}",
                "drg_code": "" if index in (4, 11) else f"MA{index % 9 + 1:02d}006",
                "total_cost": total,
                "insurance_pay": insurance_pay,
                "self_pay": self_pay,
                "diagnosis_code": diagnosis_code,
                "admit_date": f"2026-{index % 9 + 1:02d}-{index:02d}",
                "discharge_date": f"2026-{index % 9 + 1:02d}-{index + 5:02d}",
            }
        )
    return rows


def make_fee_details(settlements):
    rows = []
    for settlement in settlements:
        total = float(settlement["total_cost"])
        parts = [round(total * 0.42, 2), round(total * 0.33, 2), round(total * 0.25, 2)]
        if settlement["settlement_id"] in ("S00003", "S00009"):
            parts[0] = round(parts[0] + 88.8, 2)  # 明细汇总与总费用不一致
        for item_index, amount in enumerate(parts, start=1):
            rows.append(
                {
                    "settlement_id": settlement["settlement_id"],
                    "item_code": f"F{item_index:03d}",
                    "item_name": ["床位费", "检查费", "药品费"][item_index - 1],
                    "amount": amount,
                }
            )
    return rows


def make_path():
    rows = []
    for index in range(1, 13):
        tnm = "pT1cN0M0"
        if index in (3, 7, 11):
            tnm = ""
        rows.append(
            {
                "report_id": f"PA{index:05d}",
                "patient_id": f"P{index:04d}",
                "visit_id": f"V{index:05d}",
                "specimen": "右肺上叶",
                "pathology_type": "浸润性腺癌" if index % 2 else "鳞状细胞癌",
                "tumor_size": f"{random.uniform(0.8, 4.5):.1f} cm",
                "tnm": tnm,
                "ihc": "CK7(+), TTF-1(+), NapsinA(+)",
                "report_text": "镜下见异型细胞浸润，未见淋巴结转移。" if index in (3, 7) else "镜下见异型细胞浸润，淋巴结 0/12 阳性。",
                "report_time": f"2026-{index % 9 + 1:02d}-{index + 2:02d} 15:30:00",
            }
        )
    return rows


def make_followup():
    rows = []
    for index in range(1, 16):
        planned = f"2026-{index % 9 + 1:02d}-{index + 3:02d}"
        actual = planned
        status = "完成"
        lost = ""
        if index in (2, 5, 8, 12):
            actual = ""
            status = "失访" if index in (2, 8) else "进行中"
            lost = "电话无法联系" if status == "失访" else ""
        rows.append(
            {
                "followup_id": f"F{index:05d}",
                "patient_id": f"P{index:04d}",
                "planned_date": planned,
                "followup_date": actual,
                "ecog": random.choice(["0", "1", "2", ""]),
                "recurrence": random.choice(["无", "局部复发", "远处转移", ""]),
                "treatment": random.choice(["继续原方案", "更换方案", "观察", ""]),
                "image_result": random.choice(["未见复发", "结节增大", "新发病灶", ""]),
                "followup_status": status,
                "lost_reason": lost,
            }
        )
    return rows


def make_surgery():
    rows = []
    for index in range(1, 13):
        start = f"2026-{index % 9 + 1:02d}-{index + 1:02d} 09:00:00"
        end = f"2026-{index % 9 + 1:02d}-{index + 1:02d} 11:30:00"
        if index in (2, 6):
            start = ""
        if index == 9:
            end = "2026-01-01 08:00:00"
        if index == 12:
            start = "2026-05-01 09:00:00"
            end = "2026-05-01 11:00:00"
        rows.append(
            {
                "surgery_id": f"OP{index:05d}",
                "patient_id": f"P{index:04d}",
                "visit_id": f"V{index:05d}",
                "operation_code": "32.4100",
                "operation_name": "胸腔镜下肺叶切除术",
                "operation_start": start,
                "operation_end": end,
                "anesthesia_type": "全身麻醉",
                "asa_score": "II",
                "surgeon": f"医生{index % 8 + 1}",
            }
        )
    return rows


def _age_at(birth: str, at: str) -> int | None:
    try:
        born = date.fromisoformat(birth)
        today = date.fromisoformat(at[:10])
    except (TypeError, ValueError):
        return None
    return today.year - born.year - ((today.month, today.day) < (born.month, born.day))


def make_hdr_homepage(visits, patients, settlements, surgery):
    birth_by_patient = {item["patient_id"]: item["birth_date"] for item in patients}
    settlement_by_visit = {item["visit_id"]: item for item in settlements}
    surgery_by_visit = {item["visit_id"]: item for item in surgery}
    rows = []
    for visit in visits[:15]:
        visit_id = visit["visit_id"]
        admit = visit["admit_date"]
        discharge = visit["discharge_date"]
        length_of_stay = ""
        try:
            length_of_stay = (date.fromisoformat(discharge) - date.fromisoformat(admit)).days + 1
        except ValueError:
            pass
        age = _age_at(birth_by_patient.get(visit["patient_id"], ""), admit)
        settlement = settlement_by_visit.get(visit_id, {})
        operation = surgery_by_visit.get(visit_id, {})
        total_cost = settlement.get("total_cost", "")
        disposition = "医嘱离院"
        if visit_id == "V00002":
            admit = "2026-11-04"
            discharge = "2026-11-05"
            disposition = "转院"
            length_of_stay = 2
        if visit_id == "V00001":
            disposition = "死亡"
        if visit_id == "V00003":
            discharge = "2026-04-08"
            length_of_stay = 3
        if visit_id == "V00007" and total_cost != "":
            total_cost = round(float(total_cost) + 100, 2)
        if visit_id == "V00010" and age is not None:
            age = age + 10
        rows.append(
            {
                "visit_id": visit_id,
                "patient_id": visit["patient_id"],
                "admit_date": admit,
                "discharge_date": discharge,
                "length_of_stay": length_of_stay,
                "age": age if age is not None else "",
                "primary_diagnosis_code": visit["diagnosis_code"],
                "primary_operation_code": "" if visit_id == "V00006" else operation.get("operation_code", ""),
                "total_cost": total_cost,
                "discharge_disposition": disposition,
                "death_flag": "否",
                "transfer_flag": "否",
            }
        )
    return rows


def make_drugs():
    rows = []
    for index in range(1, 16):
        brand = index % 2 == 0
        rows.append(
            {
                "order_id": f"O{index:05d}",
                "patient_id": f"P{index:04d}",
                "visit_id": f"V{index:05d}",
                "drug_code": f"D{index % 5 + 1:03d}",
                "drug_name": "立普妥" if brand else "阿托伐他汀钙片",
                "generic_name": "阿托伐他汀钙片",
                "dose": "20" if brand else "0.02",
                "dose_unit": "mg" if brand else "g",
                "route": "口服",
                "start_time": f"2026-{index % 9 + 1:02d}-{index + 1:02d} 08:00:00",
            }
        )
    return rows


SCHEMA = """
CREATE TABLE patient_master (
  patient_id TEXT PRIMARY KEY, empi_id TEXT, name TEXT, id_card TEXT, phone TEXT,
  gender TEXT, birth_date TEXT, address TEXT, created_at TEXT, updated_at TEXT
);
CREATE TABLE visit (
  visit_id TEXT PRIMARY KEY, patient_id TEXT, visit_type TEXT, admit_date TEXT,
  discharge_date TEXT, dept_code TEXT, dept_name TEXT, attending_doctor TEXT,
  diagnosis_code TEXT, diagnosis_name TEXT
);
CREATE TABLE progress_note (
  note_id TEXT PRIMARY KEY, visit_id TEXT, patient_id TEXT, record_time TEXT,
  record_type TEXT, chief_complaint TEXT, present_illness TEXT, past_history TEXT,
  physical_exam TEXT, diagnosis TEXT, treatment TEXT, doctor_name TEXT, dept_name TEXT
);
CREATE TABLE lab_result (
  report_id TEXT PRIMARY KEY, patient_id TEXT, visit_id TEXT, item_code TEXT,
  item_name TEXT, result_value TEXT, unit TEXT, reference_range TEXT, report_time TEXT
);
CREATE TABLE hdr_diagnosis (
  patient_id TEXT, visit_id TEXT, diagnosis_type TEXT, diagnosis_code TEXT,
  diagnosis_name TEXT, admit_condition TEXT, diagnosis_order INTEGER, doctor_name TEXT
);
CREATE TABLE billing_settlement (
  settlement_id TEXT PRIMARY KEY, patient_id TEXT, visit_id TEXT, drg_code TEXT,
  total_cost REAL, insurance_pay REAL, self_pay REAL, diagnosis_code TEXT,
  admit_date TEXT, discharge_date TEXT
);
CREATE TABLE billing_fee_detail (
  settlement_id TEXT, item_code TEXT, item_name TEXT, amount REAL
);
CREATE TABLE path_report (
  report_id TEXT PRIMARY KEY, patient_id TEXT, visit_id TEXT, specimen TEXT,
  pathology_type TEXT, tumor_size TEXT, tnm TEXT, ihc TEXT, report_text TEXT, report_time TEXT
);
CREATE TABLE followup_visit (
  followup_id TEXT PRIMARY KEY, patient_id TEXT, planned_date TEXT, followup_date TEXT,
  ecog TEXT, recurrence TEXT, treatment TEXT, image_result TEXT,
  followup_status TEXT, lost_reason TEXT
);
CREATE TABLE surgery_anesthesia (
  surgery_id TEXT PRIMARY KEY, patient_id TEXT, visit_id TEXT, operation_code TEXT,
  operation_name TEXT, operation_start TEXT, operation_end TEXT, anesthesia_type TEXT,
  asa_score TEXT, surgeon TEXT
);
CREATE TABLE drug_order (
  order_id TEXT PRIMARY KEY, patient_id TEXT, visit_id TEXT, drug_code TEXT,
  drug_name TEXT, generic_name TEXT, dose TEXT, dose_unit TEXT, route TEXT, start_time TEXT
);
CREATE TABLE hdr_homepage (
  visit_id TEXT PRIMARY KEY, patient_id TEXT, admit_date TEXT, discharge_date TEXT,
  length_of_stay INTEGER, age INTEGER, primary_diagnosis_code TEXT,
  primary_operation_code TEXT, total_cost REAL, discharge_disposition TEXT,
  death_flag TEXT, transfer_flag TEXT
);
"""


def main():
    CSV_DIR.mkdir(parents=True, exist_ok=True)
    patients = make_patients()
    visits = make_visits()
    notes = make_progress_notes()
    labs = make_labs()
    hdr = make_hdr()
    billing = make_billing()
    fees = make_fee_details(billing)
    path = make_path()
    followup = make_followup()
    surgery = make_surgery()
    drugs = make_drugs()
    homepage = make_hdr_homepage(visits, patients, billing, surgery)

    tables = {
        "patient_master.csv": (["patient_id", "empi_id", "name", "id_card", "phone", "gender", "birth_date", "address", "created_at", "updated_at"], patients),
        "visit.csv": (["visit_id", "patient_id", "visit_type", "admit_date", "discharge_date", "dept_code", "dept_name", "attending_doctor", "diagnosis_code", "diagnosis_name"], visits),
        "progress_note.csv": (["note_id", "visit_id", "patient_id", "record_time", "record_type", "chief_complaint", "present_illness", "past_history", "physical_exam", "diagnosis", "treatment", "doctor_name", "dept_name"], notes),
        "lab_result.csv": (["report_id", "patient_id", "visit_id", "item_code", "item_name", "result_value", "unit", "reference_range", "report_time"], labs),
        "hdr_diagnosis.csv": (["patient_id", "visit_id", "diagnosis_type", "diagnosis_code", "diagnosis_name", "admit_condition", "diagnosis_order", "doctor_name"], hdr),
        "billing_settlement.csv": (["settlement_id", "patient_id", "visit_id", "drg_code", "total_cost", "insurance_pay", "self_pay", "diagnosis_code", "admit_date", "discharge_date"], billing),
        "billing_fee_detail.csv": (["settlement_id", "item_code", "item_name", "amount"], fees),
        "path_report.csv": (["report_id", "patient_id", "visit_id", "specimen", "pathology_type", "tumor_size", "tnm", "ihc", "report_text", "report_time"], path),
        "followup_visit.csv": (["followup_id", "patient_id", "planned_date", "followup_date", "ecog", "recurrence", "treatment", "image_result", "followup_status", "lost_reason"], followup),
        "surgery_anesthesia.csv": (["surgery_id", "patient_id", "visit_id", "operation_code", "operation_name", "operation_start", "operation_end", "anesthesia_type", "asa_score", "surgeon"], surgery),
        "drug_order.csv": (["order_id", "patient_id", "visit_id", "drug_code", "drug_name", "generic_name", "dose", "dose_unit", "route", "start_time"], drugs),
        "hdr_homepage.csv": (["visit_id", "patient_id", "admit_date", "discharge_date", "length_of_stay", "age", "primary_diagnosis_code", "primary_operation_code", "total_cost", "discharge_disposition", "death_flag", "transfer_flag"], homepage),
    }

    for filename, (columns, rows) in tables.items():
        write_csv(filename, columns, rows)

    (ROOT / "schema.sql").write_text(SCHEMA.strip() + "\n", encoding="utf-8")

    db_path = ROOT / "hospital_demo.db"
    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA)
    for filename, (columns, rows) in tables.items():
        table = filename.replace(".csv", "")
        placeholders = ", ".join(["?"] * len(columns))
        sql = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders})"
        conn.executemany(sql, [[row[column] for column in columns] for row in rows])
    conn.commit()
    conn.close()
    print(f"created {db_path}")

    manifest = {
        "project": "医院数据治理体检演示数据包",
        "disclaimer": "全部为合成数据，不含真实患者信息。",
        "database": "hospital_demo.db",
        "tables": {
            filename.replace(".csv", ""): {
                "csv": f"csv/{filename}",
                "rows": len(rows),
                "columns": columns,
            }
            for filename, (columns, rows) in tables.items()
        },
        "injected_issues": [
            {"id": "duplicate_patient", "table": "patient_master", "description": "P0001/P0002 同一身份证号，患者主索引重复", "expected_rule": "患者主索引重复"},
            {"id": "invalid_dates", "table": "visit", "description": "V00002 出院日期早于入院日期；V00003 出院日期为空", "expected_rule": "入院日期晚于出院日期"},
            {"id": "missing_diagnosis", "table": "hdr_diagnosis", "description": "部分记录主要诊断编码为空", "expected_rule": "主要诊断编码缺失"},
            {"id": "invalid_icd", "table": "hdr_diagnosis", "description": "C34 编码过短，不是完整 ICD-10 编码", "expected_rule": "ICD 编码格式异常"},
            {"id": "unit_inconsistent", "table": "lab_result", "description": "WBC/HGB/CREA 同时存在不同单位", "expected_rule": "检验单位不一致"},
            {"id": "missing_tnm", "table": "path_report", "description": "部分病理报告 TNM 为空，原文有淋巴结信息", "expected_rule": "病理 TNM 分期缺失"},
            {"id": "billing_mismatch", "table": "billing_settlement/billing_fee_detail", "description": "S00003/S00009 总费用与明细汇总不一致", "expected_rule": "医保总费用与明细不一致"},
            {"id": "followup_missing", "table": "followup_visit", "description": "部分随访日期为空，状态仍为进行中", "expected_rule": "随访日期缺失/失访未标记"},
            {"id": "surgery_time", "table": "surgery_anesthesia", "description": "部分手术开始/结束时间为空或倒挂", "expected_rule": "手术记录时间空洞"},
            {"id": "drug_alias", "table": "drug_order", "description": "立普妥与阿托伐他汀钙片混用，剂量单位 mg/g 混用", "expected_rule": "药品名称/剂量单位未归一"},
            {"id": "hdr_homepage_missing_operation", "table": "hdr_homepage", "description": "V00006 有手术记录但首页主要手术编码为空", "expected_rule": "主要手术编码缺失"},
            {"id": "hdr_homepage_dates", "table": "hdr_homepage", "description": "V00002 首页入院/出院日期与 HIS 不一致", "expected_rule": "入院/出院日期与 HIS 不一致"},
            {"id": "hdr_homepage_los", "table": "hdr_homepage", "description": "V00003 住院天数与日期差不一致", "expected_rule": "住院天数与日期差不一致"},
            {"id": "hdr_diagnosis_mismatch", "table": "hdr_homepage/billing_settlement", "description": "V00008 首页与结算清单主要诊断不一致", "expected_rule": "首页与结算清单主要诊断不一致"},
            {"id": "hdr_cost_mismatch", "table": "hdr_homepage/billing_settlement", "description": "V00007 首页与结算清单总费用不一致", "expected_rule": "首页与结算清单总费用不一致"},
            {"id": "hdr_surgery_outside", "table": "surgery_anesthesia", "description": "V00012 手术日期不在住院期间", "expected_rule": "手术日期不在住院期间"},
            {"id": "hdr_age_mismatch", "table": "hdr_homepage", "description": "V00010 首页年龄与出生日期不一致", "expected_rule": "年龄与出生日期不一致"},
            {"id": "hdr_discharge_mismatch", "table": "hdr_homepage", "description": "V00001 离院方式为死亡但死亡标记为否", "expected_rule": "离院方式与死亡/转院记录不一致"},
            {"id": "insurance_money_mismatch", "table": "billing_settlement", "description": "S00011 医保支付+个人自付不等于总费用", "expected_rule": "医保支付+个人自付≠总费用"},
        ],
    }
    (ROOT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print("created manifest.json")


if __name__ == "__main__":
    main()
