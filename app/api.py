from __future__ import annotations

import json
from urllib.parse import unquote

from fastapi import APIRouter, Depends, Header, Query, Request
from fastapi.responses import FileResponse, HTMLResponse

from app.agent_service import AgentService
from app.catalog import (
    CATALOG_VERSION,
    DATA_MODES,
    HOSPITAL_LEVELS,
    SCOPE_LIMITS,
    SYSTEMS,
)
from app.delivery import DeliveryRepository
from app.repository import ProjectRepository
from app.report import ReportRepository
from app.rule_engine import rule_catalog
from app.rules import RULE_CATALOG_VERSION
from app.scan_repository import ScanRepository
from app.schemas import (
    ActivateRequest,
    AgentMessageRequest,
    AgentPrepareRequest,
    AgentSessionCreate,
    ConfirmAssetsRequest,
    DeliveryConfirm,
    FindingUpdate,
    ProjectCreate,
    ProjectUpdate,
    ReportCreate,
    ScanCreate,
    SourceCreate,
    SourceMappingRequest,
    SourcePreviewRequest,
)
from app.source_repository import SourceRepository
from app.workbench import WorkbenchRepository


router = APIRouter(prefix="/api")


def get_repo(request: Request) -> ProjectRepository:
    return request.app.state.projects


def get_source_repo(request: Request) -> SourceRepository:
    return request.app.state.sources


def get_scan_repo(request: Request) -> ScanRepository:
    return request.app.state.scans


def get_report_repo(request: Request) -> ReportRepository:
    return request.app.state.reports


def get_delivery_repo(request: Request) -> DeliveryRepository:
    return request.app.state.deliveries


def get_agent_service(request: Request) -> AgentService:
    return request.app.state.agent


def get_workbench_repo(request: Request) -> WorkbenchRepository:
    return request.app.state.workbench


def get_actor(
    x_operator: str | None = Header(default=None),
    x_actor: str | None = Header(default=None),
) -> str:
    raw = x_actor or x_operator
    if not raw:
        return "交付负责人"
    actor = unquote(raw).strip()
    return actor[:80] or "交付负责人"


def get_tenant_id(x_tenant_id: str | None = Header(default=None)) -> str:
    value = (x_tenant_id or "1").strip()
    return value if value.isdigit() and len(value) <= 20 else "1"


@router.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "checkup", "version": "0.1.0"}


@router.get("/meta")
def meta() -> dict:
    return {
        "catalog_version": CATALOG_VERSION,
        "hospital_levels": list(HOSPITAL_LEVELS),
        "data_modes": list(DATA_MODES),
        "systems": list(SYSTEMS),
        "scope_limits": SCOPE_LIMITS,
    }


@router.get("/projects")
def list_projects(
    q: str = Query(default="", max_length=80),
    status: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    repo: ProjectRepository = Depends(get_repo),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    if status not in (None, "draft", "active", "archived"):
        status = None
    items, total, stats = repo.list(q.strip(), status, limit, offset, tenant_id)
    return {"items": items, "total": total, "stats": stats, "limit": limit, "offset": offset}


@router.post("/projects", status_code=201)
def create_project(
    payload: ProjectCreate,
    repo: ProjectRepository = Depends(get_repo),
    actor: str = Depends(get_actor),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return repo.create(payload, actor, tenant_id)


@router.get("/projects/{project_id}")
def get_project(
    project_id: str,
    repo: ProjectRepository = Depends(get_repo),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return repo.get(project_id, tenant_id)


@router.patch("/projects/{project_id}")
@router.put("/projects/{project_id}")
def update_project(
    project_id: str,
    payload: ProjectUpdate,
    repo: ProjectRepository = Depends(get_repo),
    actor: str = Depends(get_actor),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return repo.update(project_id, payload, actor, tenant_id)


@router.post("/projects/{project_id}/activate")
def activate_project(
    project_id: str,
    payload: ActivateRequest,
    repo: ProjectRepository = Depends(get_repo),
    actor: str = Depends(get_actor),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return repo.activate(project_id, actor, payload.acknowledge_warnings, tenant_id)


@router.post("/projects/{project_id}/archive")
def archive_project(
    project_id: str,
    repo: ProjectRepository = Depends(get_repo),
    actor: str = Depends(get_actor),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return repo.archive(project_id, actor, tenant_id)


@router.get("/projects/{project_id}/audit")
def project_audit(
    project_id: str,
    repo: ProjectRepository = Depends(get_repo),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return {"items": repo.audit_events(project_id, tenant_id)}


@router.get("/projects/{project_id}/workbench")
def project_workbench(
    project_id: str,
    repo: WorkbenchRepository = Depends(get_workbench_repo),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return repo.get(project_id, tenant_id)


@router.get("/projects/{project_id}/sources")
def list_sources(
    project_id: str,
    q: str = Query(default="", max_length=80),
    status: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    repo: SourceRepository = Depends(get_source_repo),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    items, total = repo.list_sources(
        project_id, q.strip(), status, limit, offset, tenant_id
    )
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.post("/projects/{project_id}/sources", status_code=201)
def create_source(
    project_id: str,
    payload: SourceCreate,
    repo: SourceRepository = Depends(get_source_repo),
    actor: str = Depends(get_actor),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return repo.create(project_id, payload, actor, tenant_id)


@router.get("/projects/{project_id}/sources/{source_id}")
def get_source(
    project_id: str,
    source_id: str,
    repo: SourceRepository = Depends(get_source_repo),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return repo.get_source(project_id, source_id, tenant_id)


@router.post("/projects/{project_id}/sources/{source_id}/preview")
def preview_source(
    project_id: str,
    source_id: str,
    payload: SourcePreviewRequest,
    repo: SourceRepository = Depends(get_source_repo),
    actor: str = Depends(get_actor),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return repo.preview(
        project_id,
        source_id,
        payload.relative_path,
        payload.sheet_name,
        payload.limit,
        actor,
        tenant_id,
    )


@router.post("/projects/{project_id}/sources/{source_id}/test")
def test_source_connection(
    project_id: str,
    source_id: str,
    repo: SourceRepository = Depends(get_source_repo),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return repo.test_connection(project_id, source_id, tenant_id)


@router.post("/projects/{project_id}/sources/{source_id}/mapping")
def source_mapping(
    project_id: str,
    source_id: str,
    payload: SourceMappingRequest,
    repo: SourceRepository = Depends(get_source_repo),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return repo.mapping(
        project_id, source_id, payload.relative_path, payload.sheet_name, tenant_id
    )


@router.post("/projects/{project_id}/sources/{source_id}/confirm")
def confirm_source_assets(
    project_id: str,
    source_id: str,
    payload: ConfirmAssetsRequest,
    repo: SourceRepository = Depends(get_source_repo),
    actor: str = Depends(get_actor),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return repo.confirm(project_id, source_id, payload, actor, tenant_id)


@router.get("/projects/{project_id}/sources/{source_id}/audit")
def source_audit(
    project_id: str,
    source_id: str,
    repo: SourceRepository = Depends(get_source_repo),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return {"items": repo.source_audit(project_id, source_id, tenant_id)}


@router.get("/projects/{project_id}/assets")
def list_assets(
    project_id: str,
    q: str = Query(default="", max_length=80),
    source_id: str = Query(default="", max_length=64),
    domain: str = Query(default="", max_length=80),
    sensitivity_level: str = Query(default="", max_length=20),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    repo: SourceRepository = Depends(get_source_repo),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    items, total, stats = repo.list_assets(
        project_id,
        q.strip(),
        source_id.strip(),
        domain.strip(),
        sensitivity_level.strip(),
        limit,
        offset,
        tenant_id,
    )
    return {
        "items": items,
        "total": total,
        "stats": stats,
        "limit": limit,
        "offset": offset,
    }


@router.get("/projects/{project_id}/assets/{asset_id}")
def get_asset(
    project_id: str,
    asset_id: str,
    repo: SourceRepository = Depends(get_source_repo),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return repo.get_asset(project_id, asset_id, tenant_id)


@router.get("/rules")
def rules() -> dict:
    return {"version": RULE_CATALOG_VERSION, "items": rule_catalog()}


@router.post("/projects/{project_id}/scans")
def run_scan(
    project_id: str,
    payload: ScanCreate,
    repo: ScanRepository = Depends(get_scan_repo),
    actor: str = Depends(get_actor),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return repo.run_now(project_id, payload.rule_ids, actor, tenant_id)


@router.get("/projects/{project_id}/scans")
def list_scans(
    project_id: str,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    repo: ScanRepository = Depends(get_scan_repo),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    items, total = repo.list_scans(project_id, limit, offset, tenant_id)
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.get("/projects/{project_id}/scans/{scan_id}")
def get_scan(
    project_id: str,
    scan_id: str,
    repo: ScanRepository = Depends(get_scan_repo),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return repo.get_scan(project_id, scan_id, tenant_id)


@router.get("/projects/{project_id}/scans/{scan_id}/runs")
def list_rule_runs(
    project_id: str,
    scan_id: str,
    repo: ScanRepository = Depends(get_scan_repo),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return {"items": repo.list_rule_runs(project_id, scan_id, tenant_id)}


@router.post("/projects/{project_id}/scans/{scan_id}/retry")
def retry_scan(
    project_id: str,
    scan_id: str,
    repo: ScanRepository = Depends(get_scan_repo),
    actor: str = Depends(get_actor),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return repo.retry(project_id, scan_id, actor, tenant_id)


@router.get("/projects/{project_id}/findings")
def list_findings(
    project_id: str,
    scan_id: str = Query(default="", max_length=64),
    severity: str = Query(default="", max_length=20),
    status: str = Query(default="", max_length=30),
    rule_id: str = Query(default="", max_length=20),
    system: str = Query(default="", max_length=20),
    q: str = Query(default="", max_length=80),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    repo: ScanRepository = Depends(get_scan_repo),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    items, total, stats = repo.list_findings(
        project_id, scan_id, severity, status, rule_id, q, limit, offset, tenant_id, system
    )
    return {
        "items": items,
        "total": total,
        "stats": stats,
        "limit": limit,
        "offset": offset,
    }


@router.get("/projects/{project_id}/findings/{finding_id}")
def get_finding(
    project_id: str,
    finding_id: str,
    repo: ScanRepository = Depends(get_scan_repo),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return repo.get_finding(project_id, finding_id, tenant_id)


@router.patch("/projects/{project_id}/findings/{finding_id}")
def update_finding(
    project_id: str,
    finding_id: str,
    payload: FindingUpdate,
    repo: ScanRepository = Depends(get_scan_repo),
    actor: str = Depends(get_actor),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return repo.update_finding(project_id, finding_id, payload, actor, tenant_id)


@router.put("/projects/{project_id}/findings/{finding_id}")
def replace_finding(
    project_id: str,
    finding_id: str,
    payload: FindingUpdate,
    repo: ScanRepository = Depends(get_scan_repo),
    actor: str = Depends(get_actor),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return repo.update_finding(project_id, finding_id, payload, actor, tenant_id)


@router.get("/projects/{project_id}/findings/{finding_id}/events")
def list_finding_events(
    project_id: str,
    finding_id: str,
    repo: ScanRepository = Depends(get_scan_repo),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return {"items": repo.list_finding_events(project_id, finding_id, tenant_id)}


@router.post("/projects/{project_id}/reports", status_code=201)
def generate_report(
    project_id: str,
    payload: ReportCreate,
    repo: ReportRepository = Depends(get_report_repo),
    actor: str = Depends(get_actor),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return repo.generate(project_id, payload.scan_id, actor, tenant_id)


@router.get("/projects/{project_id}/reports")
def list_reports(
    project_id: str,
    limit: int = Query(default=50, ge=1, le=100),
    repo: ReportRepository = Depends(get_report_repo),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return repo.list(project_id, tenant_id, limit)


@router.get("/projects/{project_id}/reports/{report_id}")
def get_report(
    project_id: str,
    report_id: str,
    repo: ReportRepository = Depends(get_report_repo),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return repo.get(project_id, report_id, tenant_id)


@router.get("/projects/{project_id}/reports/{report_id}/html")
def get_report_html(
    project_id: str,
    report_id: str,
    repo: ReportRepository = Depends(get_report_repo),
    tenant_id: str = Depends(get_tenant_id),
) -> HTMLResponse:
    path = repo.file_path(project_id, report_id, "html", tenant_id)
    return HTMLResponse(content=path.read_text(encoding="utf-8"))


@router.get("/projects/{project_id}/reports/{report_id}/pdf")
def get_report_pdf(
    project_id: str,
    report_id: str,
    repo: ReportRepository = Depends(get_report_repo),
    tenant_id: str = Depends(get_tenant_id),
) -> FileResponse:
    path = repo.file_path(project_id, report_id, "pdf", tenant_id)
    return FileResponse(
        path,
        media_type="application/pdf",
        filename=f"{report_id}.pdf",
    )


@router.post("/projects/{project_id}/reports/{report_id}/retry", status_code=201)
def retry_report(
    project_id: str,
    report_id: str,
    repo: ReportRepository = Depends(get_report_repo),
    actor: str = Depends(get_actor),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return repo.retry(project_id, report_id, actor, tenant_id)


@router.post("/projects/{project_id}/reports/{report_id}/delivery", status_code=201)
def create_delivery(
    project_id: str,
    report_id: str,
    repo: DeliveryRepository = Depends(get_delivery_repo),
    actor: str = Depends(get_actor),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return repo.create_or_get(project_id, report_id, actor, tenant_id)


@router.get("/projects/{project_id}/reports/{report_id}/delivery")
def get_delivery(
    project_id: str,
    report_id: str,
    repo: DeliveryRepository = Depends(get_delivery_repo),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return repo.get(project_id, report_id, tenant_id)


@router.get("/delivery/{token}")
def delivery_payload(
    token: str,
    repo: DeliveryRepository = Depends(get_delivery_repo),
) -> dict:
    return repo.public_payload(token)


@router.get("/delivery/{token}/html")
def delivery_html(
    token: str,
    delivery_repo: DeliveryRepository = Depends(get_delivery_repo),
    report_repo: ReportRepository = Depends(get_report_repo),
) -> HTMLResponse:
    delivery = delivery_repo.get_by_token(token)
    path = report_repo.file_path(
        delivery["project_id"], delivery["report_id"], "html", delivery["tenant_id"]
    )
    return HTMLResponse(content=path.read_text(encoding="utf-8"))


@router.get("/delivery/{token}/pdf")
def delivery_pdf(
    token: str,
    delivery_repo: DeliveryRepository = Depends(get_delivery_repo),
    report_repo: ReportRepository = Depends(get_report_repo),
) -> FileResponse:
    delivery = delivery_repo.get_by_token(token)
    path = report_repo.file_path(
        delivery["project_id"], delivery["report_id"], "pdf", delivery["tenant_id"]
    )
    return FileResponse(
        path,
        media_type="application/pdf",
        filename=f"{delivery['report_id']}.pdf",
    )


@router.post("/delivery/{token}/confirm")
def delivery_confirm(
    token: str,
    payload: DeliveryConfirm,
    repo: DeliveryRepository = Depends(get_delivery_repo),
) -> dict:
    return repo.confirm(
        token,
        payload.customer_name,
        payload.customer_title,
        payload.note,
        f"客户确认:{payload.customer_name}",
    )


@router.get("/audit")
def list_audit(
    request: Request,
    entity_type: str = Query(default="", max_length=40),
    entity_id: str = Query(default="", max_length=64),
    limit: int = Query(default=100, ge=1, le=500),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    clauses = ["tenant_id = ?"]
    params: list[object] = [tenant_id]
    if entity_type:
        clauses.append("entity_type = ?")
        params.append(entity_type)
    if entity_id:
        clauses.append("entity_id = ?")
        params.append(entity_id)
    conn = request.app.state.db.connect()
    try:
        rows = conn.execute(
            f"SELECT * FROM audit_events WHERE {' AND '.join(clauses)} "
            "ORDER BY id DESC LIMIT ?",
            [*params, limit],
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


@router.get("/agent/examples")
def agent_examples(service: AgentService = Depends(get_agent_service)) -> dict:
    return service.examples()


@router.get("/agent/mcp-status")
def agent_mcp_status(service: AgentService = Depends(get_agent_service)) -> dict:
    return service.mcp_status()


@router.get("/projects/{project_id}/agent-status")
def project_agent_status(
    project_id: str,
    service: AgentService = Depends(get_agent_service),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return service.project_status(project_id, tenant_id)


@router.post("/agent/sessions", status_code=201)
def create_agent_session(
    payload: AgentSessionCreate,
    service: AgentService = Depends(get_agent_service),
    actor: str = Depends(get_actor),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return service.create_session(payload.project_id, actor, tenant_id)


@router.get("/agent/sessions/{session_id}")
def get_agent_session(
    session_id: str,
    service: AgentService = Depends(get_agent_service),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return service.sessions.get(session_id, tenant_id)


@router.post("/agent/sessions/{session_id}/messages")
def agent_message(
    session_id: str,
    payload: AgentMessageRequest,
    service: AgentService = Depends(get_agent_service),
    actor: str = Depends(get_actor),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return service.chats(session_id, payload.message, actor, tenant_id)


@router.post("/agent/prepare", status_code=201)
def agent_prepare(
    payload: AgentPrepareRequest,
    service: AgentService = Depends(get_agent_service),
    actor: str = Depends(get_actor),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return service.prepare_source_manual(
        payload.project_id,
        payload.source,
        actor,
        tenant_id,
        payload.relative_path,
        payload.sheet_name,
        payload.limit,
    )


@router.get("/agent/confirmations/{confirmation_id}")
def get_agent_confirmation(
    confirmation_id: str,
    service: AgentService = Depends(get_agent_service),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    confirmation = service.confirmations.get(confirmation_id, tenant_id)
    return service._public_confirmation(confirmation)


@router.post("/agent/confirmations/{confirmation_id}/commit")
def commit_agent_confirmation(
    confirmation_id: str,
    service: AgentService = Depends(get_agent_service),
    actor: str = Depends(get_actor),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return service.commit_source_import(confirmation_id, actor, tenant_id)


@router.get("/agent/trace")
def agent_trace(
    project_id: str = Query(min_length=1, max_length=64),
    limit: int = Query(default=50, ge=1, le=200),
    service: AgentService = Depends(get_agent_service),
    tenant_id: str = Depends(get_tenant_id),
) -> dict:
    return service.trace(project_id, limit, tenant_id)

