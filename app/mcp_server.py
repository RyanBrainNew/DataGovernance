"""澄源体检包的 MCP 服务。

stdio（默认）：
    python -m app.mcp_server

本机 HTTP（给内部助手或其他 agent 用）：
    python -m app.mcp_server --http --port 8766

所有写操作都会进入项目审计，actor 默认为 "MCP Agent"。
"""

from __future__ import annotations

import json
import sys

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import ValidationError

from app import config
from app.agent_service import (
    AgentService,
    AgentSessionRepository,
    ConfirmationRepository,
    ToolTraceRepository,
)
from app.catalog import (
    CATALOG_VERSION,
    DATA_MODES,
    HOSPITAL_LEVELS,
    SCOPE_LIMITS,
    SYSTEMS,
)
from app.db import Database
from app.errors import AppError
from app.repository import ProjectRepository
from app.report import ReportRepository
from app.rule_engine import rule_catalog
from app.rules import RULE_CATALOG_VERSION
from app.scan_repository import ScanRepository
from app.schemas import (
    ConfirmAssetsRequest,
    FindingUpdate,
    ProjectCreate,
    ProjectUpdate,
    ScanCreate,
    SourceCreate,
)
from app.source_repository import SourceRepository


server = MCPServer(
    "checkup",
    title="澄源 · 医院数据治理体检",
    version=config.APP_VERSION,
    instructions=(
        "你是医院数据治理体检包的接入助手。先用 get_platform_manifest 了解可用系统、"
        "医院级别和范围阈值；再向用户收集医院名称、级别、负责人、起止日期、数据模式、"
        "系统范围和核心表数量。写入前必须复述将创建/修改的项目与范围，得到用户明确确认。"
        "如果范围超出 5 个系统、50–100 张表或 2 周，先解释影响，再让用户决定是否继续。"
        "接入数据时优先使用 prepare_source_import 生成脱敏预览、字段建议和 "
        "confirmation_id；用户明确确认后再 commit_source_import。"
        "预览结果不能当作已落库；确认单绑定 actor、内容和过期时间，只能使用一次。"
        "资产确认后再 run_checkup_scan，读取 list_findings 和 get_finding 解释问题；"
        "规则只能来自 get_rule_catalog，不能编造规则或直接生成 Finding。"
        "不要编造医院数据；不要替用户确认；不要绕过工具直接声称已创建。"
    ),
)

_database = Database(config.db_path())
_database.migrate()
_repo = ProjectRepository(_database)
_sources = SourceRepository(_database)
_confirmations = ConfirmationRepository(_database)
_traces = ToolTraceRepository(_database)
_sessions = AgentSessionRepository(_database)
_agent = AgentService(
    _database, _repo, _sources, _confirmations, _traces, _sessions
)
_scans = ScanRepository(_database, _sources)
_reports = ReportRepository(_database, _scans)


def _guard(call):
    try:
        return call()
    except AppError as exc:
        raise ToolError(f"[{exc.code}] {exc.message}") from exc
    except ValidationError as exc:
        messages = []
        for error in exc.errors():
            location = ".".join(str(part) for part in error["loc"] if part != "body")
            message = error["msg"].removeprefix("Value error, ")
            messages.append(f"{location}: {message}" if location else message)
        raise ToolError("；".join(messages)) from exc


@server.tool(description="返回体检包的系统目录、医院级别、数据模式和范围阈值。接入前先调用。")
def get_platform_manifest() -> dict:
    return {
        "product": "澄源 · 医院数据治理体检包",
        "version": config.APP_VERSION,
        "rule_catalog_version": CATALOG_VERSION,
        "hospital_levels": list(HOSPITAL_LEVELS),
        "data_modes": list(DATA_MODES),
        "systems": list(SYSTEMS),
        "scope_limits": SCOPE_LIMITS,
        "workflow": [
            "收集医院、级别、负责人、周期、数据模式和系统范围",
            "创建 draft 项目并展示范围提示",
            "用户确认后 activate，范围冻结",
            "prepare_source_import 生成预览与 confirmation_id",
            "用户确认后 commit_source_import 写入资产",
            "run_checkup_scan 执行规则，list_findings 查看问题，后续报告",
        ],
        "data_access": {
            "source_types": ["file", "directory", "sftp"],
            "preview_rows": 20,
            "supported_files": [".csv", ".tsv", ".txt", ".xlsx", ".xlsm", ".xls"],
            "encodings": ["utf-8", "utf-8-sig", "gb18030"],
        },
    }


@server.tool(description="按医院名称、项目编号或负责人搜索体检项目。")
def list_projects(
    query: str = "",
    status: str | None = None,
    limit: int = 20,
) -> dict:
    if status not in (None, "draft", "active", "archived"):
        raise ToolError("status 只能是 draft、active、archived 或省略")
    items, total, stats = _repo.list(query.strip(), status, max(1, min(limit, 100)), 0)
    return {"items": items, "total": total, "stats": stats}


@server.tool(description="读取单个体检项目的完整信息，包括范围快照、范围提示和状态。")
def get_project(project_id: str) -> dict:
    return _guard(lambda: _repo.get(project_id))


@server.tool(
    description=(
        "创建体检项目草稿。必须收集医院名称、级别、负责人、起止日期、数据模式、"
        "系统编码列表和核心表数量；创建前先向用户复述并确认。"
    )
)
def create_checkup_project(
    hospital_name: str,
    hospital_level: str,
    owner: str,
    start_date: str,
    end_date: str,
    data_mode: str,
    systems: list[str],
    table_budget: int,
    notes: str = "",
    actor: str = "MCP Agent",
) -> dict:
    payload = _guard(
        lambda: ProjectCreate.model_validate(
            {
                "hospital_name": hospital_name,
                "hospital_level": hospital_level,
                "owner": owner,
                "start_date": start_date,
                "end_date": end_date,
                "data_mode": data_mode,
                "systems": systems,
                "table_budget": table_budget,
                "notes": notes,
            }
        )
    )
    return _guard(lambda: _repo.create(payload, actor))


@server.tool(description="修改项目草稿的字段；启动后只能修改负责人、结束日期和备注。")
def update_checkup_project(
    project_id: str,
    hospital_name: str | None = None,
    hospital_level: str | None = None,
    owner: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    data_mode: str | None = None,
    systems: list[str] | None = None,
    table_budget: int | None = None,
    notes: str | None = None,
    actor: str = "MCP Agent",
) -> dict:
    changes = {
        key: value
        for key, value in {
            "hospital_name": hospital_name,
            "hospital_level": hospital_level,
            "owner": owner,
            "start_date": start_date,
            "end_date": end_date,
            "data_mode": data_mode,
            "systems": systems,
            "table_budget": table_budget,
            "notes": notes,
        }.items()
        if value is not None
    }
    payload = _guard(lambda: ProjectUpdate.model_validate(changes))
    return _guard(lambda: _repo.update(project_id, payload, actor))


@server.tool(
    description=(
        "启动体检项目并冻结范围。如果项目有范围提示，必须由用户确认后传入 "
        "acknowledge_warnings=true。"
    )
)
def activate_checkup_project(
    project_id: str,
    acknowledge_warnings: bool = False,
    actor: str = "MCP Agent",
) -> dict:
    return _guard(lambda: _repo.activate(project_id, actor, acknowledge_warnings))


@server.tool(description="归档体检项目，归档后只读。")
def archive_checkup_project(project_id: str, actor: str = "MCP Agent") -> dict:
    return _guard(lambda: _repo.archive(project_id, actor))


@server.tool(description="读取项目的审计事件，按时间倒序。")
def get_project_audit(project_id: str) -> dict:
    return {"items": _guard(lambda: _repo.audit_events(project_id))}


@server.tool(
    description=(
        "登记文件、目录或 SFTP 数据源。只保存访问方式和元数据，不保存密码或原始样例；"
        "项目必须已启动。SFTP 密码通过 credential_env 指向环境变量。"
    )
)
def register_file_source(
    project_id: str,
    name: str,
    source_type: str,
    path: str,
    system: str = "",
    owner: str = "",
    sftp_host: str = "",
    sftp_port: int = 22,
    sftp_username: str = "",
    credential_env: str = "",
    private_key_path: str = "",
    actor: str = "MCP Agent",
) -> dict:
    payload = _guard(
        lambda: SourceCreate.model_validate(
            {
                "name": name,
                "source_type": source_type,
                "path": path,
                "system": system,
                "owner": owner,
                "sftp_host": sftp_host,
                "sftp_port": sftp_port,
                "sftp_username": sftp_username,
                "credential_env": credential_env,
                "private_key_path": private_key_path,
            }
        )
    )
    return _guard(lambda: _sources.create(project_id, payload, actor))


@server.tool(description="列出项目下的数据源、状态和已确认资产数量。")
def list_sources(
    project_id: str,
    query: str = "",
    status: str | None = None,
    limit: int = 20,
) -> dict:
    items, total = _guard(
        lambda: _sources.list_sources(
            project_id, query.strip(), status, max(1, min(limit, 100)), 0
        )
    )
    return {"items": items, "total": total}


@server.tool(description="读取单个数据源的配置、状态和接入错误。")
def get_source(project_id: str, source_id: str) -> dict:
    return _guard(lambda: _sources.get_source(project_id, source_id))


@server.tool(
    description=(
        "预览数据源前 20 行，返回编码、分隔符、字段类型和脱敏样例；"
        "同时返回一次性 preview_token，供确认资产时使用。预览结果不落库。"
    )
)
def preview_source(
    project_id: str,
    source_id: str,
    relative_path: str = "",
    sheet_name: str = "",
    limit: int = 20,
    actor: str = "MCP Agent",
) -> dict:
    return _guard(
        lambda: _sources.preview(
            project_id,
            source_id,
            relative_path.strip(),
            sheet_name.strip(),
            max(1, min(limit, 20)),
            actor,
        )
    )


@server.tool(
    description=(
        "根据字段名给出医疗标准字段、业务域、敏感级别和建议置信度；"
        "只做建议，不落库，低置信度字段需要人工确认。"
    )
)
def suggest_field_mapping(
    project_id: str,
    source_id: str,
    relative_path: str = "",
    sheet_name: str = "",
) -> dict:
    return _guard(
        lambda: _sources.mapping(
            project_id, source_id, relative_path.strip(), sheet_name.strip()
        )
    )


@server.tool(
    description=(
        "两阶段接入的第一步：登记数据源并生成真实预览、资产建议和 confirmation_id。"
        "该工具不会创建 Asset、Field，也不会启动扫描或报告。SFTP 仅接收环境变量名，"
        "不接受明文密码。"
    )
)
def prepare_source_import(
    project_id: str,
    name: str,
    source_type: str,
    path: str,
    system: str = "",
    owner: str = "",
    sftp_host: str = "",
    sftp_port: int = 22,
    sftp_username: str = "",
    credential_env: str = "",
    private_key_path: str = "",
    relative_path: str = "",
    sheet_name: str = "",
    limit: int = 20,
    actor: str = "MCP Agent",
) -> dict:
    source = _guard(
        lambda: SourceCreate.model_validate(
            {
                "name": name,
                "source_type": source_type,
                "path": path,
                "system": system,
                "owner": owner,
                "sftp_host": sftp_host,
                "sftp_port": sftp_port,
                "sftp_username": sftp_username,
                "credential_env": credential_env,
                "private_key_path": private_key_path,
                "relative_path": relative_path,
                "sheet_name": sheet_name,
                "limit": limit,
            }
        )
    )
    payload = source.model_dump() | {
        "relative_path": relative_path,
        "sheet_name": sheet_name,
        "limit": max(1, min(limit, 20)),
    }
    return _guard(lambda: _agent.prepare_source(project_id, payload, actor))


@server.tool(
    description=(
        "两阶段接入的第二步：使用 prepare_source_import 返回的 confirmation_id 写入资产。"
        "confirmation_id 绑定 actor、预览内容和过期时间，只能使用一次。"
    )
)
def commit_source_import(
    confirmation_id: str,
    actor: str = "MCP Agent",
) -> dict:
    return _guard(lambda: _agent.commit_source_import(confirmation_id, actor))


@server.tool(description="读取确认单状态、摘要和过期时间，不返回内部预览令牌。")
def get_agent_confirmation(confirmation_id: str) -> dict:
    confirmation = _guard(lambda: _confirmations.get(confirmation_id))
    return _agent._public_confirmation(confirmation)


@server.tool(
    description=(
        "把用户确认后的资产和字段写入项目。必须携带 preview_source 返回的 "
        "preview_token；同一令牌只能使用一次。"
    )
)
def confirm_source_assets(
    project_id: str,
    source_id: str,
    preview_token: str,
    assets: list[dict],
    actor: str = "MCP Agent",
) -> dict:
    payload = _guard(
        lambda: ConfirmAssetsRequest.model_validate(
            {"preview_token": preview_token, "assets": assets}
        )
    )
    return _guard(lambda: _sources.confirm(project_id, source_id, payload, actor))


@server.tool(description="搜索项目资产，支持来源、业务域和敏感级别筛选。")
def list_assets(
    project_id: str,
    query: str = "",
    source_id: str = "",
    domain: str = "",
    sensitivity_level: str = "",
    limit: int = 20,
) -> dict:
    items, total, stats = _guard(
        lambda: _sources.list_assets(
            project_id,
            query.strip(),
            source_id.strip(),
            domain.strip(),
            sensitivity_level.strip(),
            max(1, min(limit, 100)),
            0,
        )
    )
    return {"items": items, "total": total, "stats": stats}


@server.tool(description="读取单个资产的字段、类型、敏感级别和脱敏样例。")
def get_asset(project_id: str, asset_id: str) -> dict:
    return _guard(lambda: _sources.get_asset(project_id, asset_id))


@server.tool(description="返回规则目录 v0.1 的 20 条通用规则及严重级别、建议责任人和整改建议。")
def get_rule_catalog() -> dict:
    return {"version": RULE_CATALOG_VERSION, "items": rule_catalog()}


@server.tool(
    description=(
        "对已确认资产执行规则扫描。默认执行全部 20 条 GEN 规则；"
        "返回扫描编号、状态、资产数、字段数、问题数和耗时。"
    )
)
def run_checkup_scan(
    project_id: str,
    rule_ids: list[str] | None = None,
    actor: str = "MCP Agent",
) -> dict:
    payload = _guard(lambda: ScanCreate.model_validate({"rule_ids": rule_ids}))
    return _guard(lambda: _scans.run_now(project_id, payload.rule_ids, actor))


@server.tool(description="列出项目的扫描历史。")
def list_checkup_scans(project_id: str, limit: int = 20) -> dict:
    items, total = _guard(
        lambda: _scans.list_scans(project_id, max(1, min(limit, 100)), 0)
    )
    return {"items": items, "total": total}


@server.tool(description="读取单次扫描的摘要、规则状态统计和错误。")
def get_checkup_scan(project_id: str, scan_id: str) -> dict:
    return _guard(lambda: _scans.get_scan(project_id, scan_id))


@server.tool(description="重试失败或部分完成的扫描，返回新的扫描编号。")
def retry_checkup_scan(project_id: str, scan_id: str, actor: str = "MCP Agent") -> dict:
    return _guard(lambda: _scans.retry(project_id, scan_id, actor))


@server.tool(description="读取单次扫描中每条规则的 pass/fail/not_applicable/error 状态。")
def get_scan_rule_runs(project_id: str, scan_id: str) -> dict:
    return {"items": _guard(lambda: _scans.list_rule_runs(project_id, scan_id))}


@server.tool(
    description=(
        "搜索扫描问题。可按扫描、严重级别、状态和规则筛选；"
        "返回问题证据、影响、整改建议和责任人。"
    )
)
def list_findings(
    project_id: str,
    scan_id: str = "",
    severity: str = "",
    status: str = "",
    rule_id: str = "",
    system: str = "",
    query: str = "",
    limit: int = 50,
) -> dict:
    items, total, stats = _guard(
        lambda: _scans.list_findings(
            project_id, scan_id, severity, status, rule_id, query,
            max(1, min(limit, 200)), 0, "1", system,
        )
    )
    return {"items": items, "total": total, "stats": stats}


@server.tool(description="读取单条问题的完整证据、影响、整改建议和状态。")
def get_finding(project_id: str, finding_id: str) -> dict:
    return _guard(lambda: _scans.get_finding(project_id, finding_id))


@server.tool(
    description=(
        "更新问题状态、责任人、截止日期或备注。允许的状态为 "
        "pending/confirmed/false_positive/remediated/verified；"
        "标记误报必须提供 false_positive_reason。状态变化会写审计和历史。"
    )
)
def update_finding(
    project_id: str,
    finding_id: str,
    status: str | None = None,
    owner: str | None = None,
    due_date: str | None = None,
    false_positive_reason: str = "",
    note: str = "",
    actor: str = "MCP Agent",
) -> dict:
    payload = _guard(lambda: FindingUpdate.model_validate({
        "status": status,
        "owner": owner,
        "due_date": due_date,
        "false_positive_reason": false_positive_reason,
        "note": note,
    }))
    return _guard(
        lambda: _scans.update_finding(project_id, finding_id, payload, actor)
    )


@server.tool(description="读取问题的状态变更历史、责任人和备注。")
def list_finding_events(project_id: str, finding_id: str) -> dict:
    return {"items": _guard(
        lambda: _scans.list_finding_events(project_id, finding_id)
    )}


@server.tool(
    description=(
        "返回报告正文与附录的问题选择：正文只含已确认问题和待确认的高优先级问题，"
        "其余进入附录。"
    )
)
def get_report_selection(project_id: str) -> dict:
    return _guard(lambda: _scans.report_selection(project_id))


@server.tool(
    description=(
        "为已完成的扫描生成 3 页执行报告 + 完整问题附录，并导出内嵌中文字体的 PDF。"
        "不传 scan_id 时使用最近一次扫描。"
    )
)
def generate_checkup_report(
    project_id: str,
    scan_id: str = "",
    actor: str = "MCP Agent",
) -> dict:
    return _guard(lambda: _reports.generate(project_id, scan_id, actor))


@server.tool(description="列出项目的历史报告及状态。")
def list_checkup_reports(project_id: str, limit: int = 20) -> dict:
    return _guard(lambda: _reports.list(project_id, "1", max(1, min(limit, 100))))


@server.tool(description="读取单份报告的摘要、扫描编号、规则版本和文件路径。")
def get_checkup_report(project_id: str, report_id: str) -> dict:
    return _guard(lambda: _reports.get(project_id, report_id))


@server.tool(description="重试失败的 PDF 报告生成，返回新的报告编号。")
def retry_checkup_report(project_id: str, report_id: str, actor: str = "MCP Agent") -> dict:
    return _guard(lambda: _reports.retry(project_id, report_id, actor))


@server.tool(description="查询本地审计事件，可按实体类型/编号过滤。")
def list_audit_events(
    entity_type: str = "",
    entity_id: str = "",
    limit: int = 100,
) -> dict:
    clauses = ["tenant_id = ?"]
    params: list[object] = ["1"]
    if entity_type:
        clauses.append("entity_type = ?")
        params.append(entity_type)
    if entity_id:
        clauses.append("entity_id = ?")
        params.append(entity_id)
    conn = _database.connect()
    try:
        rows = conn.execute(
            f"SELECT * FROM audit_events WHERE {' AND '.join(clauses)} "
            "ORDER BY id DESC LIMIT ?",
            [*params, max(1, min(limit, 500))],
        ).fetchall()
    finally:
        conn.close()
    return {
        "items": [
            {
                "id": row["id"],
                "entity_type": row["entity_type"],
                "entity_id": row["entity_id"],
                "action": row["action"],
                "actor": row["actor"],
                "detail": json.loads(row["detail_json"] or "{}"),
                "created_at": row["created_at"],
            }
            for row in rows
        ]
    }


@server.resource("checkup://projects", name="体检项目列表", mime_type="application/json")
def projects_resource() -> str:
    items, total, stats = _repo.list(limit=100)
    return json.dumps({"items": items, "total": total, "stats": stats}, ensure_ascii=False)


@server.resource(
    "checkup://projects/{project_id}",
    name="体检项目详情",
    mime_type="application/json",
)
def project_resource(project_id: str) -> str:
    return json.dumps(_repo.get(project_id), ensure_ascii=False)


@server.resource("checkup://catalog", name="体检系统目录", mime_type="application/json")
def catalog_resource() -> str:
    return json.dumps(
        {
            "catalog_version": CATALOG_VERSION,
            "systems": list(SYSTEMS),
            "scope_limits": SCOPE_LIMITS,
        },
        ensure_ascii=False,
    )


@server.prompt(
    name="hospital-checkup-intake",
    description="用对话方式完成一家医院的数据治理体检接入。",
)
def hospital_checkup_intake() -> str:
    return (
        "请以接入助手身份开始对话。第一步只问三件事：医院名称与级别、这次最想解决的"
        "数据问题、手上有哪些数据（系统、CSV/Excel/SFTP、是否只读账号）。"
        "拿到信息后调用 get_platform_manifest，给出建议的 5 个系统与表数量范围；"
        "用户确认后再调用 create_checkup_project。创建后展示项目编号、范围提示和下一步；"
        "项目启动后，优先用 prepare_source_import 展示脱敏预览、字段建议并生成确认单，"
        "用户确认后再 commit_source_import。"
    )


def main() -> None:
    if "--http" in sys.argv:
        port = 8766
        if "--port" in sys.argv:
            port = int(sys.argv[sys.argv.index("--port") + 1])
        server.run("streamable-http", host="127.0.0.1", port=port)
    else:
        server.run("stdio")


if __name__ == "__main__":
    main()
