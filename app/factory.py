from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app import config
from app.agent_service import (
    AgentService,
    AgentSessionRepository,
    ConfirmationRepository,
    ToolTraceRepository,
)
from app.api import router
from app.db import Database
from app.delivery import DeliveryRepository
from app.logging_setup import configure_logging
from app.errors import AppError
from app.repository import ProjectRepository
from app.report import ReportRepository
from app.scan_repository import ScanRepository
from app.schemas import FIELD_LABELS
from app.source_repository import SourceRepository
from app.workbench import WorkbenchRepository


def create_app(
    db_path: Path | str | None = None,
    internal_token: str | None = None,
) -> FastAPI:
    configure_logging()
    app = FastAPI(title=config.APP_NAME, version=config.APP_VERSION, docs_url="/api/docs")
    database = Database(db_path or config.db_path())
    database.migrate()
    app.state.db = database
    app.state.projects = ProjectRepository(database)
    app.state.sources = SourceRepository(database)
    app.state.scans = ScanRepository(database, app.state.sources)
    app.state.reports = ReportRepository(database, app.state.scans)
    app.state.deliveries = DeliveryRepository(database, app.state.reports)
    confirmations = ConfirmationRepository(database)
    traces = ToolTraceRepository(database)
    sessions = AgentSessionRepository(database)
    app.state.agent = AgentService(
        database,
        app.state.projects,
        app.state.sources,
        confirmations,
        traces,
        sessions,
    )
    app.state.workbench = WorkbenchRepository(
        database,
        app.state.projects,
        app.state.sources,
        app.state.scans,
        app.state.reports,
        app.state.deliveries,
        app.state.agent,
    )
    expected_token = config.internal_token() if internal_token is None else internal_token

    if expected_token:

        @app.middleware("http")
        async def check_internal_token(request: Request, call_next):
            path = request.url.path
            if (
                path.startswith("/api")
                and path != "/api/health"
                and not path.startswith("/api/delivery/")
            ):
                if request.headers.get("X-Checkup-Internal-Token") != expected_token:
                    return JSONResponse(
                        status_code=401,
                        content={
                            "error": {
                                "code": "UNAUTHORIZED",
                                "message": "缺少或错误的内部服务令牌",
                            }
                        },
                    )
            return await call_next(request)

    app.include_router(router)

    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "detail": exc.detail,
                }
            },
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_: Request, exc: RequestValidationError):
        fields: dict[str, str] = {}
        general: list[str] = []
        for error in exc.errors():
            location = [part for part in error["loc"] if part not in ("body", "query", "path")]
            message = error["msg"].removeprefix("Value error, ")
            if location:
                fields.setdefault(str(location[0]), message)
            else:
                general.append(message)
        labels = [FIELD_LABELS.get(key, key) for key in fields]
        if general:
            message = "；".join(general)
        elif labels:
            message = f"请检查：{'、'.join(labels)}"
        else:
            message = "请检查提交内容"
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": message,
                    "fields": fields,
                }
            },
        )

    assets = config.WEB_DIR / "assets"
    if assets.is_dir():
        app.mount("/assets", StaticFiles(directory=assets), name="assets")
    if config.PROTOTYPE_DIR.is_dir():
        app.mount(
            "/prototype",
            StaticFiles(directory=config.PROTOTYPE_DIR, html=True),
            name="prototype",
        )

    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(config.WEB_DIR / "index.html")

    @app.get("/agent", include_in_schema=False)
    def agent_page():
        return FileResponse(config.WEB_DIR / "agent.html")

    @app.get("/read/{token}", include_in_schema=False)
    def delivery_page(token: str):
        page = config.WEB_DIR / "delivery.html"
        if not page.is_file():
            return JSONResponse(
                status_code=404,
                content={"error": {"code": "DELIVERY_PAGE_NOT_FOUND", "message": "客户报告页不存在"}},
            )
        return FileResponse(page, media_type="text/html")

    return app

