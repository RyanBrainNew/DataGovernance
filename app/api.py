from __future__ import annotations

from urllib.parse import unquote

from fastapi import APIRouter, Depends, Header, Query, Request

from app.catalog import (
    CATALOG_VERSION,
    DATA_MODES,
    HOSPITAL_LEVELS,
    SCOPE_LIMITS,
    SYSTEMS,
)
from app.repository import ProjectRepository
from app.schemas import ActivateRequest, ProjectCreate, ProjectUpdate


router = APIRouter(prefix="/api")


def get_repo(request: Request) -> ProjectRepository:
    return request.app.state.projects


def get_actor(x_operator: str | None = Header(default=None)) -> str:
    if not x_operator:
        return "交付负责人"
    actor = unquote(x_operator).strip()
    return actor[:40] or "交付负责人"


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
) -> dict:
    if status not in (None, "draft", "active", "archived"):
        status = None
    items, total, stats = repo.list(q.strip(), status, limit, offset)
    return {"items": items, "total": total, "stats": stats, "limit": limit, "offset": offset}


@router.post("/projects", status_code=201)
def create_project(
    payload: ProjectCreate,
    repo: ProjectRepository = Depends(get_repo),
    actor: str = Depends(get_actor),
) -> dict:
    return repo.create(payload, actor)


@router.get("/projects/{project_id}")
def get_project(project_id: str, repo: ProjectRepository = Depends(get_repo)) -> dict:
    return repo.get(project_id)


@router.patch("/projects/{project_id}")
def update_project(
    project_id: str,
    payload: ProjectUpdate,
    repo: ProjectRepository = Depends(get_repo),
    actor: str = Depends(get_actor),
) -> dict:
    return repo.update(project_id, payload, actor)


@router.post("/projects/{project_id}/activate")
def activate_project(
    project_id: str,
    payload: ActivateRequest,
    repo: ProjectRepository = Depends(get_repo),
    actor: str = Depends(get_actor),
) -> dict:
    return repo.activate(project_id, actor, payload.acknowledge_warnings)


@router.post("/projects/{project_id}/archive")
def archive_project(
    project_id: str,
    repo: ProjectRepository = Depends(get_repo),
    actor: str = Depends(get_actor),
) -> dict:
    return repo.archive(project_id, actor)


@router.get("/projects/{project_id}/audit")
def project_audit(
    project_id: str,
    repo: ProjectRepository = Depends(get_repo),
) -> dict:
    return {"items": repo.audit_events(project_id)}

