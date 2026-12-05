from __future__ import annotations

import json
from datetime import date

from pydantic import ValidationError

from app.catalog import (
    CATALOG_VERSION,
    DATA_MODE_LABELS,
    resolve_system,
    scope_warnings,
)
from app.db import Database, now_iso
from app.errors import AppError
from app.schemas import ProjectCreate, ProjectUpdate


EDITABLE_WHEN_ACTIVE = {"owner", "end_date", "notes"}

NEXT_STEPS = {
    "draft": "确认范围并启动项目",
    "active": "添加数据源，进入数据接入（Day 3–4）",
    "archived": "项目已归档，结果只读",
}


class ProjectRepository:
    def __init__(self, db: Database):
        self.db = db

    def list(
        self,
        query: str = "",
        status: str | None = None,
        limit: int = 50,
        offset: int = 0,
        tenant_id: str = "1",
    ) -> tuple[list[dict], int, dict[str, int]]:
        conn = self.db.connect()
        try:
            clauses: list[str] = ["tenant_id = ?"]
            params: list[object] = [tenant_id]
            if query:
                like = f"%{query}%"
                clauses.append("(hospital_name LIKE ? OR id LIKE ? OR owner LIKE ?)")
                params.extend([like, like, like])
            if status:
                clauses.append("status = ?")
                params.append(status)
            where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
            total = conn.execute(
                f"SELECT COUNT(*) AS n FROM projects {where}", params
            ).fetchone()["n"]
            rows = conn.execute(
                f"SELECT * FROM projects {where} ORDER BY updated_at DESC, id DESC LIMIT ? OFFSET ?",
                [*params, limit, offset],
            ).fetchall()
            stats = {"draft": 0, "active": 0, "archived": 0}
            for row in conn.execute(
                "SELECT status, COUNT(*) AS n FROM projects WHERE tenant_id = ? GROUP BY status",
                (tenant_id,),
            ):
                stats[row["status"]] = row["n"]
            return [self._row_to_project(row) for row in rows], total, stats
        finally:
            conn.close()

    def get(self, project_id: str, tenant_id: str = "1") -> dict:
        conn = self.db.connect()
        try:
            row = conn.execute(
                "SELECT * FROM projects WHERE id = ? AND tenant_id = ?",
                (project_id, tenant_id),
            ).fetchone()
        finally:
            conn.close()
        if row is None:
            raise AppError(404, "PROJECT_NOT_FOUND", f"找不到项目 {project_id}")
        return self._row_to_project(row)

    def create(self, payload: ProjectCreate, actor: str, tenant_id: str = "1") -> dict:
        with self.db.transaction() as conn:
            project_id = self._next_id(conn)
            now = now_iso()
            scope = {
                "systems": payload.systems,
                "table_budget": payload.table_budget,
                "catalog_version": CATALOG_VERSION,
                "captured_at": now,
            }
            conn.execute(
                """
                INSERT INTO projects (
                    id, hospital_name, hospital_level, owner, start_date, end_date,
                    status, data_mode, notes, scope_json, tenant_id, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, 'draft', ?, ?, ?, ?, ?, ?)
                """,
                (
                    project_id,
                    payload.hospital_name,
                    payload.hospital_level,
                    payload.owner,
                    payload.start_date.isoformat(),
                    payload.end_date.isoformat(),
                    payload.data_mode,
                    payload.notes,
                    json.dumps(scope, ensure_ascii=False),
                    tenant_id,
                    now,
                    now,
                ),
            )
            self._write_audit(
                conn,
                project_id,
                "project.created",
                actor,
                {
                    "hospital_name": payload.hospital_name,
                    "status": "draft",
                    "systems": payload.systems,
                    "table_budget": payload.table_budget,
                },
                tenant_id,
            )
            row = conn.execute(
                "SELECT * FROM projects WHERE id = ? AND tenant_id = ?",
                (project_id, tenant_id),
            ).fetchone()
        return self._row_to_project(row)

    def update(
        self,
        project_id: str,
        payload: ProjectUpdate,
        actor: str,
        tenant_id: str = "1",
    ) -> dict:
        changes = payload.model_dump(exclude_unset=True)
        if not changes:
            return self.get(project_id, tenant_id)
        empty = sorted(key for key, value in changes.items() if value is None)
        if empty:
            raise AppError(
                422,
                "VALIDATION_ERROR",
                "字段不能为空",
                {"fields": {key: "不能为空" for key in empty}},
            )

        with self.db.transaction() as conn:
            row = conn.execute(
                "SELECT * FROM projects WHERE id = ? AND tenant_id = ?",
                (project_id, tenant_id),
            ).fetchone()
            if row is None:
                raise AppError(404, "PROJECT_NOT_FOUND", f"找不到项目 {project_id}")
            if row["status"] == "archived":
                raise AppError(409, "PROJECT_ARCHIVED", "项目已归档，不能再修改")
            if row["status"] == "active":
                blocked = sorted(set(changes) - EDITABLE_WHEN_ACTIVE)
                if blocked:
                    raise AppError(
                        409,
                        "SCOPE_FROZEN",
                        "项目启动后范围已冻结，只能修改负责人、结束日期和备注",
                        {"fields": blocked},
                    )

            merged = self._row_to_payload(row) | changes
            try:
                validated = ProjectCreate.model_validate(merged)
            except ValidationError as exc:
                fields, general = _validation_fields(exc)
                raise AppError(
                    422,
                    "VALIDATION_ERROR",
                    general[0] if general else "请检查提交内容",
                    {"fields": fields} if fields else None,
                ) from exc
            now = now_iso()
            before = self._row_to_payload(row)
            scope = json.loads(row["scope_json"])
            scope["systems"] = validated.systems
            scope["table_budget"] = validated.table_budget
            if before["systems"] != validated.systems or before["table_budget"] != validated.table_budget:
                scope["captured_at"] = now
            conn.execute(
                """
                UPDATE projects SET
                    hospital_name = ?, hospital_level = ?, owner = ?, start_date = ?,
                    end_date = ?, data_mode = ?, notes = ?, scope_json = ?, updated_at = ?
                WHERE id = ? AND tenant_id = ?
                """,
                (
                    validated.hospital_name,
                    validated.hospital_level,
                    validated.owner,
                    validated.start_date.isoformat(),
                    validated.end_date.isoformat(),
                    validated.data_mode,
                    validated.notes,
                    json.dumps(scope, ensure_ascii=False),
                    now,
                    project_id,
                    tenant_id,
                ),
            )
            after = self._row_to_payload(
                conn.execute(
                    "SELECT * FROM projects WHERE id = ? AND tenant_id = ?",
                    (project_id, tenant_id),
                ).fetchone()
            )
            changed = sorted(key for key in changes if before.get(key) != after.get(key))
            self._write_audit(
                conn,
                project_id,
                "project.updated",
                actor,
                {
                    "changed": changed,
                    "before": {key: before.get(key) for key in changed},
                    "after": {key: after.get(key) for key in changed},
                },
                tenant_id,
            )
            updated = conn.execute(
                "SELECT * FROM projects WHERE id = ? AND tenant_id = ?",
                (project_id, tenant_id),
            ).fetchone()
        return self._row_to_project(updated)

    def activate(
        self,
        project_id: str,
        actor: str,
        acknowledge: bool,
        tenant_id: str = "1",
    ) -> dict:
        with self.db.transaction() as conn:
            row = conn.execute(
                "SELECT * FROM projects WHERE id = ? AND tenant_id = ?",
                (project_id, tenant_id),
            ).fetchone()
            if row is None:
                raise AppError(404, "PROJECT_NOT_FOUND", f"找不到项目 {project_id}")
            if row["status"] == "active":
                raise AppError(409, "PROJECT_ALREADY_ACTIVE", "项目已启动，无需重复操作")
            if row["status"] == "archived":
                raise AppError(409, "PROJECT_ARCHIVED", "项目已归档，不能启动")
            project = self._row_to_project(row)
            if project["warnings"] and not acknowledge:
                raise AppError(
                    409,
                    "SCOPE_WARNINGS_UNACKNOWLEDGED",
                    "体检范围超出标准，请确认后再启动",
                    {"warnings": project["warnings"]},
                )
            now = now_iso()
            conn.execute(
                "UPDATE projects SET status = 'active', updated_at = ? "
                "WHERE id = ? AND tenant_id = ?",
                (now, project_id, tenant_id),
            )
            self._write_audit(
                conn,
                project_id,
                "project.activated",
                actor,
                {
                    "from": "draft",
                    "to": "active",
                    "acknowledged_warnings": [w["code"] for w in project["warnings"]],
                },
                tenant_id,
            )
            updated = conn.execute(
                "SELECT * FROM projects WHERE id = ? AND tenant_id = ?",
                (project_id, tenant_id),
            ).fetchone()
        return self._row_to_project(updated)

    def archive(self, project_id: str, actor: str, tenant_id: str = "1") -> dict:
        with self.db.transaction() as conn:
            row = conn.execute(
                "SELECT * FROM projects WHERE id = ? AND tenant_id = ?",
                (project_id, tenant_id),
            ).fetchone()
            if row is None:
                raise AppError(404, "PROJECT_NOT_FOUND", f"找不到项目 {project_id}")
            if row["status"] == "archived":
                raise AppError(409, "PROJECT_ALREADY_ARCHIVED", "项目已归档")
            now = now_iso()
            conn.execute(
                "UPDATE projects SET status = 'archived', updated_at = ? "
                "WHERE id = ? AND tenant_id = ?",
                (now, project_id, tenant_id),
            )
            self._write_audit(
                conn,
                project_id,
                "project.archived",
                actor,
                {"from": row["status"], "to": "archived"},
                tenant_id,
            )
            updated = conn.execute(
                "SELECT * FROM projects WHERE id = ? AND tenant_id = ?",
                (project_id, tenant_id),
            ).fetchone()
        return self._row_to_project(updated)

    def audit_events(self, project_id: str, tenant_id: str = "1") -> list[dict]:
        self.get(project_id, tenant_id)
        conn = self.db.connect()
        try:
            rows = conn.execute(
                "SELECT * FROM audit_events WHERE entity_type = 'project' AND entity_id = ? "
                "AND tenant_id = ? "
                "ORDER BY id DESC",
                (project_id, tenant_id),
            ).fetchall()
        finally:
            conn.close()
        return [
            {
                "id": row["id"],
                "action": row["action"],
                "actor": row["actor"],
                "detail": json.loads(row["detail_json"]),
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    def _next_id(self, conn) -> str:
        prefix = f"CKP-{date.today():%Y%m%d}-"
        row = conn.execute(
            "SELECT id FROM projects WHERE id LIKE ? ORDER BY id DESC LIMIT 1",
            (f"{prefix}%",),
        ).fetchone()
        sequence = int(row["id"].rsplit("-", 1)[1]) + 1 if row else 1
        return f"{prefix}{sequence:03d}"

    def _row_to_payload(self, row) -> dict:
        scope = json.loads(row["scope_json"])
        return {
            "hospital_name": row["hospital_name"],
            "hospital_level": row["hospital_level"],
            "owner": row["owner"],
            "start_date": date.fromisoformat(row["start_date"]),
            "end_date": date.fromisoformat(row["end_date"]),
            "data_mode": row["data_mode"],
            "systems": scope.get("systems", []),
            "table_budget": scope.get("table_budget", 0),
            "notes": row["notes"],
        }

    def _row_to_project(self, row) -> dict:
        scope = json.loads(row["scope_json"])
        systems = scope.get("systems", [])
        warnings = scope_warnings(
            systems,
            scope.get("table_budget", 0),
            date.fromisoformat(row["start_date"]),
            date.fromisoformat(row["end_date"]),
        )
        return {
            "id": row["id"],
            "tenant_id": row["tenant_id"],
            "hospital_name": row["hospital_name"],
            "hospital_level": row["hospital_level"],
            "owner": row["owner"],
            "start_date": row["start_date"],
            "end_date": row["end_date"],
            "status": row["status"],
            "data_mode": row["data_mode"],
            "data_mode_label": DATA_MODE_LABELS.get(row["data_mode"], row["data_mode"]),
            "notes": row["notes"],
            "scope": {
                "systems": [resolve_system(code) for code in systems],
                "table_budget": scope.get("table_budget", 0),
                "catalog_version": scope.get("catalog_version", CATALOG_VERSION),
                "captured_at": scope.get("captured_at"),
            },
            "warnings": warnings,
            "can_activate": row["status"] == "draft",
            "next_step": NEXT_STEPS.get(row["status"], ""),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    def _write_audit(
        self,
        conn,
        project_id: str,
        action: str,
        actor: str,
        detail: dict,
        tenant_id: str = "1",
    ) -> None:
        conn.execute(
            "INSERT INTO audit_events("
            "entity_type, entity_id, action, actor, detail_json, tenant_id, created_at"
            ") VALUES ('project', ?, ?, ?, ?, ?, ?)",
            (
                project_id,
                action,
                actor,
                json.dumps(detail, ensure_ascii=False, default=str),
                tenant_id,
                now_iso(),
            ),
        )


def _validation_fields(exc: ValidationError) -> tuple[dict[str, str], list[str]]:
    fields: dict[str, str] = {}
    general: list[str] = []
    for error in exc.errors():
        location = [part for part in error["loc"] if part not in ("body", "query", "path")]
        message = error["msg"].removeprefix("Value error, ")
        if location:
            fields.setdefault(str(location[0]), message)
        else:
            general.append(message)
    return fields, general

