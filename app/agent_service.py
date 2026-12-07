from __future__ import annotations

import hashlib
import json
import re
import socket
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlparse

from app import config
from app.catalog import SYSTEM_BY_CODE
from app.db import Database, TZ, now_iso
from app.errors import AppError
from app.repository import ProjectRepository
from app.schemas import ConfirmAssetsRequest, SourceCreate
from app.source_repository import SourceRepository


CONFIRMATION_TTL_SECONDS = 15 * 60
SYSTEM_ALIASES = {
    "HIS": "HIS",
    "EMR": "EMR",
    "LIS": "LIS",
    "HDR": "HDR",
    "病案": "HDR",
    "病案首页": "HDR",
    "YB": "YB",
    "医保": "YB",
    "医保结算": "YB",
    "PACS": "PACS",
    "影像": "PACS",
    "AIMS": "AIMS",
    "手术麻醉": "AIMS",
    "PATH": "PATH",
    "病理": "PATH",
}


def _digest(payload: dict) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _public_source_payload(payload: dict) -> dict:
    return {
        key: value
        for key, value in payload.items()
        if key not in {"credential_secret", "private_key_path"} and value not in (None, "")
    }


def _compact_fields(fields: list[dict], limit: int = 12) -> list[dict]:
    return [
        {
            "name": field["name"],
            "business_name": field["business_name"],
            "data_type": field["data_type"],
            "sensitivity_level": field["sensitivity_level"],
            "null_rate": field["null_rate"],
            "sample_masked": field["sample_masked"],
        }
        for field in fields[:limit]
    ]


def assets_from_preview(preview: dict) -> list[dict]:
    assets = []
    for item in preview["items"]:
        assets.append(
            {
                "relative_path": item["relative_path"],
                "sheet_name": item["sheet_name"],
                "technical_name": item["technical_name"],
                "business_name": item["asset_suggestion"]["business_name"],
                "domain": item["asset_suggestion"]["domain"],
                "row_count": item["row_count"],
                "fields": [
                    {
                        "name": field["name"],
                        "business_name": field["business_name"],
                        "data_type": field["data_type"],
                        "nullable": field["nullable"],
                        "position": index,
                        "sensitivity_level": field["sensitivity_level"],
                        "null_rate": field["null_rate"],
                        "sample_masked": field["sample_masked"],
                    }
                    for index, field in enumerate(item["fields"])
                ],
            }
        )
    return assets


class ConfirmationRepository:
    def __init__(self, db: Database):
        self.db = db

    def create(
        self,
        project_id: str,
        action: str,
        actor: str,
        payload: dict,
        summary: dict,
        tenant_id: str = "1",
        ttl_seconds: int = CONFIRMATION_TTL_SECONDS,
    ) -> dict:
        with self.db.transaction() as conn:
            confirmation_id = self._next_id(conn, tenant_id)
            created_at = now_iso()
            expires_at = (
                datetime.now(TZ) + timedelta(seconds=max(1, ttl_seconds))
            ).isoformat(timespec="seconds")
            payload_json = json.dumps(payload, ensure_ascii=False, sort_keys=True)
            conn.execute(
                """
                INSERT INTO agent_confirmations(
                    id, tenant_id, project_id, action, actor, payload_json,
                    payload_digest, summary_json, status, expires_at, used_at, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, NULL, ?)
                """,
                (
                    confirmation_id,
                    tenant_id,
                    project_id,
                    action,
                    actor,
                    payload_json,
                    _digest(payload),
                    json.dumps(summary, ensure_ascii=False),
                    expires_at,
                    created_at,
                ),
            )
            conn.execute(
                """
                INSERT INTO audit_events(
                    entity_type, entity_id, action, actor, detail_json, created_at, tenant_id
                ) VALUES ('agent_confirmation', ?, 'agent.prepared', ?, ?, ?, ?)
                """,
                (
                    confirmation_id,
                    actor,
                    json.dumps(
                        {"project_id": project_id, "action": action, "summary": summary},
                        ensure_ascii=False,
                    ),
                    created_at,
                    tenant_id,
                ),
            )
            row = conn.execute(
                "SELECT * FROM agent_confirmations WHERE id = ?", (confirmation_id,)
            ).fetchone()
        return self._row(row)

    def get(self, confirmation_id: str, tenant_id: str = "1") -> dict:
        conn = self.db.connect()
        try:
            row = conn.execute(
                "SELECT * FROM agent_confirmations WHERE id = ? AND tenant_id = ?",
                (confirmation_id, tenant_id),
            ).fetchone()
        finally:
            conn.close()
        if row is None:
            raise AppError(404, "CONFIRMATION_NOT_FOUND", f"找不到确认单 {confirmation_id}")
        return self._row(row)

    def claim(self, confirmation_id: str, actor: str, tenant_id: str = "1") -> dict:
        with self.db.transaction() as conn:
            row = conn.execute(
                "SELECT * FROM agent_confirmations WHERE id = ? AND tenant_id = ?",
                (confirmation_id, tenant_id),
            ).fetchone()
            if row is None:
                raise AppError(404, "CONFIRMATION_NOT_FOUND", f"找不到确认单 {confirmation_id}")
            if row["actor"] != actor:
                raise AppError(
                    403,
                    "CONFIRMATION_ACTOR_MISMATCH",
                    "确认单由其他操作人创建，不能代为确认",
                )
            if row["status"] != "pending" or row["used_at"]:
                raise AppError(
                    409,
                    "CONFIRMATION_ALREADY_USED",
                    "确认单已使用或已失效，请重新预览",
                )
            expires_at = datetime.fromisoformat(row["expires_at"])
            if expires_at < datetime.now(TZ):
                conn.execute(
                    "UPDATE agent_confirmations SET status = 'expired' WHERE id = ?",
                    (confirmation_id,),
                )
                raise AppError(410, "CONFIRMATION_EXPIRED", "确认单已过期，请重新预览")
            payload = json.loads(row["payload_json"])
            if _digest(payload) != row["payload_digest"]:
                raise AppError(409, "CONFIRMATION_TAMPERED", "确认单内容校验失败，请重新预览")
            conn.execute(
                "UPDATE agent_confirmations SET status = 'processing', used_at = ? WHERE id = ?",
                (now_iso(), confirmation_id),
            )
            row = conn.execute(
                "SELECT * FROM agent_confirmations WHERE id = ?", (confirmation_id,)
            ).fetchone()
        return self._row(row)

    def mark_committed(
        self, confirmation_id: str, actor: str, tenant_id: str = "1"
    ) -> dict:
        with self.db.transaction() as conn:
            conn.execute(
                "UPDATE agent_confirmations SET status = 'committed' "
                "WHERE id = ? AND tenant_id = ?",
                (confirmation_id, tenant_id),
            )
            row = conn.execute(
                "SELECT * FROM agent_confirmations WHERE id = ?", (confirmation_id,)
            ).fetchone()
            conn.execute(
                """
                INSERT INTO audit_events(
                    entity_type, entity_id, action, actor, detail_json, created_at, tenant_id
                ) VALUES ('agent_confirmation', ?, 'agent.committed', ?, ?, ?, ?)
                """,
                (
                    confirmation_id,
                    actor,
                    json.dumps(
                        {
                            "project_id": row["project_id"],
                            "action": row["action"],
                            "summary": json.loads(row["summary_json"] or "{}"),
                        },
                        ensure_ascii=False,
                    ),
                    now_iso(),
                    tenant_id,
                ),
            )
        return self._row(row)

    def mark_failed(self, confirmation_id: str, message: str, tenant_id: str = "1") -> None:
        with self.db.transaction() as conn:
            conn.execute(
                "UPDATE agent_confirmations SET status = 'failed' "
                "WHERE id = ? AND tenant_id = ?",
                (confirmation_id, tenant_id),
            )
            conn.execute(
                """
                INSERT INTO audit_events(
                    entity_type, entity_id, action, actor, detail_json, created_at, tenant_id
                ) VALUES ('agent_confirmation', ?, 'agent.commit_failed', '系统', ?, ?, ?)
                """,
                (
                    confirmation_id,
                    json.dumps({"message": message[:500]}, ensure_ascii=False),
                    now_iso(),
                    tenant_id,
                ),
            )

    def _next_id(self, conn, tenant_id: str) -> str:
        day = f"{date.today():%Y%m%d}"
        row = conn.execute(
            "SELECT id FROM agent_confirmations WHERE id LIKE ? AND tenant_id = ? "
            "ORDER BY id DESC LIMIT 1",
            (f"CFM-{day}-%", tenant_id),
        ).fetchone()
        sequence = int(row["id"].rsplit("-", 1)[1]) + 1 if row else 1
        return f"CFM-{day}-{sequence:03d}"

    def _row(self, row) -> dict:
        return {
            "id": row["id"],
            "tenant_id": row["tenant_id"],
            "project_id": row["project_id"],
            "action": row["action"],
            "actor": row["actor"],
            "payload": json.loads(row["payload_json"]),
            "payload_digest": row["payload_digest"],
            "summary": json.loads(row["summary_json"] or "{}"),
            "status": row["status"],
            "expires_at": row["expires_at"],
            "used_at": row["used_at"],
            "created_at": row["created_at"],
        }


class ToolTraceRepository:
    def __init__(self, db: Database):
        self.db = db

    def record(
        self,
        project_id: str,
        tool_name: str,
        kind: str,
        actor: str,
        args: dict,
        result: dict,
        latency_ms: int,
        tenant_id: str = "1",
        session_id: str = "",
        confirmation_id: str = "",
    ) -> dict:
        with self.db.transaction() as conn:
            cursor = conn.execute(
                """
                INSERT INTO agent_tool_events(
                    tenant_id, project_id, session_id, confirmation_id, tool_name,
                    kind, actor, args_json, result_json, latency_ms, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    tenant_id,
                    project_id,
                    session_id,
                    confirmation_id,
                    tool_name,
                    kind,
                    actor,
                    json.dumps(args, ensure_ascii=False),
                    json.dumps(result, ensure_ascii=False),
                    max(0, latency_ms),
                    now_iso(),
                ),
            )
            row = conn.execute(
                "SELECT * FROM agent_tool_events WHERE id = ?", (cursor.lastrowid,)
            ).fetchone()
        return self._row(row)

    def list(self, project_id: str, limit: int = 50, tenant_id: str = "1") -> list[dict]:
        conn = self.db.connect()
        try:
            rows = conn.execute(
                "SELECT * FROM agent_tool_events WHERE tenant_id = ? AND project_id = ? "
                "ORDER BY id DESC LIMIT ?",
                (tenant_id, project_id, max(1, min(limit, 200))),
            ).fetchall()
        finally:
            conn.close()
        return [self._row(row) for row in reversed(rows)]

    def _row(self, row) -> dict:
        return {
            "id": row["id"],
            "project_id": row["project_id"],
            "session_id": row["session_id"],
            "confirmation_id": row["confirmation_id"],
            "tool_name": row["tool_name"],
            "kind": row["kind"],
            "actor": row["actor"],
            "args": json.loads(row["args_json"] or "{}"),
            "result": json.loads(row["result_json"] or "{}"),
            "latency_ms": row["latency_ms"],
            "created_at": row["created_at"],
        }


class AgentSessionRepository:
    def __init__(self, db: Database):
        self.db = db

    def create(self, project_id: str, actor: str, tenant_id: str = "1") -> dict:
        with self.db.transaction() as conn:
            session_id = self._next_id(conn, tenant_id)
            now = now_iso()
            conn.execute(
                """
                INSERT INTO agent_sessions(
                    id, tenant_id, project_id, actor, stage, draft_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, 'collecting', '{}', ?, ?)
                """,
                (session_id, tenant_id, project_id, actor, now, now),
            )
            row = conn.execute(
                "SELECT * FROM agent_sessions WHERE id = ?", (session_id,)
            ).fetchone()
        return self._row(row)

    def get(self, session_id: str, tenant_id: str = "1") -> dict:
        conn = self.db.connect()
        try:
            row = conn.execute(
                "SELECT * FROM agent_sessions WHERE id = ? AND tenant_id = ?",
                (session_id, tenant_id),
            ).fetchone()
        finally:
            conn.close()
        if row is None:
            raise AppError(404, "AGENT_SESSION_NOT_FOUND", f"找不到对话 {session_id}")
        return self._row(row)

    def update(
        self,
        session_id: str,
        actor: str,
        stage: str,
        draft: dict,
        tenant_id: str = "1",
    ) -> dict:
        with self.db.transaction() as conn:
            row = conn.execute(
                "SELECT * FROM agent_sessions WHERE id = ? AND tenant_id = ?",
                (session_id, tenant_id),
            ).fetchone()
            if row is None:
                raise AppError(404, "AGENT_SESSION_NOT_FOUND", f"找不到对话 {session_id}")
            if row["actor"] != actor:
                raise AppError(403, "AGENT_SESSION_ACTOR_MISMATCH", "对话属于其他操作人")
            conn.execute(
                "UPDATE agent_sessions SET stage = ?, draft_json = ?, updated_at = ? "
                "WHERE id = ? AND tenant_id = ?",
                (stage, json.dumps(draft, ensure_ascii=False), now_iso(), session_id, tenant_id),
            )
            row = conn.execute(
                "SELECT * FROM agent_sessions WHERE id = ?", (session_id,)
            ).fetchone()
        return self._row(row)

    def _next_id(self, conn, tenant_id: str) -> str:
        day = f"{date.today():%Y%m%d}"
        row = conn.execute(
            "SELECT id FROM agent_sessions WHERE id LIKE ? AND tenant_id = ? "
            "ORDER BY id DESC LIMIT 1",
            (f"AGT-{day}-%", tenant_id),
        ).fetchone()
        sequence = int(row["id"].rsplit("-", 1)[1]) + 1 if row else 1
        return f"AGT-{day}-{sequence:03d}"

    def _row(self, row) -> dict:
        return {
            "id": row["id"],
            "tenant_id": row["tenant_id"],
            "project_id": row["project_id"],
            "actor": row["actor"],
            "stage": row["stage"],
            "draft": json.loads(row["draft_json"] or "{}"),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }


class AgentService:
    def __init__(
        self,
        db: Database,
        projects: ProjectRepository,
        sources: SourceRepository,
        confirmations: ConfirmationRepository,
        traces: ToolTraceRepository,
        sessions: AgentSessionRepository,
    ):
        self.db = db
        self.projects = projects
        self.sources = sources
        self.confirmations = confirmations
        self.traces = traces
        self.sessions = sessions

    def examples(self) -> dict:
        return {
            "csv_directory": str(config.ROOT / "sample-data" / "csv"),
            "five_system_his": str(config.ROOT / "sample-data" / "five-systems" / "HIS" / "data"),
            "sqlite": str(config.ROOT / "sample-data" / "hospital_demo.db"),
        }

    def create_session(
        self, project_id: str, actor: str, tenant_id: str = "1"
    ) -> dict:
        project = self._active_project(project_id, tenant_id)
        session = self.sessions.create(project_id, actor, tenant_id)
        return {
            "session": session,
            "project": {
                "id": project["id"],
                "hospital_name": project["hospital_name"],
                "owner": project["owner"],
                "status": project["status"],
            },
            "reply": (
                f"已进入 {project['hospital_name']} 的数据接入工作区。"
                "请用一句话说明系统、路径和接入方式，例如“接入 HIS 的 CSV 目录 C:\\export\\his”。"
            ),
            "examples": self.examples(),
        }

    def chats(
        self,
        session_id: str,
        message: str,
        actor: str,
        tenant_id: str = "1",
    ) -> dict:
        session = self.sessions.get(session_id, tenant_id)
        if session["actor"] != actor:
            raise AppError(403, "AGENT_SESSION_ACTOR_MISMATCH", "对话属于其他操作人")
        project = self._active_project(session["project_id"], tenant_id)
        text = message.strip()
        if not text:
            raise AppError(422, "AGENT_EMPTY_MESSAGE", "请输入接入需求")
        draft = dict(session["draft"])

        if draft.get("confirmation_id") and re.search(r"确认|写入|生成资产", text):
            result = self.commit_source_import(
                draft["confirmation_id"], actor, tenant_id, session_id=session_id
            )
            draft["stage"] = "committed"
            self.sessions.update(session_id, actor, "committed", draft, tenant_id)
            return result | {"session_id": session_id, "project": project}

        draft = self._merge_intent(draft, text)
        draft.setdefault("owner", project["owner"])
        draft["stage"] = "collecting"
        missing = self._missing_fields(draft)
        if missing:
            stage = "sftp_collecting" if draft.get("source_type") == "sftp" else "collecting"
            self.sessions.update(session_id, actor, stage, draft, tenant_id)
            return {
                "session_id": session_id,
                "stage": stage,
                "reply": self._missing_reply(draft, missing),
                "missing": missing,
                "source": self._draft_source(draft),
                "confirmation": None,
                "trace": [],
                "project": project,
            }

        if draft.get("source_type") == "sftp" and not re.search(r"测试|连接|预览|开始", text):
            self.sessions.update(session_id, actor, "sftp_ready", draft, tenant_id)
            return {
                "session_id": session_id,
                "stage": "sftp_ready",
                "reply": (
                    "SFTP 接入意图已收集："
                    f"{draft.get('sftp_username')}@{draft.get('sftp_host')}:{draft.get('sftp_port', 22)}"
                    f"{draft.get('path')}。为避免误连生产系统，请确认凭据和目录后再回复"
                    "“开始连接测试”，或使用右侧手工表单。"
                ),
                "missing": [],
                "source": self._draft_source(draft),
                "confirmation": None,
                "trace": [],
                "project": project,
            }

        result = self.prepare_source(
            project["id"],
            draft,
            actor,
            tenant_id,
            session_id=session_id,
        )
        draft["confirmation_id"] = result["confirmation"]["id"]
        draft["source_id"] = result["source"]["id"]
        draft["stage"] = "preview_ready"
        self.sessions.update(session_id, actor, "preview_ready", draft, tenant_id)
        return result | {"session_id": session_id, "project": project}

    def prepare_source_manual(
        self,
        project_id: str,
        source: SourceCreate,
        actor: str,
        tenant_id: str = "1",
        relative_path: str = "",
        sheet_name: str = "",
        limit: int = 20,
        session_id: str = "",
    ) -> dict:
        payload = source.model_dump()
        payload.update(
            {
                "relative_path": relative_path,
                "sheet_name": sheet_name,
                "limit": max(1, min(limit, 20)),
            }
        )
        return self.prepare_source(
            project_id, payload, actor, tenant_id, session_id=session_id
        )

    def prepare_source(
        self,
        project_id: str,
        source_payload: dict,
        actor: str,
        tenant_id: str = "1",
        session_id: str = "",
    ) -> dict:
        project = self._active_project(project_id, tenant_id)
        payload = SourceCreate.model_validate(source_payload)
        started = time.perf_counter()
        source = self.sources.create(project_id, payload, actor, tenant_id)
        self.traces.record(
            project_id,
            "register_file_source",
            "write",
            actor,
            _public_source_payload(payload.model_dump()),
            {"source_id": source["id"], "status": source["status"]},
            int((time.perf_counter() - started) * 1000),
            tenant_id,
            session_id,
        )

        preview_started = time.perf_counter()
        preview = self.sources.preview(
            project_id,
            source["id"],
            str(source_payload.get("relative_path") or ""),
            str(source_payload.get("sheet_name") or ""),
            int(source_payload.get("limit") or 20),
            actor,
            tenant_id,
        )
        source = self.sources.get_source(project_id, source["id"], tenant_id)
        assets = assets_from_preview(preview)
        preview_summary = {
            "items": len(preview["items"]),
            "assets": len(assets),
            "rows": sum(item["row_count"] for item in preview["items"]),
            "fields": sum(len(item["fields"]) for item in preview["items"]),
            "encodings": sorted({item["encoding"] for item in preview["items"]}),
        }
        self.traces.record(
            project_id,
            "preview_source",
            "read",
            actor,
            {
                "source_id": source["id"],
                "relative_path": source_payload.get("relative_path", ""),
                "sheet_name": source_payload.get("sheet_name", ""),
            },
            preview_summary,
            int((time.perf_counter() - preview_started) * 1000),
            tenant_id,
            session_id,
        )

        mapping_started = time.perf_counter()
        mapped_fields = sum(len(item["fields"]) for item in preview["items"])
        self.traces.record(
            project_id,
            "suggest_field_mapping",
            "read",
            actor,
            {"source_id": source["id"], "assets": len(preview["items"])},
            {"mapped_fields": mapped_fields, "needs_review": 0},
            int((time.perf_counter() - mapping_started) * 1000),
            tenant_id,
            session_id,
        )

        summary = {
            "project_id": project_id,
            "source_id": source["id"],
            "source_name": source["name"],
            "source_type": source["source_type"],
            "system": source["system"],
            "path": source["path"],
            "assets": len(assets),
            "rows": preview_summary["rows"],
            "fields": preview_summary["fields"],
            "notice": "预览与资产建议尚未写入；确认后才会创建 Asset/Field。",
        }
        confirmation = self.confirmations.create(
            project_id,
            "source.assets.confirm",
            actor,
            {
                "source_id": source["id"],
                "preview_token": preview["preview_token"],
                "assets": assets,
            },
            summary,
            tenant_id,
        )
        self.traces.record(
            project_id,
            "prepare_source_import",
            "write",
            actor,
            {
                "source_id": source["id"],
                "assets": len(assets),
                "confirmation_id": confirmation["id"],
            },
            {
                "confirmation_id": confirmation["id"],
                "status": confirmation["status"],
                "expires_at": confirmation["expires_at"],
                "wrote_assets": False,
            },
            0,
            tenant_id,
            session_id,
            confirmation["id"],
        )
        return {
            "stage": "preview_ready",
            "reply": (
                f"已识别 {len(preview['items'])} 个资产、{preview_summary['fields']} 个字段。"
                "当前只生成确认单，Asset/Field 尚未写入。请核对画布后点击“确认写入资产”。"
            ),
            "source": source,
            "preview": self._compact_preview(preview),
            "assets": [
                {
                    "technical_name": item["technical_name"],
                    "business_name": item["business_name"],
                    "domain": item["domain"],
                    "relative_path": item["relative_path"],
                    "sheet_name": item["sheet_name"],
                    "row_count": item["row_count"],
                    "field_count": len(item["fields"]),
                }
                for item in assets
            ],
            "confirmation": self._public_confirmation(confirmation),
            "trace": self.traces.list(project_id, 50, tenant_id),
            "project": {
                "id": project["id"],
                "hospital_name": project["hospital_name"],
                "owner": project["owner"],
                "status": project["status"],
            },
        }

    def commit_source_import(
        self,
        confirmation_id: str,
        actor: str,
        tenant_id: str = "1",
        session_id: str = "",
    ) -> dict:
        confirmation = self.confirmations.claim(confirmation_id, actor, tenant_id)
        payload = confirmation["payload"]
        started = time.perf_counter()
        try:
            confirm_payload = ConfirmAssetsRequest.model_validate(
                {
                    "preview_token": payload["preview_token"],
                    "assets": payload["assets"],
                }
            )
            result = self.sources.confirm(
                confirmation["project_id"],
                payload["source_id"],
                confirm_payload,
                actor,
                tenant_id,
            )
        except Exception as exc:
            self.confirmations.mark_failed(confirmation_id, str(exc), tenant_id)
            raise
        latency = int((time.perf_counter() - started) * 1000)
        confirmation = self.confirmations.mark_committed(
            confirmation_id, actor, tenant_id
        )
        self.traces.record(
            confirmation["project_id"],
            "commit_source_import",
            "write",
            actor,
            {"confirmation_id": confirmation_id, "source_id": payload["source_id"]},
            {
                "created": result["created"],
                "updated": result["updated"],
                "asset_count": result["asset_count"],
            },
            latency,
            tenant_id,
            session_id,
            confirmation_id,
        )
        return {
            "stage": "committed",
            "reply": (
                f"已写入 {result['created']} 个新资产、更新 {result['updated']} 个资产。"
                "可以继续扫描或回到项目工作区查看资产目录。"
            ),
            "source": result["source"],
            "assets": result["assets"],
            "confirmation": self._public_confirmation(confirmation),
            "trace": self.traces.list(confirmation["project_id"], 50, tenant_id),
        }

    def trace(self, project_id: str, limit: int = 50, tenant_id: str = "1") -> dict:
        self._active_project(project_id, tenant_id, allow_read_only=True)
        return {"items": self.traces.list(project_id, limit, tenant_id)}

    def project_status(self, project_id: str, tenant_id: str = "1") -> dict:
        project = self._active_project(project_id, tenant_id, allow_read_only=True)
        conn = self.db.connect()
        try:
            session = conn.execute(
                "SELECT * FROM agent_sessions WHERE tenant_id = ? AND project_id = ? "
                "ORDER BY updated_at DESC, id DESC LIMIT 1",
                (tenant_id, project_id),
            ).fetchone()
            pending = conn.execute(
                "SELECT COUNT(*) AS n FROM agent_confirmations "
                "WHERE tenant_id = ? AND project_id = ? AND status = 'pending' "
                "AND expires_at >= ?",
                (tenant_id, project_id, now_iso()),
            ).fetchone()["n"]
            confirmation = conn.execute(
                "SELECT * FROM agent_confirmations WHERE tenant_id = ? AND project_id = ? "
                "ORDER BY created_at DESC, id DESC LIMIT 1",
                (tenant_id, project_id),
            ).fetchone()
            trace = conn.execute(
                "SELECT * FROM agent_tool_events WHERE tenant_id = ? AND project_id = ? "
                "ORDER BY id DESC LIMIT 1",
                (tenant_id, project_id),
            ).fetchone()
        finally:
            conn.close()

        summary = json.loads(confirmation["summary_json"] or "{}") if confirmation else {}
        suggestion = ""
        if summary:
            suggestion = (
                f"{summary.get('source_name') or '数据源'} · "
                f"{summary.get('assets', 0)} 个资产 · {summary.get('fields', 0)} 个字段"
            )
        stage = session["stage"] if session else ""
        if (
            stage == "preview_ready"
            and pending == 0
            and confirmation is not None
            and confirmation["status"] == "committed"
        ):
            stage = "committed"
        return {
            "project_id": project["id"],
            "hospital_name": project["hospital_name"],
            "last_session_id": session["id"] if session else "",
            "last_session_at": session["updated_at"] if session else "",
            "last_session_stage": stage,
            "last_session_actor": session["actor"] if session else "",
            "pending_confirmations": pending,
            "last_suggestion": suggestion,
            "last_confirmation": self._public_confirmation(
                self.confirmations._row(confirmation)
            ) if confirmation else None,
            "last_trace_at": trace["created_at"] if trace else "",
        }

    def mcp_status(self) -> dict:
        try:
            from app.mcp_server import server

            tools = sorted(server._tool_manager._tools)
        except Exception:
            tools = []
        reachable = False
        try:
            with socket.create_connection(("127.0.0.1", 8766), timeout=0.25):
                reachable = True
        except OSError:
            reachable = False
        return {
            "services": [
                {
                    "name": "checkup-mcp",
                    "title": "澄源 · 数据治理体检 MCP",
                    "transport": "stdio + streamable-http",
                    "endpoint": "http://127.0.0.1:8766/mcp",
                    "status": "online" if reachable else "registered",
                    "reachable": reachable,
                    "tool_count": len(tools),
                }
            ],
            "tools": tools,
        }

    def _active_project(
        self, project_id: str, tenant_id: str, allow_read_only: bool = False
    ) -> dict:
        project = self.projects.get(project_id, tenant_id)
        if not allow_read_only and project["status"] != "active":
            raise AppError(
                409,
                "PROJECT_NOT_ACTIVE",
                "请先启动体检项目，再让接入助手登记数据源",
                {"status": project["status"]},
            )
        return project

    def _merge_intent(self, draft: dict, text: str) -> dict:
        merged = dict(draft)
        lower = text.lower()
        if "sftp" in lower:
            merged["source_type"] = "sftp"
        elif "目录" in text or "文件夹" in text:
            merged.setdefault("source_type", "directory")
        elif "单文件" in text or re.search(r"\.(csv|xlsx|xls)$", lower):
            merged.setdefault("source_type", "file")

        for alias, code in SYSTEM_ALIASES.items():
            if re.search(rf"(?<![A-Za-z]){re.escape(alias)}(?![A-Za-z])", text):
                merged["system"] = code
                break

        fields = {}
        for key, value in re.findall(
            r"(host|user|username|port|path|name|系统|system)\s*=\s*([^\s,，;；]+)",
            text,
            re.I,
        ):
            fields[key.lower()] = value.strip("\"'")
        if "host" in fields:
            merged["sftp_host"] = fields["host"]
        if "user" in fields or "username" in fields:
            merged["sftp_username"] = fields.get("user") or fields.get("username")
        if "port" in fields and fields["port"].isdigit():
            merged["sftp_port"] = int(fields["port"])
        if "system" in fields or "系统" in fields:
            value = (fields.get("system") or fields.get("系统") or "").upper()
            if value in SYSTEM_BY_CODE:
                merged["system"] = value
        if "name" in fields:
            merged["name"] = fields["name"]

        path = self._extract_path(text)
        if path:
            if path.lower().startswith("sftp://"):
                parsed = urlparse(path)
                merged["source_type"] = "sftp"
                merged["sftp_host"] = parsed.hostname or merged.get("sftp_host", "")
                merged["sftp_username"] = parsed.username or merged.get("sftp_username", "")
                merged["sftp_port"] = parsed.port or merged.get("sftp_port", 22)
                merged["path"] = parsed.path or "/"
            else:
                if merged.get("source_type") == "sftp":
                    merged["path"] = path
                else:
                    candidate = Path(path).expanduser()
                    if not candidate.is_absolute():
                        candidate = (config.ROOT / candidate).resolve()
                    merged["path"] = str(candidate)
                    if candidate.exists():
                        merged["source_type"] = "directory" if candidate.is_dir() else "file"
                if not merged.get("source_type"):
                    merged["source_type"] = "directory"

        if merged.get("path") and not merged.get("name"):
            system = merged.get("system") or "数据"
            suffix = "数据源"
            merged["name"] = f"{system} {suffix}"
        if "source_type" not in merged:
            merged["source_type"] = "directory"
        return merged

    def _extract_path(self, text: str) -> str:
        patterns = [
            r"sftp://[^\s,，;；]+",
            r'"([^"]+)"',
            r"'([^']+)'",
            r"[A-Za-z]:\\[^\s,，;；]+",
            r"(?<![\w:])/(?:[^\s,，;；]+)",
            r"(?:sample-data|data)[\\/][^\s,，;；]+",
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1) if match.groups() else match.group(0)
        return ""

    def _missing_fields(self, draft: dict) -> list[str]:
        source_type = draft.get("source_type", "directory")
        missing = []
        if not draft.get("path"):
            missing.append("path")
        if source_type == "sftp":
            if not draft.get("sftp_host"):
                missing.append("sftp_host")
            if not draft.get("sftp_username"):
                missing.append("sftp_username")
        return missing

    def _missing_reply(self, draft: dict, missing: list[str]) -> str:
        labels = {
            "path": "数据文件或目录路径",
            "sftp_host": "SFTP 主机",
            "sftp_username": "SFTP 用户名",
        }
        return "还缺：" + "、".join(labels[item] for item in missing) + "。可以直接回复，例如 path=C:\\export\\his。"

    def _draft_source(self, draft: dict) -> dict:
        return {
            "name": draft.get("name") or "待登记数据源",
            "source_type": draft.get("source_type", "directory"),
            "system": draft.get("system", ""),
            "path": draft.get("path", ""),
            "owner": draft.get("owner", ""),
            "sftp_host": draft.get("sftp_host", ""),
            "sftp_port": draft.get("sftp_port", 22),
            "sftp_username": draft.get("sftp_username", ""),
            "status": "draft",
        }

    def _compact_preview(self, preview: dict) -> dict:
        return {
            "items": [
                {
                    "relative_path": item["relative_path"],
                    "sheet_name": item["sheet_name"],
                    "technical_name": item["technical_name"],
                    "row_count": item["row_count"],
                    "encoding": item["encoding"],
                    "delimiter": item["delimiter"],
                    "field_count": len(item["fields"]),
                    "asset_suggestion": item["asset_suggestion"],
                    "fields": _compact_fields(item["fields"]),
                }
                for item in preview["items"]
            ],
            "errors": preview["errors"],
        }

    def _public_confirmation(self, confirmation: dict) -> dict:
        summary = dict(confirmation["summary"])
        if confirmation["status"] == "committed":
            summary["notice"] = "资产已写入项目，确认单不可再次使用。"
        return {
            "id": confirmation["id"],
            "status": confirmation["status"],
            "expires_at": confirmation["expires_at"],
            "summary": summary,
            "actor": confirmation["actor"],
            "wrote_assets": confirmation["status"] == "committed",
            "created_at": confirmation.get("created_at", ""),
            "used_at": confirmation.get("used_at", ""),
        }
