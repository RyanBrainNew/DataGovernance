from __future__ import annotations

from datetime import date


CATALOG_VERSION = "v0.1"

SYSTEMS: tuple[dict[str, str], ...] = (
    {"code": "HIS", "name": "HIS 医院信息系统", "domain": "临床"},
    {"code": "EMR", "name": "EMR 电子病历", "domain": "临床"},
    {"code": "LIS", "name": "LIS 检验系统", "domain": "检验"},
    {"code": "PACS", "name": "PACS / RIS 影像", "domain": "影像"},
    {"code": "HDR", "name": "病案首页", "domain": "病案"},
    {"code": "YB", "name": "医保结算", "domain": "医保"},
    {"code": "AIMS", "name": "手术麻醉系统", "domain": "临床"},
    {"code": "PATH", "name": "病理系统", "domain": "临床"},
    {"code": "FU", "name": "随访系统", "domain": "科研"},
    {"code": "PE", "name": "体检系统", "domain": "运营"},
    {"code": "ECG", "name": "心电系统", "domain": "影像"},
    {"code": "US", "name": "超声系统", "domain": "影像"},
    {"code": "ENDO", "name": "内镜系统", "domain": "影像"},
    {"code": "BLOOD", "name": "输血系统", "domain": "临床"},
    {"code": "DRUG", "name": "药品系统", "domain": "临床"},
    {"code": "CONS", "name": "耗材系统", "domain": "运营"},
    {"code": "NUR", "name": "护理系统", "domain": "临床"},
    {"code": "ESB", "name": "集成平台", "domain": "临床"},
)

SYSTEM_BY_CODE = {system["code"]: system for system in SYSTEMS}

HOSPITAL_LEVELS: tuple[str, ...] = ("三级甲等", "三级乙等", "二级甲等", "二级乙等", "其他")

DATA_MODES: tuple[dict[str, str], ...] = (
    {"value": "database", "label": "数据库只读"},
    {"value": "file", "label": "文件 / SFTP"},
    {"value": "mixed", "label": "数据库 + 文件"},
)
DATA_MODE_LABELS = {mode["value"]: mode["label"] for mode in DATA_MODES}

SCOPE_LIMITS = {
    "max_systems": 5,
    "min_tables": 50,
    "max_tables": 100,
    "max_days": 14,
}


def resolve_system(code: str) -> dict[str, str]:
    return SYSTEM_BY_CODE.get(code, {"code": code, "name": code, "domain": "其他"})


def scope_warnings(
    system_codes: list[str],
    table_budget: int,
    start_date: date | None = None,
    end_date: date | None = None,
) -> list[dict[str, str]]:
    warnings: list[dict[str, str]] = []
    system_count = len(system_codes)
    if system_count > SCOPE_LIMITS["max_systems"]:
        warnings.append(
            {
                "code": "SYSTEMS_OVER_LIMIT",
                "message": f"已选择 {system_count} 个系统，超过体检包标准范围 "
                f"{SCOPE_LIMITS['max_systems']} 个。建议先收敛到核心系统，再在第二阶段扩展。",
            }
        )
    if table_budget < SCOPE_LIMITS["min_tables"]:
        warnings.append(
            {
                "code": "TABLES_BELOW_MIN",
                "message": f"核心表数量 {table_budget} 张，低于标准范围 "
                f"{SCOPE_LIMITS['min_tables']}–{SCOPE_LIMITS['max_tables']} 张。"
                "范围过小可能不足以形成全院结论。",
            }
        )
    if table_budget > SCOPE_LIMITS["max_tables"]:
        warnings.append(
            {
                "code": "TABLES_ABOVE_MAX",
                "message": f"核心表数量 {table_budget} 张，超过标准范围 "
                f"{SCOPE_LIMITS['min_tables']}–{SCOPE_LIMITS['max_tables']} 张。"
                "2 周内可能无法完成稳定交付。",
            }
        )
    if start_date and end_date:
        duration = (end_date - start_date).days + 1
        if duration > SCOPE_LIMITS["max_days"]:
            warnings.append(
                {
                    "code": "DURATION_OVER_LIMIT",
                    "message": f"项目周期 {duration} 天，超过标准 2 周。"
                    "固定周期是体检包控制交付成本的前提。",
                }
            )
    return warnings

