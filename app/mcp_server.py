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
from app.schemas import ProjectCreate, ProjectUpdate


server = MCPServer(
    "checkup",
    title="澄源 · 医院数据治理体检",
    version=config.APP_VERSION,
    instructions=(
        "你是医院数据治理体检包的接入助手。先用 get_platform_manifest 了解可用系统、"
        "医院级别和范围阈值；再向用户收集医院名称、级别、负责人、起止日期、数据模式、"
        "系统范围和核心表数量。写入前必须复述将创建/修改的项目与范围，得到用户明确确认。"
        "如果范围超出 5 个系统、50–100 张表或 2 周，先解释影响，再让用户决定是否继续。"
        "不要编造医院数据；不要替用户确认；不要绕过工具直接声称已创建。"
    ),
)

_database = Database(config.db_path())
_database.migrate()
_repo = ProjectRepository(_database)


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
            "后续接入数据源、扫描、问题分析和报告",
        ],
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
        "用户确认后再调用 create_checkup_project。创建后展示项目编号、范围提示和下一步。"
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
