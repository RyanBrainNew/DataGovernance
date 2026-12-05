from __future__ import annotations

import re
from difflib import SequenceMatcher
from pathlib import Path


ASSET_HINTS: dict[str, dict[str, str]] = {
    "patient_master": {"business_name": "患者主索引", "domain": "患者主索引"},
    "visit": {"business_name": "就诊记录", "domain": "就诊"},
    "progress_note": {"business_name": "病程记录", "domain": "病历"},
    "lab_result": {"business_name": "检验结果", "domain": "检验"},
    "hdr_diagnosis": {"business_name": "病案首页诊断", "domain": "病案首页"},
    "billing_settlement": {"business_name": "医保结算", "domain": "医保结算"},
    "billing_fee_detail": {"business_name": "医保费用明细", "domain": "医保结算"},
    "path_report": {"business_name": "病理报告", "domain": "病理"},
    "followup_visit": {"business_name": "随访记录", "domain": "随访"},
    "surgery_anesthesia": {"business_name": "手术麻醉记录", "domain": "手术麻醉"},
    "drug_order": {"business_name": "用药医嘱", "domain": "药品"},
}


FIELD_CATALOG: list[dict] = [
    {"name": "patient_id", "business_name": "患者ID", "domain": "患者主索引", "sensitivity": "medium", "synonyms": ["患者id", "病人id", "patientid", "患者编号"]},
    {"name": "empi_id", "business_name": "主索引ID", "domain": "患者主索引", "sensitivity": "medium", "synonyms": ["empi", "主索引", "empiid"]},
    {"name": "name", "business_name": "患者姓名", "domain": "患者主索引", "sensitivity": "high", "synonyms": ["姓名", "患者姓名", "病人姓名", "patient_name"]},
    {"name": "id_card", "business_name": "身份证号", "domain": "患者主索引", "sensitivity": "high", "synonyms": ["身份证", "身份证号", "身份证号码", "idcard", "id_no"]},
    {"name": "phone", "business_name": "联系电话", "domain": "患者主索引", "sensitivity": "high", "synonyms": ["手机", "手机号", "电话", "联系电话", "tel", "mobile"]},
    {"name": "gender", "business_name": "性别", "domain": "患者主索引", "sensitivity": "low", "synonyms": ["性别", "sex"]},
    {"name": "birth_date", "business_name": "出生日期", "domain": "患者主索引", "sensitivity": "medium", "synonyms": ["出生日期", "生日", "birthday", "dob"]},
    {"name": "address", "business_name": "家庭住址", "domain": "患者主索引", "sensitivity": "high", "synonyms": ["住址", "地址", "家庭住址", "联系地址", "addr"]},
    {"name": "visit_id", "business_name": "就诊ID", "domain": "就诊", "sensitivity": "medium", "synonyms": ["就诊id", "住院号", "门诊号", "visitid", "admission_no"]},
    {"name": "visit_type", "business_name": "就诊类型", "domain": "就诊", "sensitivity": "low", "synonyms": ["就诊类型", "门诊住院", "visittype"]},
    {"name": "admit_date", "business_name": "入院日期", "domain": "就诊", "sensitivity": "low", "synonyms": ["入院日期", "入院时间", "admission_date", "admit_time"]},
    {"name": "discharge_date", "business_name": "出院日期", "domain": "就诊", "sensitivity": "low", "synonyms": ["出院日期", "出院时间", "discharge_time", "discharge_date"]},
    {"name": "dept_code", "business_name": "科室编码", "domain": "主数据", "sensitivity": "low", "synonyms": ["科室编码", "科室代码", "deptcode", "department_code"]},
    {"name": "dept_name", "business_name": "科室名称", "domain": "主数据", "sensitivity": "low", "synonyms": ["科室名称", "科室", "deptname", "department_name"]},
    {"name": "attending_doctor", "business_name": "主治医生", "domain": "就诊", "sensitivity": "high", "synonyms": ["主治医生", "主管医生", "attending_doctor", "doctor"]},
    {"name": "diagnosis_code", "business_name": "诊断编码", "domain": "诊断", "sensitivity": "low", "synonyms": ["诊断编码", "疾病编码", "icd", "icd10", "diagnosiscode"]},
    {"name": "diagnosis_name", "business_name": "诊断名称", "domain": "诊断", "sensitivity": "low", "synonyms": ["诊断名称", "疾病名称", "diagnosisname"]},
    {"name": "record_time", "business_name": "记录时间", "domain": "病历", "sensitivity": "low", "synonyms": ["记录时间", "书写时间", "recordtime"]},
    {"name": "record_type", "business_name": "记录类型", "domain": "病历", "sensitivity": "low", "synonyms": ["记录类型", "文书类型", "recordtype"]},
    {"name": "chief_complaint", "business_name": "主诉", "domain": "病历", "sensitivity": "medium", "synonyms": ["主诉", "chief_complaint", "chiefcomplaint"]},
    {"name": "present_illness", "business_name": "现病史", "domain": "病历", "sensitivity": "medium", "synonyms": ["现病史", "present_illness", "presentillness"]},
    {"name": "past_history", "business_name": "既往史", "domain": "病历", "sensitivity": "medium", "synonyms": ["既往史", "past_history", "pasthistory"]},
    {"name": "physical_exam", "business_name": "体格检查", "domain": "病历", "sensitivity": "medium", "synonyms": ["体格检查", "查体", "physical_exam", "physicalexam"]},
    {"name": "diagnosis", "business_name": "诊断", "domain": "病历", "sensitivity": "medium", "synonyms": ["诊断", "diagnosis"]},
    {"name": "treatment", "business_name": "治疗经过", "domain": "病历", "sensitivity": "medium", "synonyms": ["治疗", "治疗经过", "treatment"]},
    {"name": "doctor_name", "business_name": "医生姓名", "domain": "病历", "sensitivity": "high", "synonyms": ["医生姓名", "医师姓名", "doctor_name", "doctor"]},
    {"name": "report_id", "business_name": "报告ID", "domain": "检验", "sensitivity": "low", "synonyms": ["报告id", "报告号", "reportid"]},
    {"name": "item_code", "business_name": "项目编码", "domain": "检验", "sensitivity": "low", "synonyms": ["项目编码", "项目代码", "itemcode", "test_code"]},
    {"name": "item_name", "business_name": "项目名称", "domain": "检验", "sensitivity": "low", "synonyms": ["项目名称", "检验项目", "itemname", "test_name"]},
    {"name": "result_value", "business_name": "结果值", "domain": "检验", "sensitivity": "medium", "synonyms": ["结果值", "检验结果", "result", "resultvalue"]},
    {"name": "unit", "business_name": "单位", "domain": "检验", "sensitivity": "low", "synonyms": ["单位", "unit"]},
    {"name": "reference_range", "business_name": "参考区间", "domain": "检验", "sensitivity": "low", "synonyms": ["参考区间", "参考范围", "referencerange"]},
    {"name": "report_time", "business_name": "报告时间", "domain": "检验", "sensitivity": "low", "synonyms": ["报告时间", "报告日期", "reporttime"]},
    {"name": "settlement_id", "business_name": "结算ID", "domain": "医保结算", "sensitivity": "low", "synonyms": ["结算id", "结算号", "settlementid"]},
    {"name": "drg_code", "business_name": "DRG编码", "domain": "医保结算", "sensitivity": "low", "synonyms": ["drg编码", "drg", "drgcode"]},
    {"name": "total_cost", "business_name": "总费用", "domain": "医保结算", "sensitivity": "medium", "synonyms": ["总费用", "医疗总费用", "totalcost", "total_amount"]},
    {"name": "insurance_pay", "business_name": "医保支付", "domain": "医保结算", "sensitivity": "medium", "synonyms": ["医保支付", "医保统筹", "insurancepay", "insurance_amount"]},
    {"name": "self_pay", "business_name": "个人自付", "domain": "医保结算", "sensitivity": "medium", "synonyms": ["个人自付", "自费", "selfpay", "self_amount"]},
    {"name": "amount", "business_name": "金额", "domain": "医保结算", "sensitivity": "medium", "synonyms": ["金额", "费用", "amount", "fee"]},
    {"name": "operation_code", "business_name": "手术编码", "domain": "手术麻醉", "sensitivity": "low", "synonyms": ["手术编码", "手术代码", "operationcode"]},
    {"name": "operation_name", "business_name": "手术名称", "domain": "手术麻醉", "sensitivity": "low", "synonyms": ["手术名称", "operationname"]},
    {"name": "operation_start", "business_name": "手术开始时间", "domain": "手术麻醉", "sensitivity": "low", "synonyms": ["手术开始", "手术开始时间", "operationstart"]},
    {"name": "operation_end", "business_name": "手术结束时间", "domain": "手术麻醉", "sensitivity": "low", "synonyms": ["手术结束", "手术结束时间", "operationend"]},
    {"name": "anesthesia_type", "business_name": "麻醉方式", "domain": "手术麻醉", "sensitivity": "low", "synonyms": ["麻醉方式", "麻醉类型", "anesthesiatype"]},
    {"name": "asa_score", "business_name": "ASA评分", "domain": "手术麻醉", "sensitivity": "low", "synonyms": ["asa评分", "asa", "asascore"]},
    {"name": "surgeon", "business_name": "术者", "domain": "手术麻醉", "sensitivity": "high", "synonyms": ["术者", "手术医生", "surgeon"]},
    {"name": "drug_code", "business_name": "药品编码", "domain": "药品", "sensitivity": "low", "synonyms": ["药品编码", "药品代码", "drugcode"]},
    {"name": "drug_name", "business_name": "药品名称", "domain": "药品", "sensitivity": "low", "synonyms": ["药品名称", "drugname"]},
    {"name": "generic_name", "business_name": "通用名", "domain": "药品", "sensitivity": "low", "synonyms": ["通用名", "genericname"]},
    {"name": "dose", "business_name": "剂量", "domain": "药品", "sensitivity": "low", "synonyms": ["剂量", "dose"]},
    {"name": "dose_unit", "business_name": "剂量单位", "domain": "药品", "sensitivity": "low", "synonyms": ["剂量单位", "doseunit"]},
    {"name": "route", "business_name": "给药途径", "domain": "药品", "sensitivity": "low", "synonyms": ["给药途径", "用药途径", "route"]},
    {"name": "start_time", "business_name": "开始时间", "domain": "药品", "sensitivity": "low", "synonyms": ["开始时间", "starttime"]},
    {"name": "followup_id", "business_name": "随访ID", "domain": "随访", "sensitivity": "low", "synonyms": ["随访id", "随访号", "followupid"]},
    {"name": "planned_date", "business_name": "计划随访日期", "domain": "随访", "sensitivity": "low", "synonyms": ["计划随访日期", "计划日期", "planneddate"]},
    {"name": "followup_date", "business_name": "实际随访日期", "domain": "随访", "sensitivity": "low", "synonyms": ["实际随访日期", "随访日期", "followupdate"]},
    {"name": "ecog", "business_name": "ECOG评分", "domain": "随访", "sensitivity": "low", "synonyms": ["ecog", "ecog评分"]},
    {"name": "recurrence", "business_name": "复发情况", "domain": "随访", "sensitivity": "medium", "synonyms": ["复发", "复发情况", "recurrence"]},
    {"name": "followup_status", "business_name": "随访状态", "domain": "随访", "sensitivity": "low", "synonyms": ["随访状态", "followupstatus"]},
    {"name": "lost_reason", "business_name": "失访原因", "domain": "随访", "sensitivity": "medium", "synonyms": ["失访原因", "lostreason"]},
    {"name": "specimen", "business_name": "标本", "domain": "病理", "sensitivity": "low", "synonyms": ["标本", "标本类型", "specimen"]},
    {"name": "pathology_type", "business_name": "病理类型", "domain": "病理", "sensitivity": "low", "synonyms": ["病理类型", "pathologytype"]},
    {"name": "tumor_size", "business_name": "肿瘤大小", "domain": "病理", "sensitivity": "medium", "synonyms": ["肿瘤大小", "tumorsize"]},
    {"name": "tnm", "business_name": "TNM分期", "domain": "病理", "sensitivity": "medium", "synonyms": ["tnm", "tnm分期"]},
    {"name": "ihc", "business_name": "免疫组化", "domain": "病理", "sensitivity": "medium", "synonyms": ["免疫组化", "ihc"]},
    {"name": "report_text", "business_name": "报告正文", "domain": "病理", "sensitivity": "medium", "synonyms": ["报告正文", "病理报告", "reporttext"]},
]


def _normalize(value: str) -> str:
    text = value.strip().lower()
    text = re.sub(r"[\s\-./]+", "_", text)
    text = re.sub(r"[^\w\u4e00-\u9fff]+", "", text)
    return text.strip("_")


FIELD_BY_NORMALIZED = {
    _normalize(item["name"]): item
    for item in FIELD_CATALOG
}
for item in FIELD_CATALOG:
    for synonym in item["synonyms"]:
        FIELD_BY_NORMALIZED.setdefault(_normalize(synonym), item)


def asset_hint(technical_name: str, relative_path: str = "") -> dict[str, str]:
    candidates = [technical_name]
    if relative_path:
        candidates.append(Path(relative_path).stem)
    for candidate in candidates:
        key = _normalize(candidate)
        if key in ASSET_HINTS:
            return dict(ASSET_HINTS[key])
    name = candidates[-1] if candidates else "未命名资产"
    return {"business_name": name, "domain": "未分类"}


def suggest_asset(technical_name: str, relative_path: str = "") -> dict:
    hint = asset_hint(technical_name, relative_path)
    return {
        "technical_name": technical_name,
        "business_name": hint["business_name"],
        "domain": hint["domain"],
        "confidence": 0.96 if hint["domain"] != "未分类" else 0.45,
        "needs_review": hint["domain"] == "未分类",
    }


def suggest_field(name: str) -> dict:
    normalized = _normalize(name)
    exact = FIELD_BY_NORMALIZED.get(normalized)
    if exact:
        return {
            "name": name,
            "suggested_name": exact["name"],
            "business_name": exact["business_name"],
            "domain": exact["domain"],
            "sensitivity_level": exact["sensitivity"],
            "confidence": 1.0,
            "needs_review": False,
        }

    best = None
    best_score = 0.0
    for item in FIELD_CATALOG:
        for candidate in [item["name"], *item["synonyms"]]:
            score = SequenceMatcher(None, normalized, _normalize(candidate)).ratio()
            if score > best_score:
                best = item
                best_score = score
    if best and best_score >= 0.62:
        return {
            "name": name,
            "suggested_name": best["name"],
            "business_name": best["business_name"],
            "domain": best["domain"],
            "sensitivity_level": best["sensitivity"],
            "confidence": round(best_score, 2),
            "needs_review": best_score < 0.86,
        }
    return {
        "name": name,
        "suggested_name": "",
        "business_name": name,
        "domain": "",
        "sensitivity_level": detect_sensitivity(name),
        "confidence": round(best_score, 2) if best else 0.0,
        "needs_review": True,
    }


def detect_sensitivity(name: str) -> str:
    normalized = _normalize(name)
    exact_high = {"name", "id_card", "idcard", "id_no", "phone", "mobile", "tel", "address", "addr"}
    contains_high = {
        "idcard", "id_no", "phone", "mobile", "tel", "address", "addr",
        "姓名", "身份证", "手机", "电话", "住址", "地址", "联系人",
    }
    if normalized in exact_high or any(token in normalized for token in contains_high):
        return "high"
    if normalized.endswith("_name") or normalized.endswith("姓名"):
        excluded = (
            "item", "drug", "dept", "department", "hospital", "diagnosis",
            "operation", "test", "project", "system", "file", "table",
        )
        if not any(token in normalized for token in excluded):
            return "high"
    if any(token in normalized for token in ("patient_id", "empi", "visit_id", "birth", "dob")):
        return "medium"
    if normalized in {"surgeon", "attending_doctor", "doctor_name"}:
        return "high"
    return "low"


def mask_value(value, sensitivity: str) -> str:
    if value is None:
        return ""
    text = str(value)
    if not text:
        return ""
    if sensitivity == "low":
        return text
    if len(text) <= 2:
        return "**"
    if len(text) <= 4:
        return text[0] + "***"
    if sensitivity == "high":
        return text[:2] + "****" + text[-2:]
    return text[:2] + "***" + text[-2:]
