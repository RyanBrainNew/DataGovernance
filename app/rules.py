from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable

from app.medical_catalog import detect_sensitivity, mask_value


RULE_CATALOG_VERSION = "v0.1"


@dataclass
class RuleDefinition:
    id: str
    name: str
    dimension: str
    severity: str
    recommendation: str
    owner: str
    impact: str
    evaluator: Callable[[ScanContext], list[RuleResult]]


@dataclass
class RuleResult:
    status: str
    asset_id: str | None = None
    field_names: list[str] = field(default_factory=list)
    affected_count: int = 0
    evidence: dict = field(default_factory=dict)
    evidence_key: str = ""
    error: str = ""
    baseline: dict | None = None
    baseline_key: str = ""


@dataclass
class AssetContext:
    asset: dict
    source: dict
    fields: list[dict]
    rows: list[dict]
    error: str = ""

    @property
    def name(self) -> str:
        return self.asset["technical_name"]

    def field(self, name: str) -> dict | None:
        return next((item for item in self.fields if item["name"] == name), None)

    def column(self, name: str) -> list:
        return [row.get(name) for row in self.rows]

    def masked(self, field_name: str, value) -> str:
        item = self.field(field_name)
        sensitivity = item["sensitivity_level"] if item else "low"
        return mask_value(value, sensitivity)


@dataclass
class ScanContext:
    project_id: str
    assets: list[AssetContext]
    baselines: dict[tuple[str, str, str], dict] = field(default_factory=dict)
    load_errors: list[dict] = field(default_factory=list)

    def table(self, technical_name: str) -> AssetContext | None:
        return next((asset for asset in self.assets if asset.name == technical_name), None)

    def baseline(self, rule_id: str, asset_id: str, key: str) -> dict | None:
        return self.baselines.get((rule_id, asset_id, key))


def _fail(
    asset: AssetContext | None,
    field_names: list[str],
    affected_count: int,
    evidence: dict,
    evidence_key: str,
) -> RuleResult:
    return RuleResult(
        status="fail",
        asset_id=asset.asset["id"] if asset else None,
        field_names=field_names,
        affected_count=affected_count,
        evidence=evidence,
        evidence_key=evidence_key,
    )


def _not_applicable(reason: str) -> list[RuleResult]:
    return [RuleResult(status="not_applicable", evidence={"reason": reason})]


def _blank(value) -> bool:
    return value is None or str(value).strip() == ""


def _parse_dt(value) -> datetime | None:
    if _blank(value):
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%Y/%m/%d", "%Y%m%d"):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return None


def _row_id(asset: AssetContext, row: dict) -> str:
    for name in ("patient_id", "visit_id", "report_id", "settlement_id", "surgery_id", "followup_id", "order_id"):
        if name in row and not _blank(row[name]):
            return asset.masked(name, row[name])
    return "—"


def _unique_values(rows: list[dict], field_name: str) -> list:
    seen = {}
    for row in rows:
        value = row.get(field_name)
        if not _blank(value):
            seen[str(value)] = value
    return list(seen.values())


def rule_gen_001(ctx: ScanContext) -> list[RuleResult]:
    results = []
    for asset in ctx.assets:
        key_field = next(
            (name for name in ("patient_id", "visit_id", "report_id", "settlement_id", "surgery_id", "followup_id", "order_id", "id")
             if asset.field(name)),
            None,
        )
        if not key_field:
            continue
        bad = [row for row in asset.rows if _blank(row.get(key_field))]
        if bad:
            results.append(_fail(
                asset, [key_field], len(bad),
                {"field": key_field, "examples": [_row_id(asset, row) for row in bad[:5]]},
                key_field,
            ))
    return results


def rule_gen_002(ctx: ScanContext) -> list[RuleResult]:
    results = []
    unique_fields = {
        "patient_master": ("patient_id", "id_card", "empi_id"),
        "visit": ("visit_id",),
        "lab_result": ("report_id",),
        "billing_settlement": ("settlement_id",),
        "path_report": ("report_id",),
        "surgery_anesthesia": ("surgery_id",),
        "followup_visit": ("followup_id",),
        "drug_order": ("order_id",),
    }
    for table, field_names in unique_fields.items():
        asset = ctx.table(table)
        if asset is None:
            continue
        for field_name in field_names:
            if not asset.field(field_name):
                continue
            groups = defaultdict(list)
            for row in asset.rows:
                value = row.get(field_name)
                if not _blank(value):
                    groups[str(value)].append(row)
            duplicates = {key: rows for key, rows in groups.items() if len(rows) > 1}
            if duplicates:
                examples = [
                    {"value": asset.masked(field_name, key), "count": len(rows),
                     "ids": [_row_id(asset, row) for row in rows[:3]]}
                    for key, rows in list(duplicates.items())[:5]
                ]
                results.append(_fail(
                    asset, [field_name], sum(len(rows) for rows in duplicates.values()),
                    {"field": field_name, "duplicates": examples}, field_name,
                ))
    return results


def rule_gen_003(ctx: ScanContext) -> list[RuleResult]:
    results = []
    parents = {"patient_id": ctx.table("patient_master"), "visit_id": ctx.table("visit")}
    for asset in ctx.assets:
        for field_name, parent in parents.items():
            if parent is None or parent is asset or not asset.field(field_name):
                continue
            parent_values = {str(row.get(field_name)) for row in parent.rows if not _blank(row.get(field_name))}
            missing = [row for row in asset.rows if not _blank(row.get(field_name)) and str(row.get(field_name)) not in parent_values]
            if missing:
                results.append(_fail(
                    asset, [field_name], len(missing),
                    {"field": field_name, "parent": parent.name,
                     "examples": [asset.masked(field_name, row.get(field_name)) for row in missing[:5]]},
                    field_name,
                ))
    return results


def rule_gen_004(ctx: ScanContext) -> list[RuleResult]:
    results = []
    config = {
        "visit": ["discharge_date"],
        "surgery_anesthesia": ["operation_start", "operation_end"],
        "followup_visit": ["followup_date"],
    }
    for table, fields in config.items():
        asset = ctx.table(table)
        if asset is None:
            continue
        for field_name in fields:
            if not asset.field(field_name):
                continue
            bad = []
            for row in asset.rows:
                if _blank(row.get(field_name)):
                    if table == "followup_visit" and str(row.get("followup_status", "")).strip() in {"失访", "取消"}:
                        continue
                    bad.append(row)
            if bad:
                results.append(_fail(
                    asset, [field_name], len(bad),
                    {"field": field_name, "examples": [_row_id(asset, row) for row in bad[:5]]},
                    field_name,
                ))
    return results


def rule_gen_005(ctx: ScanContext) -> list[RuleResult]:
    results = []
    pairs = [
        ("visit", "admit_date", "discharge_date"),
        ("surgery_anesthesia", "operation_start", "operation_end"),
    ]
    for table, start_field, end_field in pairs:
        asset = ctx.table(table)
        if asset is None or not asset.field(start_field) or not asset.field(end_field):
            continue
        bad = []
        for row in asset.rows:
            start = _parse_dt(row.get(start_field))
            end = _parse_dt(row.get(end_field))
            if start and end and start > end:
                bad.append(row)
        if bad:
            results.append(_fail(
                asset, [start_field, end_field], len(bad),
                {"start_field": start_field, "end_field": end_field,
                 "examples": [{"id": _row_id(asset, row), "start": row.get(start_field), "end": row.get(end_field)}
                              for row in bad[:5]]},
                f"{start_field}>{end_field}",
            ))
    return results


def rule_gen_006(ctx: ScanContext) -> list[RuleResult]:
    patient = ctx.table("patient_master")
    visit = ctx.table("visit")
    if patient is None or visit is None or not patient.field("birth_date") or not visit.field("admit_date"):
        return _not_applicable("缺少患者主索引或就诊日期")
    births = {
        str(row.get("patient_id")): _parse_dt(row.get("birth_date"))
        for row in patient.rows if not _blank(row.get("patient_id"))
    }
    bad = []
    for row in visit.rows:
        birth = births.get(str(row.get("patient_id")))
        admit = _parse_dt(row.get("admit_date"))
        if birth and admit and birth > admit:
            bad.append(row)
    if not bad:
        return []
    return [_fail(
        visit, ["birth_date", "admit_date"], len(bad),
        {"examples": [{"patient_id": visit.masked("patient_id", row.get("patient_id")),
                       "birth_date": row.get("birth_date"), "admit_date": row.get("admit_date")}
                      for row in bad[:5]]},
        "birth_date>admit_date",
    )]


def rule_gen_007(ctx: ScanContext) -> list[RuleResult]:
    results = []
    assets = [asset for asset in (ctx.table("hdr_diagnosis"), ctx.table("visit")) if asset]
    for asset in assets:
        if not asset.field("diagnosis_code"):
            continue
        bad = []
        for row in asset.rows:
            code = str(row.get("diagnosis_code") or "").strip()
            if not code:
                continue
            if len(code) < 5 or not code[0].isalpha() or not code[1:3].isdigit():
                bad.append(row)
        if bad:
            results.append(_fail(
                asset, ["diagnosis_code"], len(bad),
                {"examples": [{"id": _row_id(asset, row), "code": row.get("diagnosis_code"),
                               "name": row.get("diagnosis_name")} for row in bad[:5]]},
                "icd_format",
            ))
    return results


def rule_gen_008(ctx: ScanContext) -> list[RuleResult]:
    results = []
    dictionaries = {
        ("patient_master", "gender"): {"男", "女", "未知"},
        ("visit", "visit_type"): {"门诊", "住院", "急诊", "体检"},
        ("followup_visit", "followup_status"): {"完成", "失访", "进行中", "取消"},
    }
    for (table, field_name), allowed in dictionaries.items():
        asset = ctx.table(table)
        if asset is None or not asset.field(field_name):
            continue
        bad = [row for row in asset.rows if not _blank(row.get(field_name)) and str(row.get(field_name)).strip() not in allowed]
        if bad:
            values = sorted({str(row.get(field_name)).strip() for row in bad})
            results.append(_fail(
                asset, [field_name], len(bad),
                {"field": field_name, "invalid_values": values[:10],
                 "examples": [_row_id(asset, row) for row in bad[:5]]},
                field_name,
            ))
    return results


def rule_gen_009(ctx: ScanContext) -> list[RuleResult]:
    asset = ctx.table("drug_order")
    if asset is None or not asset.field("drug_code") or not asset.field("drug_name"):
        return _not_applicable("缺少药品医嘱资产")
    groups = defaultdict(list)
    for row in asset.rows:
        code = row.get("drug_code")
        if not _blank(code):
            groups[str(code)].append(row)
    bad = {code: rows for code, rows in groups.items() if len({str(row.get("drug_name")) for row in rows}) > 1}
    if not bad:
        return []
    examples = [
        {"drug_code": code, "names": sorted({str(row.get("drug_name")) for row in rows}),
         "generic_names": sorted({str(row.get("generic_name")) for row in rows})}
        for code, rows in list(bad.items())[:5]
    ]
    return [_fail(asset, ["drug_code", "drug_name"], sum(len(rows) for rows in bad.values()),
                  {"examples": examples}, "drug_alias")]


def rule_gen_010(ctx: ScanContext) -> list[RuleResult]:
    asset = ctx.table("lab_result")
    if asset is None or not asset.field("result_value") or not asset.field("unit"):
        return _not_applicable("缺少检验结果资产")
    ranges = {
        "WBC": {"/uL": (1000, 30000), "10^9/L": (0.5, 30)},
        "HGB": {"g/L": (30, 250), "g/dL": (3, 25)},
        "CREA": {"umol/L": (10, 2000), "mg/dL": (0.1, 20)},
        "PLT": {"10^9/L": (10, 1000)},
    }
    bad = []
    for row in asset.rows:
        code = str(row.get("item_code") or "").strip()
        unit = str(row.get("unit") or "").strip()
        value = row.get("result_value")
        if code not in ranges or unit not in ranges[code]:
            continue
        try:
            number = float(str(value).strip())
        except (TypeError, ValueError):
            continue
        low, high = ranges[code][unit]
        if number < low or number > high:
            bad.append(row)
    if not bad:
        return []
    return [_fail(asset, ["result_value", "unit"], len(bad),
                  {"examples": [{"id": _row_id(asset, row), "item": row.get("item_code"),
                                 "value": row.get("result_value"), "unit": row.get("unit")}
                                for row in bad[:5]]}, "numeric_range")]


def rule_gen_011(ctx: ScanContext) -> list[RuleResult]:
    results = []
    lab = ctx.table("lab_result")
    if lab and lab.field("item_code") and lab.field("unit"):
        groups = defaultdict(set)
        for row in lab.rows:
            if not _blank(row.get("item_code")) and not _blank(row.get("unit")):
                groups[str(row.get("item_code"))].add(str(row.get("unit")).strip())
        bad = {key: sorted(values) for key, values in groups.items() if len(values) > 1}
        if bad:
            results.append(_fail(
                lab, ["unit"], sum(len(values) for values in bad.values()),
                {"items": [{"item_code": key, "units": values} for key, values in list(bad.items())[:5]]},
                "lab_unit",
            ))
    drug = ctx.table("drug_order")
    if drug and drug.field("generic_name") and drug.field("dose_unit"):
        groups = defaultdict(set)
        for row in drug.rows:
            if not _blank(row.get("generic_name")) and not _blank(row.get("dose_unit")):
                groups[str(row.get("generic_name"))].add(str(row.get("dose_unit")).strip())
        bad = {key: sorted(values) for key, values in groups.items() if len(values) > 1}
        if bad:
            results.append(_fail(
                drug, ["dose_unit"], sum(len(values) for values in bad.values()),
                {"items": [{"generic_name": key, "units": values} for key, values in list(bad.items())[:5]]},
                "drug_unit",
            ))
    return results


def rule_gen_012(ctx: ScanContext) -> list[RuleResult]:
    asset = ctx.table("lab_result")
    if asset is None or not asset.field("reference_range"):
        return _not_applicable("缺少检验参考区间字段")
    bad = [row for row in asset.rows if _blank(row.get("reference_range"))]
    if not bad:
        return []
    return [_fail(asset, ["reference_range"], len(bad),
                  {"examples": [{"id": _row_id(asset, row), "item": row.get("item_code")}
                                for row in bad[:5]]}, "reference_range")]


def rule_gen_013(ctx: ScanContext) -> list[RuleResult]:
    results = []
    configs = {
        "progress_note": ("visit_id", "record_time", "record_type"),
        "lab_result": ("visit_id", "item_code", "report_time"),
        "surgery_anesthesia": ("visit_id", "operation_start", "operation_end"),
    }
    for table, keys in configs.items():
        asset = ctx.table(table)
        if asset is None or any(not asset.field(key) for key in keys):
            continue
        groups = defaultdict(list)
        for row in asset.rows:
            if all(not _blank(row.get(key)) for key in keys):
                groups[tuple(str(row.get(key)) for key in keys)].append(row)
        bad = {key: rows for key, rows in groups.items() if len(rows) > 1}
        if bad:
            results.append(_fail(
                asset, list(keys), sum(len(rows) for rows in bad.values()),
                {"keys": list(keys), "duplicate_groups": len(bad),
                 "examples": [_row_id(asset, rows[0]) for rows in list(bad.values())[:5]]},
                "business_duplicate",
            ))
    return results


def rule_gen_014(ctx: ScanContext) -> list[RuleResult]:
    results = []
    critical = {
        ("visit", "discharge_date"),
        ("path_report", "tnm"),
        ("followup_visit", "followup_date"),
        ("surgery_anesthesia", "operation_start"),
    }
    for table, field_name in critical:
        asset = ctx.table(table)
        if asset is None or not asset.field(field_name):
            continue
        bad = [row for row in asset.rows if _blank(row.get(field_name))]
        if bad:
            rate = round(len(bad) / max(len(asset.rows), 1), 4)
            results.append(_fail(
                asset, [field_name], len(bad),
                {"field": field_name, "null_rate": rate,
                 "examples": [_row_id(asset, row) for row in bad[:5]]},
                field_name,
            ))
    return results


def rule_gen_015(ctx: ScanContext) -> list[RuleResult]:
    candidates = []
    for asset in ctx.assets:
        for field_name in ("updated_at", "report_time", "created_at"):
            if not asset.field(field_name):
                continue
            parsed = [_parse_dt(row.get(field_name)) for row in asset.rows]
            parsed = [value for value in parsed if value]
            if parsed:
                candidates.append((asset, field_name, max(parsed)))
    if not candidates:
        return _not_applicable("没有可用的更新时间字段")
    asset, field_name, latest = max(candidates, key=lambda item: item[2])
    previous = ctx.baseline("GEN-015", "", "latest_update")
    baseline = {"latest_update": latest.isoformat(sep=" ", timespec="seconds")}
    if previous is None:
        return [RuleResult(status="pass", evidence={"baseline": baseline}, baseline=baseline,
                           baseline_key="latest_update")]
    last_value = _parse_dt(previous.get("latest_update"))
    if last_value and latest > last_value:
        return []
    age_hours = (datetime.now() - latest).total_seconds() / 3600
    if age_hours > 24:
        return [_fail(asset, [field_name], 1,
                      {"latest_update": baseline["latest_update"], "age_hours": round(age_hours, 1)},
                      "stale_source")]
    return []


def rule_gen_016(ctx: ScanContext) -> list[RuleResult]:
    visit = ctx.table("visit")
    hdr = ctx.table("hdr_diagnosis")
    if visit is None or hdr is None:
        return _not_applicable("缺少 HIS 就诊或病案首页诊断")
    main = {}
    for row in hdr.rows:
        if str(row.get("diagnosis_type")) == "主要诊断" and not _blank(row.get("visit_id")):
            main[str(row.get("visit_id"))] = row.get("diagnosis_code")
    bad = []
    for row in visit.rows:
        code = row.get("diagnosis_code")
        other = main.get(str(row.get("visit_id")))
        if not _blank(code) and not _blank(other) and str(code).strip() != str(other).strip():
            bad.append(row)
    if not bad:
        return []
    return [_fail(hdr, ["diagnosis_code"], len(bad),
                  {"examples": [{"visit_id": visit.masked("visit_id", row.get("visit_id")),
                                 "his_code": row.get("diagnosis_code"),
                                 "hdr_code": main.get(str(row.get("visit_id")))}
                                for row in bad[:5]]}, "diagnosis_cross_table")]


def rule_gen_017(ctx: ScanContext) -> list[RuleResult]:
    settlement = ctx.table("billing_settlement")
    detail = ctx.table("billing_fee_detail")
    if settlement is None or detail is None or not settlement.field("total_cost") or not detail.field("amount"):
        return _not_applicable("缺少医保结算或费用明细")
    totals = defaultdict(float)
    for row in detail.rows:
        try:
            totals[str(row.get("settlement_id"))] += float(row.get("amount") or 0)
        except (TypeError, ValueError):
            continue
    bad = []
    for row in settlement.rows:
        key = str(row.get("settlement_id"))
        try:
            total = float(row.get("total_cost") or 0)
        except (TypeError, ValueError):
            continue
        diff = total - totals.get(key, 0)
        if abs(diff) > 0.01:
            bad.append((row, totals.get(key, 0), diff))
    if not bad:
        return []
    return [_fail(settlement, ["total_cost"], len(bad),
                  {"examples": [{"settlement_id": settlement.masked("settlement_id", row.get("settlement_id")),
                                 "total_cost": row.get("total_cost"), "detail_total": round(detail_total, 2),
                                 "diff": round(diff, 2)}
                                for row, detail_total, diff in bad[:5]]}, "billing_total")]


def rule_gen_018(ctx: ScanContext) -> list[RuleResult]:
    results = []
    for asset in ctx.assets:
        bad_fields = [
            field["name"] for field in asset.fields
            if field["sensitivity_level"] == "low"
            and detect_sensitivity(field["name"]) in {"high", "medium"}
        ]
        if bad_fields:
            results.append(_fail(asset, bad_fields, len(bad_fields),
                                  {"fields": bad_fields}, "sensitive_unclassified"))
    return results


def rule_gen_019(ctx: ScanContext) -> list[RuleResult]:
    results = []
    for asset in ctx.assets:
        bad_fields = [
            field["name"] for field in asset.fields
            if field["sensitivity_level"] in {"high", "medium"}
            and _blank(field.get("sample_masked"))
        ]
        if bad_fields:
            results.append(_fail(asset, bad_fields, len(bad_fields),
                                  {"fields": bad_fields}, "mask_missing"))
    return results


def rule_gen_020(ctx: ScanContext) -> list[RuleResult]:
    total_rows = sum(len(asset.rows) for asset in ctx.assets)
    previous = ctx.baseline("GEN-020", "", "total_rows")
    baseline = {"total_rows": total_rows}
    if previous is None:
        return [RuleResult(status="pass", evidence={"baseline": baseline}, baseline=baseline,
                           baseline_key="total_rows")]
    old = int(previous.get("total_rows") or 0)
    if old > 0 and (total_rows == 0 or total_rows < old * 0.5):
        return [_fail(None, [], 1, {"previous_rows": old, "current_rows": total_rows},
                      "row_volume_drop")]
    return []


RULES: list[RuleDefinition] = [
    RuleDefinition("GEN-001", "主键/业务键非空", "完整性", "high",
                   "源系统补全或排除无效记录", "信息中心/厂商", "无效记录可能污染关联和统计", rule_gen_001),
    RuleDefinition("GEN-002", "业务唯一键唯一", "唯一性", "high",
                   "人工复核、合并或修正唯一键", "信息中心/病案室", "重复主索引会导致患者数据错配", rule_gen_002),
    RuleDefinition("GEN-003", "外键关联完整性", "完整性", "high",
                   "补全关联或修复源数据", "信息中心", "跨系统关联分析会丢失记录", rule_gen_003),
    RuleDefinition("GEN-004", "核心日期非空", "完整性", "high",
                   "补录或标记缺失原因", "业务科室", "无法判断就诊、手术或随访时间", rule_gen_004),
    RuleDefinition("GEN-005", "日期逻辑", "有效性", "high",
                   "修正日期或退回病案室", "病案室/信息中心", "时间逻辑错误会影响指标和支付", rule_gen_005),
    RuleDefinition("GEN-006", "出生日期与就诊逻辑", "有效性", "high",
                   "修正出生日期或患者关联", "信息中心", "年龄和人群分析会失真", rule_gen_006),
    RuleDefinition("GEN-007", "编码格式校验", "有效性", "high",
                   "病案室修正编码", "病案室", "编码异常影响医保和科研分组", rule_gen_007),
    RuleDefinition("GEN-008", "字典值域校验", "有效性", "medium",
                   "映射到标准值或补字典", "信息中心", "口径不一致导致统计偏差", rule_gen_008),
    RuleDefinition("GEN-009", "名称/编码归一", "一致性", "medium",
                   "建立主数据/别名映射", "药剂科/检验科", "同名异码会低估或高估使用量", rule_gen_009),
    RuleDefinition("GEN-010", "数值范围校验", "有效性", "medium",
                   "核对原始报告或单位", "检验科/护理部", "异常值可能污染临床和科研分析", rule_gen_010),
    RuleDefinition("GEN-011", "单位一致性", "一致性", "high",
                   "建立单位映射并回刷", "检验科", "单位混用会导致结果不可比", rule_gen_011),
    RuleDefinition("GEN-012", "参考区间完整性", "完整性", "medium",
                   "补参考区间或标记不适用", "检验科", "无法判断检验结果是否异常", rule_gen_012),
    RuleDefinition("GEN-013", "重复业务记录", "唯一性", "medium",
                   "去重或确认多次记录", "信息中心/业务科室", "重复记录会放大业务量", rule_gen_013),
    RuleDefinition("GEN-014", "关键字段缺失/空值率", "完整性", "medium",
                   "补全或标记缺失原因", "业务科室", "关键分析字段不可用", rule_gen_014),
    RuleDefinition("GEN-015", "数据更新及时性", "及时性", "medium",
                   "检查 ETL/接口/文件到达", "信息中心", "数据可能已断更", rule_gen_015),
    RuleDefinition("GEN-016", "跨表诊断一致性", "一致性", "high",
                   "确认口径并修正", "病案室/信息中心", "HIS 与病案首页口径不一致", rule_gen_016),
    RuleDefinition("GEN-017", "费用总额 vs 明细", "一致性", "high",
                   "对账并修正", "医保办/财务", "费用对账差异会影响结算", rule_gen_017),
    RuleDefinition("GEN-018", "敏感字段识别", "合规", "high",
                   "纳入分级、脱敏和授权", "信息中心/合规", "敏感数据可能未纳入治理", rule_gen_018),
    RuleDefinition("GEN-019", "脱敏状态校验", "合规", "high",
                   "执行脱敏或禁止导出", "信息中心/合规", "敏感样例可能泄露", rule_gen_019),
    RuleDefinition("GEN-020", "数据量突变/断更", "及时性", "medium",
                   "检查采集/源系统", "信息中心", "数据量突变可能意味着采集故障", rule_gen_020),
]


RULE_BY_ID = {rule.id: rule for rule in RULES}
