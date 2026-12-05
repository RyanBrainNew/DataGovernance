from __future__ import annotations

import json
import secrets
from datetime import date, datetime, timedelta

from app.db import Database, TZ, now_iso
from app.crypto import encrypt_secret
from app.errors import AppError
from app.medical_catalog import suggest_asset
from app.schemas import ConfirmAssetsRequest, SourceCreate
from app.source_reader import preview_source, suggest_mapping, suggest_mapping_from_preview


PREVIEW_TOKEN_TTL_MINUTES = 15
SOURCE_TYPE_LABELS = {"file": "单文件", "directory": "目录", "sftp": "SFTP", "database": "数据库"}
SOURCE_STATUS_LABELS = {"pending": "待连接", "connected": "已连接", "failed": "连接失败"}


class SourceRepository:
    def __init__(self, db: Database):
        self.db = db

    def list_sources(
        self,
        project_id: str,
        query: str = "",
        status: str | None = None,
        limit: int = 50,
        offset: int = 0,
        tenant_id: str = "1",
    ) -> tuple[list[dict], int]:
        conn = self.db.connect()
        try:
            self._project_row(conn, project_id, tenant_id)
            clauses = ["tenant_id = ?", "project_id = ?"]
            params: list[object] = [tenant_id, project_id]
            if query:
                like = f"%{query}%"
                clauses.append("(name LIKE ? OR path LIKE ? OR system LIKE ?)")
                params.extend([like, like, like])
            if status in {"pending", "connected", "failed"}:
                clauses.append("status = ?")
                params.append(status)
            where = f"WHERE {' AND '.join(clauses)}"
            total = conn.execute(
                f"SELECT COUNT(*) AS n FROM data_sources {where}", params
            ).fetchone()["n"]
            rows = conn.execute(
                f"SELECT * FROM data_sources {where} ORDER BY updated_at DESC, id DESC LIMIT ? OFFSET ?",
                [*params, limit, offset],
            ).fetchall()
            return [self._row_to_source(row) for row in rows], total
        finally:
            conn.close()

    def get_source(self, project_id: str, source_id: str, tenant_id: str = "1") -> dict:
        conn = self.db.connect()
        try:
            row = conn.execute(
                "SELECT * FROM data_sources WHERE id = ? AND project_id = ? AND tenant_id = ?",
                (source_id, project_id, tenant_id),
            ).fetchone()
        finally:
            conn.close()
        if row is None:
            raise AppError(404, "SOURCE_NOT_FOUND", f"找不到数据源 {source_id}")
        return self._row_to_source(row)

    def create(
        self,
        project_id: str,
        payload: SourceCreate,
        actor: str,
        tenant_id: str = "1",
    ) -> dict:
        with self.db.transaction() as conn:
            project = self._project_row(conn, project_id, tenant_id)
            if project["status"] != "active":
                raise AppError(
                    409,
                    "PROJECT_NOT_ACTIVE",
                    "请先启动体检项目，再接入数据源",
                    {"status": project["status"]},
                )
            source_id = self._next_id(conn, "SRC", tenant_id)
            now = now_iso()
            access_mode = (
                "sftp" if payload.source_type == "sftp"
                else "database" if payload.source_type == "database"
                else "local"
            )
            config = {}
            if access_mode == "sftp":
                config = {
                    "sftp_host": payload.sftp_host,
                    "sftp_port": payload.sftp_port,
                    "sftp_username": payload.sftp_username,
                    "credential_env": payload.credential_env,
                    "private_key_path": payload.private_key_path,
                }
            elif access_mode == "database":
                config = {
                    "db_type": payload.db_type,
                    "db_host": payload.db_host,
                    "db_port": payload.db_port,
                    "db_name": payload.db_name,
                    "db_username": payload.db_username,
                    "db_ssl_mode": payload.db_ssl_mode,
                    "credential_env": payload.credential_env,
                }
            if payload.credential_secret:
                config["secret_enc"] = encrypt_secret(payload.credential_secret)
            conn.execute(
                """
                INSERT INTO data_sources (
                    id, tenant_id, project_id, name, system, source_type, access_mode,
                    path, owner, status, config_json, asset_count, last_error,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, 0, '', ?, ?)
                """,
                (
                    source_id,
                    tenant_id,
                    project_id,
                    payload.name,
                    payload.system,
                    payload.source_type,
                    access_mode,
                    payload.path,
                    payload.owner,
                    json.dumps(config, ensure_ascii=False),
                    now,
                    now,
                ),
            )
            self._write_audit(
                conn,
                "data_source",
                source_id,
                "source.created",
                actor,
                {
                    "project_id": project_id,
                    "name": payload.name,
                    "source_type": payload.source_type,
                    "access_mode": access_mode,
                    "system": payload.system,
                },
                tenant_id,
            )
            row = conn.execute("SELECT * FROM data_sources WHERE id = ?", (source_id,)).fetchone()
        return self._row_to_source(row)

    def preview(
        self,
        project_id: str,
        source_id: str,
        relative_path: str,
        sheet_name: str,
        limit: int,
        actor: str,
        tenant_id: str = "1",
    ) -> dict:
        source = self.get_source(project_id, source_id, tenant_id)
        source = self.get_source_with_config(source, project_id, source_id, tenant_id)
        try:
            if source["access_mode"] == "database":
                from app.database_reader import preview_database

                preview = preview_database(source, relative_path, sheet_name, limit)
            else:
                preview = preview_source(source, relative_path, sheet_name, limit)
            if not preview["items"]:
                detail = {"errors": preview["errors"]}
                raise AppError(
                    422,
                    "SOURCE_PREVIEW_EMPTY",
                    "没有可预览的数据文件，请检查路径、文件格式或 SFTP 配置",
                    detail,
                )
            for item in preview["items"]:
                item["asset_suggestion"] = suggest_asset(
                    item["technical_name"], item["relative_path"]
                )
            expires_at = (
                datetime.now(TZ) + timedelta(minutes=PREVIEW_TOKEN_TTL_MINUTES)
            ).isoformat(timespec="seconds")
            token = secrets.token_urlsafe(24)
            with self.db.transaction() as conn:
                self._project_row(conn, project_id, tenant_id)
                conn.execute(
                    "DELETE FROM preview_tokens WHERE expires_at < ? OR used_at IS NOT NULL",
                    (now_iso(),),
                )
                conn.execute(
                    """
                    INSERT INTO preview_tokens(
                        token, tenant_id, project_id, data_source_id, actor,
                        relative_path, sheet_name, expires_at, used_at, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL, ?)
                    """,
                    (
                        token, tenant_id, project_id, source_id, actor,
                        relative_path, sheet_name, expires_at, now_iso(),
                    ),
                )
                conn.execute(
                    "UPDATE data_sources SET status = 'connected', last_error = '', updated_at = ? "
                    "WHERE id = ? AND tenant_id = ?",
                    (now_iso(), source_id, tenant_id),
                )
                self._write_audit(
                    conn,
                    "data_source",
                    source_id,
                    "source.previewed",
                    actor,
                    {
                        "project_id": project_id,
                        "relative_path": relative_path,
                        "sheet_name": sheet_name,
                        "items": len(preview["items"]),
                        "errors": len(preview["errors"]),
                    },
                    tenant_id,
                )
            return {
                "source_id": source_id,
                "project_id": project_id,
                "preview_token": token,
                "expires_at": expires_at,
                "items": preview["items"],
                "errors": preview["errors"],
            }
        except AppError as exc:
            self._mark_failed(source_id, project_id, actor, exc.message, tenant_id)
            raise
        except Exception as exc:
            message = f"读取数据源失败：{exc}"
            self._mark_failed(source_id, project_id, actor, message, tenant_id)
            raise AppError(422, "SOURCE_READ_FAILED", message) from exc

    def mapping(
        self,
        project_id: str,
        source_id: str,
        relative_path: str,
        sheet_name: str,
        tenant_id: str = "1",
    ) -> dict:
        source = self.get_source(project_id, source_id, tenant_id)
        source = self.get_source_with_config(source, project_id, source_id, tenant_id)
        if source["access_mode"] == "database":
            from app.database_reader import preview_database

            return suggest_mapping_from_preview(
                preview_database(source, relative_path, sheet_name, 20), source_id
            )
        return suggest_mapping(source, relative_path, sheet_name)

    def test_connection(self, project_id: str, source_id: str, tenant_id: str = "1") -> dict:
        source = self.get_source(project_id, source_id, tenant_id)
        source = self.get_source_with_config(source, project_id, source_id, tenant_id)
        if source["access_mode"] != "database":
            return {
                "ok": True,
                "access_mode": source["access_mode"],
                "message": "文件/SFTP 数据源通过预览验证，无需数据库连接测试",
            }
        from app.database_reader import test_connection

        return test_connection(source)

    def confirm(
        self,
        project_id: str,
        source_id: str,
        payload: ConfirmAssetsRequest,
        actor: str,
        tenant_id: str = "1",
    ) -> dict:
        now = now_iso()
        with self.db.transaction() as conn:
            self._project_row(conn, project_id, tenant_id)
            source_row = conn.execute(
                "SELECT * FROM data_sources WHERE id = ? AND project_id = ? AND tenant_id = ?",
                (source_id, project_id, tenant_id),
            ).fetchone()
            if source_row is None:
                raise AppError(404, "SOURCE_NOT_FOUND", f"找不到数据源 {source_id}")
            token_row = conn.execute(
                "SELECT * FROM preview_tokens WHERE token = ? AND tenant_id = ? "
                "AND project_id = ? AND data_source_id = ?",
                (payload.preview_token, tenant_id, project_id, source_id),
            ).fetchone()
            if token_row is None:
                raise AppError(409, "PREVIEW_TOKEN_INVALID", "预览确认令牌不存在，请重新预览")
            if token_row["used_at"]:
                raise AppError(409, "PREVIEW_TOKEN_USED", "预览确认令牌已使用，请重新预览")
            if token_row["expires_at"] < now:
                raise AppError(409, "PREVIEW_TOKEN_EXPIRED", "预览确认令牌已过期，请重新预览")
            if token_row["relative_path"] and any(
                asset.relative_path != token_row["relative_path"] for asset in payload.assets
            ):
                raise AppError(409, "PREVIEW_SCOPE_MISMATCH", "确认内容与预览范围不一致，请重新预览")
            if token_row["sheet_name"] and any(
                asset.sheet_name != token_row["sheet_name"] for asset in payload.assets
            ):
                raise AppError(409, "PREVIEW_SCOPE_MISMATCH", "确认内容与预览工作表不一致，请重新预览")

            technical_names = [asset.technical_name for asset in payload.assets]
            if len(technical_names) != len(set(technical_names)):
                raise AppError(422, "VALIDATION_ERROR", "同一数据源内资产技术名称不能重复")

            created = 0
            updated = 0
            returned_assets = []
            for asset in payload.assets:
                existing = conn.execute(
                    "SELECT * FROM assets WHERE project_id = ? AND data_source_id = ? "
                    "AND technical_name = ? AND tenant_id = ?",
                    (project_id, source_id, asset.technical_name, tenant_id),
                ).fetchone()
                sensitivity = _asset_sensitivity([field.sensitivity_level for field in asset.fields])
                if existing:
                    asset_id = existing["id"]
                    conn.execute(
                        """
                        UPDATE assets SET business_name = ?, domain = ?, relative_path = ?,
                            sheet_name = ?, row_count = ?, field_count = ?,
                            sensitivity_level = ?, updated_at = ?
                        WHERE id = ? AND tenant_id = ?
                        """,
                        (
                            asset.business_name,
                            asset.domain,
                            asset.relative_path,
                            asset.sheet_name,
                            asset.row_count,
                            len(asset.fields),
                            sensitivity,
                            now,
                            asset_id,
                            tenant_id,
                        ),
                    )
                    conn.execute("DELETE FROM fields WHERE asset_id = ?", (asset_id,))
                    action = "asset.updated"
                    updated += 1
                else:
                    asset_id = self._next_id(conn, "AST", tenant_id)
                    conn.execute(
                        """
                        INSERT INTO assets(
                            id, tenant_id, project_id, data_source_id, business_name,
                            technical_name, domain, relative_path, sheet_name, row_count,
                            field_count, sensitivity_level, quality_score, owner_id,
                            created_at, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, '', ?, ?)
                        """,
                        (
                            asset_id, tenant_id, project_id, source_id, asset.business_name,
                            asset.technical_name, asset.domain, asset.relative_path,
                            asset.sheet_name, asset.row_count, len(asset.fields),
                            sensitivity, now, now,
                        ),
                    )
                    action = "asset.created"
                    created += 1
                for position, field in enumerate(asset.fields):
                    conn.execute(
                        """
                        INSERT INTO fields(
                            id, tenant_id, asset_id, name, business_name, data_type,
                            nullable, position, sensitivity_level, null_rate,
                            distinct_count, sample_masked, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            f"FLD-{secrets.token_hex(8)}",
                            tenant_id,
                            asset_id,
                            field.name,
                            field.business_name,
                            field.data_type,
                            1 if field.nullable else 0,
                            field.position if field.position else position,
                            field.sensitivity_level,
                            field.null_rate,
                            field.distinct_count,
                            field.sample_masked,
                            now,
                        ),
                    )
                self._write_audit(
                    conn,
                    "asset",
                    asset_id,
                    action,
                    actor,
                    {
                        "project_id": project_id,
                        "source_id": source_id,
                        "technical_name": asset.technical_name,
                        "business_name": asset.business_name,
                        "row_count": asset.row_count,
                        "field_count": len(asset.fields),
                    },
                    tenant_id,
                )
                returned_assets.append(
                    self._asset_from_conn(conn, project_id, asset_id, tenant_id)
                )

            asset_count = conn.execute(
                "SELECT COUNT(*) AS n FROM assets WHERE project_id = ? AND data_source_id = ? "
                "AND tenant_id = ?",
                (project_id, source_id, tenant_id),
            ).fetchone()["n"]
            conn.execute(
                "UPDATE data_sources SET status = 'connected', last_error = '', asset_count = ?, "
                "updated_at = ? WHERE id = ? AND tenant_id = ?",
                (asset_count, now, source_id, tenant_id),
            )
            conn.execute(
                "UPDATE preview_tokens SET used_at = ? WHERE token = ?",
                (now, payload.preview_token),
            )
            self._write_audit(
                conn,
                "data_source",
                source_id,
                "source.assets_confirmed",
                actor,
                {
                    "project_id": project_id,
                    "created": created,
                    "updated": updated,
                    "asset_count": asset_count,
                },
                tenant_id,
            )
            source_row = conn.execute(
                "SELECT * FROM data_sources WHERE id = ?", (source_id,)
            ).fetchone()
        return {
            "source": self._row_to_source(source_row),
            "assets": returned_assets,
            "created": created,
            "updated": updated,
            "asset_count": asset_count,
        }

    def list_assets(
        self,
        project_id: str,
        query: str = "",
        source_id: str = "",
        domain: str = "",
        sensitivity_level: str = "",
        limit: int = 50,
        offset: int = 0,
        tenant_id: str = "1",
    ) -> tuple[list[dict], int, dict]:
        conn = self.db.connect()
        try:
            self._project_row(conn, project_id, tenant_id)
            clauses = ["a.tenant_id = ?", "a.project_id = ?"]
            params: list[object] = [tenant_id, project_id]
            if query:
                like = f"%{query}%"
                clauses.append("(a.business_name LIKE ? OR a.technical_name LIKE ?)")
                params.extend([like, like])
            if source_id:
                clauses.append("a.data_source_id = ?")
                params.append(source_id)
            if domain:
                clauses.append("a.domain = ?")
                params.append(domain)
            if sensitivity_level in {"low", "medium", "high"}:
                clauses.append("a.sensitivity_level = ?")
                params.append(sensitivity_level)
            where = f"WHERE {' AND '.join(clauses)}"
            total = conn.execute(
                f"SELECT COUNT(*) AS n FROM assets a {where}", params
            ).fetchone()["n"]
            rows = conn.execute(
                f"""
                SELECT a.*, s.name AS source_name, s.system AS source_system,
                       s.source_type AS source_type
                FROM assets a JOIN data_sources s ON s.id = a.data_source_id
                {where}
                ORDER BY a.updated_at DESC, a.id DESC LIMIT ? OFFSET ?
                """,
                [*params, limit, offset],
            ).fetchall()
            stats = conn.execute(
                "SELECT COALESCE(SUM(row_count), 0) AS rows, "
                "COALESCE(SUM(field_count), 0) AS fields FROM assets "
                "WHERE tenant_id = ? AND project_id = ?",
                (tenant_id, project_id),
            ).fetchone()
            items = [self._row_to_asset(row) for row in rows]
            return items, total, {"rows": stats["rows"], "fields": stats["fields"]}
        finally:
            conn.close()

    def get_asset(self, project_id: str, asset_id: str, tenant_id: str = "1") -> dict:
        conn = self.db.connect()
        try:
            asset = self._asset_from_conn(conn, project_id, asset_id, tenant_id)
        finally:
            conn.close()
        if asset is None:
            raise AppError(404, "ASSET_NOT_FOUND", f"找不到资产 {asset_id}")
        return asset

    def source_audit(self, project_id: str, source_id: str, tenant_id: str = "1") -> list[dict]:
        self.get_source(project_id, source_id, tenant_id)
        return self._audit_events("data_source", source_id, tenant_id)

    def _mark_failed(self, source_id: str, project_id: str, actor: str, message: str, tenant_id: str) -> None:
        with self.db.transaction() as conn:
            conn.execute(
                "UPDATE data_sources SET status = 'failed', last_error = ?, updated_at = ? "
                "WHERE id = ? AND project_id = ? AND tenant_id = ?",
                (message[:500], now_iso(), source_id, project_id, tenant_id),
            )
            self._write_audit(
                conn,
                "data_source",
                source_id,
                "source.failed",
                actor,
                {"project_id": project_id, "message": message[:500]},
                tenant_id,
            )

    def _project_row(self, conn, project_id: str, tenant_id: str):
        row = conn.execute(
            "SELECT * FROM projects WHERE id = ? AND tenant_id = ?",
            (project_id, tenant_id),
        ).fetchone()
        if row is None:
            raise AppError(404, "PROJECT_NOT_FOUND", f"找不到项目 {project_id}")
        return row

    def _next_id(self, conn, prefix: str, tenant_id: str) -> str:
        day = f"{date.today():%Y%m%d}"
        row = conn.execute(
            f"SELECT id FROM {'data_sources' if prefix == 'SRC' else 'assets'} "
            "WHERE id LIKE ? AND tenant_id = ? ORDER BY id DESC LIMIT 1",
            (f"{prefix}-{day}-%", tenant_id),
        ).fetchone()
        sequence = int(row["id"].rsplit("-", 1)[1]) + 1 if row else 1
        return f"{prefix}-{day}-{sequence:03d}"

    def _row_to_source(self, row) -> dict:
        config = json.loads(row["config_json"] or "{}")
        safe_config = {
            key: value
            for key, value in config.items()
            if key not in {"credential_env", "private_key_path", "password", "secret_enc"}
        }
        safe_config["credential_configured"] = bool(config.get("credential_env"))
        safe_config["secret_configured"] = bool(config.get("secret_enc"))
        safe_config["private_key_configured"] = bool(config.get("private_key_path"))
        return {
            "id": row["id"],
            "tenant_id": row["tenant_id"],
            "project_id": row["project_id"],
            "name": row["name"],
            "system": row["system"],
            "source_type": row["source_type"],
            "source_type_label": SOURCE_TYPE_LABELS.get(row["source_type"], row["source_type"]),
            "access_mode": row["access_mode"],
            "path": row["path"],
            "owner": row["owner"],
            "status": row["status"],
            "status_label": SOURCE_STATUS_LABELS.get(row["status"], row["status"]),
            "config": safe_config,
            "asset_count": row["asset_count"],
            "last_error": row["last_error"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    def get_source_with_config(
        self, source: dict, project_id: str, source_id: str, tenant_id: str
    ) -> dict:
        conn = self.db.connect()
        try:
            row = conn.execute(
                "SELECT config_json FROM data_sources WHERE id = ? AND project_id = ? "
                "AND tenant_id = ?",
                (source_id, project_id, tenant_id),
            ).fetchone()
        finally:
            conn.close()
        return {**source, "config": json.loads(row["config_json"] or "{}") if row else {}}

    def _row_to_asset(self, row) -> dict:
        return {
            "id": row["id"],
            "tenant_id": row["tenant_id"],
            "project_id": row["project_id"],
            "data_source_id": row["data_source_id"],
            "source_name": row["source_name"] if "source_name" in row.keys() else "",
            "source_system": row["source_system"] if "source_system" in row.keys() else "",
            "business_name": row["business_name"],
            "technical_name": row["technical_name"],
            "domain": row["domain"],
            "relative_path": row["relative_path"],
            "sheet_name": row["sheet_name"],
            "row_count": row["row_count"],
            "field_count": row["field_count"],
            "sensitivity_level": row["sensitivity_level"],
            "quality_score": row["quality_score"],
            "owner_id": row["owner_id"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    def _asset_from_conn(self, conn, project_id: str, asset_id: str, tenant_id: str) -> dict | None:
        row = conn.execute(
            """
            SELECT a.*, s.name AS source_name, s.system AS source_system,
                   s.source_type AS source_type
            FROM assets a JOIN data_sources s ON s.id = a.data_source_id
            WHERE a.id = ? AND a.project_id = ? AND a.tenant_id = ?
            """,
            (asset_id, project_id, tenant_id),
        ).fetchone()
        if row is None:
            return None
        asset = self._row_to_asset(row)
        fields = conn.execute(
            "SELECT * FROM fields WHERE asset_id = ? ORDER BY position, name", (asset_id,)
        ).fetchall()
        asset["fields"] = [
            {
                "id": field["id"],
                "name": field["name"],
                "business_name": field["business_name"],
                "data_type": field["data_type"],
                "nullable": bool(field["nullable"]),
                "position": field["position"],
                "sensitivity_level": field["sensitivity_level"],
                "null_rate": field["null_rate"],
                "distinct_count": field["distinct_count"],
                "sample_masked": field["sample_masked"],
            }
            for field in fields
        ]
        return asset

    def _audit_events(self, entity_type: str, entity_id: str, tenant_id: str) -> list[dict]:
        conn = self.db.connect()
        try:
            rows = conn.execute(
                "SELECT * FROM audit_events WHERE entity_type = ? AND entity_id = ? "
                "AND tenant_id = ? ORDER BY id DESC",
                (entity_type, entity_id, tenant_id),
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

    def _write_audit(
        self,
        conn,
        entity_type: str,
        entity_id: str,
        action: str,
        actor: str,
        detail: dict,
        tenant_id: str,
    ) -> None:
        conn.execute(
            "INSERT INTO audit_events("
            "entity_type, entity_id, action, actor, detail_json, tenant_id, created_at"
            ") VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                entity_type,
                entity_id,
                action,
                actor,
                json.dumps(detail, ensure_ascii=False, default=str),
                tenant_id,
                now_iso(),
            ),
        )


def _asset_sensitivity(levels: list[str]) -> str:
    if "high" in levels:
        return "high"
    if "medium" in levels:
        return "medium"
    return "low"
