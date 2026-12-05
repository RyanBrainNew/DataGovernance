from __future__ import annotations

import json
import secrets
from datetime import date

from app.config import public_base_url
from app.db import Database, now_iso
from app.errors import AppError
from app.report import ReportRepository


class DeliveryRepository:
    def __init__(self, db: Database, reports: ReportRepository):
        self.db = db
        self.reports = reports

    def create_or_get(
        self, project_id: str, report_id: str, actor: str, tenant_id: str = "1"
    ) -> dict:
        report = self.reports.get(project_id, report_id, tenant_id)
        if report["status"] != "completed":
            raise AppError(409, "DELIVERY_REPORT_NOT_READY", "报告尚未生成完成，不能创建交付链接")
        conn = self.db.connect()
        try:
            row = conn.execute(
                "SELECT * FROM report_deliveries WHERE tenant_id = ? AND report_id = ?",
                (tenant_id, report_id),
            ).fetchone()
        finally:
            conn.close()
        if row is not None:
            return self._row(row)
        delivery_id = self._next_id(tenant_id)
        token = secrets.token_urlsafe(32)
        now = now_iso()
        with self.db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO report_deliveries(
                    id, tenant_id, project_id, report_id, token, status,
                    customer_name, customer_title, note, confirmed_at,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, 'pending', '', '', '', NULL, ?, ?)
                """,
                (delivery_id, tenant_id, project_id, report_id, token, now, now),
            )
            self._audit(conn, delivery_id, "delivery.created", actor, {
                "project_id": project_id, "report_id": report_id,
            }, tenant_id)
        return self.get(project_id, report_id, tenant_id)

    def get(self, project_id: str, report_id: str, tenant_id: str = "1") -> dict:
        conn = self.db.connect()
        try:
            row = conn.execute(
                "SELECT * FROM report_deliveries "
                "WHERE tenant_id = ? AND project_id = ? AND report_id = ?",
                (tenant_id, project_id, report_id),
            ).fetchone()
        finally:
            conn.close()
        if row is None:
            raise AppError(404, "DELIVERY_NOT_FOUND", "该报告还没有客户交付链接")
        return self._row(row)

    def get_by_token(self, token: str) -> dict:
        conn = self.db.connect()
        try:
            row = conn.execute(
                "SELECT * FROM report_deliveries WHERE token = ?", (token,)
            ).fetchone()
        finally:
            conn.close()
        if row is None:
            raise AppError(404, "DELIVERY_LINK_INVALID", "交付链接无效或已失效")
        return self._row(row)

    def public_payload(self, token: str) -> dict:
        delivery = self.get_by_token(token)
        report = self.reports.get(
            delivery["project_id"], delivery["report_id"], delivery["tenant_id"]
        )
        conn = self.db.connect()
        try:
            project = conn.execute(
                "SELECT * FROM projects WHERE id = ? AND tenant_id = ?",
                (delivery["project_id"], delivery["tenant_id"]),
            ).fetchone()
        finally:
            conn.close()
        if project is None:
            raise AppError(404, "PROJECT_NOT_FOUND", "项目不存在")
        scope = json.loads(project["scope_json"] or "{}")
        return {
            "hospital_name": project["hospital_name"],
            "hospital_level": project["hospital_level"],
            "project_id": project["id"],
            "period": [project["start_date"], project["end_date"]],
            "systems": [
                item.get("name") or item.get("code")
                if isinstance(item, dict) else str(item)
                for item in scope.get("systems", [])
            ],
            "report": {
                "id": report["id"],
                "scan_id": report["scan_id"],
                "rule_catalog_version": report["rule_catalog_version"],
                "generated_at": report["generated_at"],
                "summary": report["summary"],
            },
            "delivery": {
                "status": delivery["status"],
                "customer_name": delivery["customer_name"],
                "customer_title": delivery["customer_title"],
                "note": delivery["note"],
                "confirmed_at": delivery["confirmed_at"],
            },
            "html_url": f"/api/delivery/{token}/html",
            "pdf_url": f"/api/delivery/{token}/pdf",
        }

    def confirm(
        self,
        token: str,
        customer_name: str,
        customer_title: str,
        note: str,
        actor: str,
    ) -> dict:
        delivery = self.get_by_token(token)
        if delivery["status"] == "confirmed":
            raise AppError(409, "DELIVERY_ALREADY_CONFIRMED", "该报告已确认，不能重复确认")
        now = now_iso()
        with self.db.transaction() as conn:
            conn.execute(
                """
                UPDATE report_deliveries
                SET status = 'confirmed', customer_name = ?, customer_title = ?,
                    note = ?, confirmed_at = ?, updated_at = ?
                WHERE id = ? AND tenant_id = ?
                """,
                (
                    customer_name, customer_title, note, now, now,
                    delivery["id"], delivery["tenant_id"],
                ),
            )
            self._audit(conn, delivery["id"], "delivery.confirmed", actor, {
                "project_id": delivery["project_id"],
                "report_id": delivery["report_id"],
                "customer_name": customer_name,
                "customer_title": customer_title,
                "note": note,
            }, delivery["tenant_id"])
        return self.public_payload(token)

    def _row(self, row) -> dict:
        return {
            "id": row["id"],
            "tenant_id": row["tenant_id"],
            "project_id": row["project_id"],
            "report_id": row["report_id"],
            "token": row["token"],
            "status": row["status"],
            "customer_name": row["customer_name"],
            "customer_title": row["customer_title"],
            "note": row["note"],
            "confirmed_at": row["confirmed_at"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "read_only_url": f"{public_base_url()}/read/{row['token']}",
        }

    def _next_id(self, tenant_id: str) -> str:
        prefix = f"DLV-{date.today():%Y%m%d}"
        conn = self.db.connect()
        try:
            row = conn.execute(
                "SELECT id FROM report_deliveries WHERE id LIKE ? AND tenant_id = ? "
                "ORDER BY id DESC LIMIT 1",
                (f"{prefix}-%", tenant_id),
            ).fetchone()
        finally:
            conn.close()
        sequence = int(row["id"].rsplit("-", 1)[1]) + 1 if row else 1
        return f"{prefix}-{sequence:03d}"

    def _audit(self, conn, delivery_id: str, action: str, actor: str, detail: dict, tenant_id: str) -> None:
        conn.execute(
            "INSERT INTO audit_events("
            "entity_type, entity_id, action, actor, detail_json, tenant_id, created_at"
            ") VALUES ('delivery', ?, ?, ?, ?, ?, ?)",
            (delivery_id, action, actor, json.dumps(detail, ensure_ascii=False), tenant_id, now_iso()),
        )
