from __future__ import annotations

import json
import secrets
import time
from datetime import date

from app.db import Database, now_iso
from app.errors import AppError
from app.rule_engine import evaluate, load_context
from app.rules import RULE_BY_ID, RULE_CATALOG_VERSION
from app.source_repository import SourceRepository


class ScanRepository:
    def __init__(self, db: Database, sources: SourceRepository):
        self.db = db
        self.sources = sources

    def run_now(
        self,
        project_id: str,
        rule_ids: list[str] | None,
        actor: str,
        tenant_id: str = "1",
    ) -> dict:
        start = time.perf_counter()
        with self.db.transaction() as conn:
            project = conn.execute(
                "SELECT * FROM projects WHERE id = ? AND tenant_id = ?",
                (project_id, tenant_id),
            ).fetchone()
            if project is None:
                raise AppError(404, "PROJECT_NOT_FOUND", f"找不到项目 {project_id}")
            if project["status"] != "active":
                raise AppError(409, "PROJECT_NOT_ACTIVE", "请先启动体检项目，再执行扫描")
            scan_id = self._next_id(conn, "SCAN", "scans", tenant_id)
            now = now_iso()
            conn.execute(
                """
                INSERT INTO scans(
                    id, tenant_id, project_id, status, rule_catalog_version,
                    started_at, finished_at, stats_json, error_json, created_at
                ) VALUES (?, ?, ?, 'running', ?, ?, NULL, '{}', '{}', ?)
                """,
                (scan_id, tenant_id, project_id, RULE_CATALOG_VERSION, now, now),
            )
            self._write_audit(
                conn, "scan", scan_id, "scan.started", actor,
                {"project_id": project_id, "rule_ids": rule_ids or "all"}, tenant_id,
            )

        try:
            context = load_context(project_id, self.sources, tenant_id)
            baselines = self._load_baselines(project_id, tenant_id)
            results = evaluate(context, rule_ids, baselines)
            stats = self._save_results(
                scan_id, project_id, context, results, actor, tenant_id, start
            )
        except Exception as exc:
            with self.db.transaction() as conn:
                conn.execute(
                    "UPDATE scans SET status = 'failed', finished_at = ?, error_json = ? "
                    "WHERE id = ? AND tenant_id = ?",
                    (
                        now_iso(),
                        json.dumps({"message": str(exc)}, ensure_ascii=False),
                        scan_id,
                        tenant_id,
                    ),
                )
                self._write_audit(
                    conn, "scan", scan_id, "scan.failed", actor,
                    {"project_id": project_id, "message": str(exc)[:500]}, tenant_id,
                )
            raise
        return self.get_scan(project_id, scan_id, tenant_id)

    def list_scans(
        self, project_id: str, limit: int = 50, offset: int = 0, tenant_id: str = "1"
    ) -> tuple[list[dict], int]:
        conn = self.db.connect()
        try:
            total = conn.execute(
                "SELECT COUNT(*) AS n FROM scans WHERE tenant_id = ? AND project_id = ?",
                (tenant_id, project_id),
            ).fetchone()["n"]
            rows = conn.execute(
                "SELECT * FROM scans WHERE tenant_id = ? AND project_id = ? "
                "ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?",
                (tenant_id, project_id, limit, offset),
            ).fetchall()
            return [self._row_to_scan(row) for row in rows], total
        finally:
            conn.close()

    def get_scan(self, project_id: str, scan_id: str, tenant_id: str = "1") -> dict:
        conn = self.db.connect()
        try:
            row = conn.execute(
                "SELECT * FROM scans WHERE id = ? AND project_id = ? AND tenant_id = ?",
                (scan_id, project_id, tenant_id),
            ).fetchone()
        finally:
            conn.close()
        if row is None:
            raise AppError(404, "SCAN_NOT_FOUND", f"找不到扫描 {scan_id}")
        return self._row_to_scan(row)

    def list_rule_runs(
        self, project_id: str, scan_id: str, tenant_id: str = "1"
    ) -> list[dict]:
        self.get_scan(project_id, scan_id, tenant_id)
        conn = self.db.connect()
        try:
            rows = conn.execute(
                "SELECT * FROM rule_runs WHERE scan_id = ? AND tenant_id = ? "
                "ORDER BY rule_id, asset_id",
                (scan_id, tenant_id),
            ).fetchall()
            return [
                {
                    "id": row["id"],
                    "rule_id": row["rule_id"],
                    "asset_id": row["asset_id"],
                    "status": row["status"],
                    "affected_count": row["affected_count"],
                    "evidence": json.loads(row["evidence_json"]),
                    "error": row["error"],
                    "created_at": row["created_at"],
                }
                for row in rows
            ]
        finally:
            conn.close()

    def list_findings(
        self,
        project_id: str,
        scan_id: str = "",
        severity: str = "",
        status: str = "",
        rule_id: str = "",
        query: str = "",
        limit: int = 100,
        offset: int = 0,
        tenant_id: str = "1",
    ) -> tuple[list[dict], int, dict]:
        conn = self.db.connect()
        try:
            clauses = ["f.tenant_id = ?", "f.project_id = ?"]
            params: list[object] = [tenant_id, project_id]
            if scan_id:
                clauses.append("f.scan_id = ?")
                params.append(scan_id)
            if severity in {"high", "medium", "low"}:
                clauses.append("f.severity = ?")
                params.append(severity)
            if status:
                clauses.append("f.status = ?")
                params.append(status)
            if rule_id:
                clauses.append("f.rule_id = ?")
                params.append(rule_id)
            if query:
                like = f"%{query}%"
                clauses.append("(f.rule_id LIKE ? OR f.impact LIKE ? OR a.business_name LIKE ?)")
                params.extend([like, like, like])
            where = f"WHERE {' AND '.join(clauses)}"
            total = conn.execute(
                f"SELECT COUNT(*) AS n FROM findings f LEFT JOIN assets a ON a.id = f.asset_id {where}",
                params,
            ).fetchone()["n"]
            rows = conn.execute(
                f"""
                SELECT f.*, a.business_name AS asset_name, a.technical_name
                FROM findings f LEFT JOIN assets a ON a.id = f.asset_id
                {where}
                ORDER BY CASE f.severity WHEN 'high' THEN 0 WHEN 'medium' THEN 1 ELSE 2 END,
                         f.updated_at DESC LIMIT ? OFFSET ?
                """,
                [*params, limit, offset],
            ).fetchall()
            items = [self._row_to_finding(conn, row) for row in rows]
            stats = {
                "high": conn.execute(
                    "SELECT COUNT(*) AS n FROM findings WHERE tenant_id = ? AND project_id = ? AND severity = 'high'",
                    (tenant_id, project_id),
                ).fetchone()["n"],
                "medium": conn.execute(
                    "SELECT COUNT(*) AS n FROM findings WHERE tenant_id = ? AND project_id = ? AND severity = 'medium'",
                    (tenant_id, project_id),
                ).fetchone()["n"],
                "low": conn.execute(
                    "SELECT COUNT(*) AS n FROM findings WHERE tenant_id = ? AND project_id = ? AND severity = 'low'",
                    (tenant_id, project_id),
                ).fetchone()["n"],
            }
            return items, total, stats
        finally:
            conn.close()

    def get_finding(self, project_id: str, finding_id: str, tenant_id: str = "1") -> dict:
        conn = self.db.connect()
        try:
            row = conn.execute(
                "SELECT f.*, a.business_name AS asset_name, a.technical_name "
                "FROM findings f LEFT JOIN assets a ON a.id = f.asset_id "
                "WHERE f.id = ? AND f.project_id = ? AND f.tenant_id = ?",
                (finding_id, project_id, tenant_id),
            ).fetchone()
            if row is None:
                raise AppError(404, "FINDING_NOT_FOUND", f"找不到问题 {finding_id}")
            return self._row_to_finding(conn, row)
        finally:
            conn.close()

    def _save_results(
        self,
        scan_id: str,
        project_id: str,
        context,
        results,
        actor: str,
        tenant_id: str,
        start: float,
    ) -> dict:
        now = now_iso()
        counts = {"pass": 0, "fail": 0, "not_applicable": 0, "error": 0}
        findings_count = 0
        with self.db.transaction() as conn:
            for index, (rule, result) in enumerate(results, start=1):
                counts[result.status] += 1
                conn.execute(
                    """
                    INSERT INTO rule_runs(
                        id, tenant_id, project_id, scan_id, rule_id, asset_id,
                        status, affected_count, evidence_json, error, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        f"RUN-{scan_id}-{index:04d}",
                        tenant_id,
                        project_id,
                        scan_id,
                        rule.id,
                        result.asset_id,
                        result.status,
                        result.affected_count,
                        json.dumps(result.evidence, ensure_ascii=False, default=str),
                        result.error,
                        now,
                    ),
                )
                if result.baseline and result.baseline_key:
                    conn.execute(
                        """
                        INSERT INTO rule_baselines(
                            tenant_id, project_id, rule_id, asset_id, baseline_key,
                            value_json, captured_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(tenant_id, project_id, rule_id, asset_id, baseline_key)
                        DO UPDATE SET value_json = excluded.value_json, captured_at = excluded.captured_at
                        """,
                        (
                            tenant_id, project_id, rule.id, result.asset_id or "",
                            result.baseline_key,
                            json.dumps(result.baseline, ensure_ascii=False, default=str),
                            now,
                        ),
                    )
                if result.status != "fail":
                    continue
                asset = next(
                    (item for item in context.assets if item.asset["id"] == result.asset_id),
                    None,
                )
                if asset is None:
                    continue
                field_ids = [
                    field["id"] for field in asset.fields if field["name"] in result.field_names
                ]
                dedupe_key = (
                    f"{rule.id}|{asset.asset['id']}|"
                    f"{','.join(sorted(field_ids))}|{result.evidence_key}"
                )
                existing = conn.execute(
                    "SELECT * FROM findings WHERE tenant_id = ? AND project_id = ? "
                    "AND dedupe_key = ?",
                    (tenant_id, project_id, dedupe_key),
                ).fetchone()
                if existing:
                    conn.execute(
                        """
                        UPDATE findings SET scan_id = ?, severity = ?, affected_count = ?,
                            evidence_json = ?, impact = ?, recommendation = ?, owner = ?,
                            last_seen = ?, updated_at = ?
                        WHERE id = ?
                        """,
                        (
                            scan_id, rule.severity, result.affected_count,
                            json.dumps(result.evidence, ensure_ascii=False, default=str),
                            rule.impact, rule.recommendation, rule.owner,
                            now, now, existing["id"],
                        ),
                    )
                    self._write_audit(
                        conn, "finding", existing["id"], "finding.updated", actor,
                        {"scan_id": scan_id, "rule_id": rule.id, "affected_count": result.affected_count},
                        tenant_id,
                    )
                else:
                    finding_id = self._next_id(conn, "FND", "findings", tenant_id)
                    conn.execute(
                        """
                        INSERT INTO findings(
                            id, tenant_id, project_id, scan_id, rule_id, asset_id,
                            field_ids_json, severity, status, affected_count, evidence_json,
                            impact, recommendation, owner, first_seen, last_seen,
                            dismissed_reason, dedupe_key, created_at, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?, ?, ?, ?, ?, '', ?, ?, ?)
                        """,
                        (
                            finding_id, tenant_id, project_id, scan_id, rule.id,
                            asset.asset["id"], json.dumps(field_ids), rule.severity,
                            result.affected_count,
                            json.dumps(result.evidence, ensure_ascii=False, default=str),
                            rule.impact, rule.recommendation, rule.owner,
                            now, now, dedupe_key, now, now,
                        ),
                    )
                    self._write_audit(
                        conn, "finding", finding_id, "finding.created", actor,
                        {"scan_id": scan_id, "rule_id": rule.id, "asset_id": asset.asset["id"]},
                        tenant_id,
                    )
                findings_count += 1

            duration_ms = int((time.perf_counter() - start) * 1000)
            error_count = counts["error"] + len(context.load_errors)
            status = "partial" if error_count else "completed"
            stats = {
                "assets": len(context.assets),
                "fields": sum(len(asset.fields) for asset in context.assets),
                "rules": len({rule.id for rule, _ in results}),
                "rule_results": len(results),
                "findings": findings_count,
                "errors": error_count,
                "duration_ms": duration_ms,
                "status_counts": counts,
            }
            conn.execute(
                "UPDATE scans SET status = ?, finished_at = ?, stats_json = ?, error_json = ? "
                "WHERE id = ? AND tenant_id = ?",
                (
                    status,
                    now_iso(),
                    json.dumps(stats, ensure_ascii=False),
                    json.dumps({"load_errors": context.load_errors}, ensure_ascii=False),
                    scan_id,
                    tenant_id,
                ),
            )
            self._write_audit(
                conn, "scan", scan_id, "scan.completed", actor,
                {"project_id": project_id, "status": status, "stats": stats}, tenant_id,
            )
        return stats

    def _load_baselines(self, project_id: str, tenant_id: str) -> dict:
        conn = self.db.connect()
        try:
            rows = conn.execute(
                "SELECT * FROM rule_baselines WHERE tenant_id = ? AND project_id = ?",
                (tenant_id, project_id),
            ).fetchall()
        finally:
            conn.close()
        return {
            (row["rule_id"], row["asset_id"], row["baseline_key"]): json.loads(row["value_json"])
            for row in rows
        }

    def _row_to_scan(self, row) -> dict:
        return {
            "id": row["id"],
            "tenant_id": row["tenant_id"],
            "project_id": row["project_id"],
            "status": row["status"],
            "rule_catalog_version": row["rule_catalog_version"],
            "started_at": row["started_at"],
            "finished_at": row["finished_at"],
            "stats": json.loads(row["stats_json"] or "{}"),
            "errors": json.loads(row["error_json"] or "{}"),
            "created_at": row["created_at"],
        }

    def _row_to_finding(self, conn, row) -> dict:
        field_ids = json.loads(row["field_ids_json"] or "[]")
        field_names = []
        if field_ids:
            placeholders = ",".join("?" for _ in field_ids)
            fields = conn.execute(
                f"SELECT name FROM fields WHERE id IN ({placeholders})", field_ids
            ).fetchall()
            field_names = [field["name"] for field in fields]
        rule = RULE_BY_ID.get(row["rule_id"])
        return {
            "id": row["id"],
            "tenant_id": row["tenant_id"],
            "project_id": row["project_id"],
            "scan_id": row["scan_id"],
            "rule_id": row["rule_id"],
            "rule_name": rule.name if rule else row["rule_id"],
            "dimension": rule.dimension if rule else "",
            "asset_id": row["asset_id"],
            "asset_name": row["asset_name"] if "asset_name" in row.keys() else "",
            "technical_name": row["technical_name"] if "technical_name" in row.keys() else "",
            "field_ids": field_ids,
            "field_names": field_names,
            "severity": row["severity"],
            "status": row["status"],
            "affected_count": row["affected_count"],
            "evidence": json.loads(row["evidence_json"] or "{}"),
            "impact": row["impact"],
            "recommendation": row["recommendation"],
            "owner": row["owner"],
            "first_seen": row["first_seen"],
            "last_seen": row["last_seen"],
            "dismissed_reason": row["dismissed_reason"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    def _next_id(self, conn, prefix: str, table: str, tenant_id: str) -> str:
        day = f"{date.today():%Y%m%d}"
        row = conn.execute(
            f"SELECT id FROM {table} WHERE id LIKE ? AND tenant_id = ? ORDER BY id DESC LIMIT 1",
            (f"{prefix}-{day}-%", tenant_id),
        ).fetchone()
        sequence = int(row["id"].rsplit("-", 1)[1]) + 1 if row else 1
        return f"{prefix}-{day}-{sequence:03d}"

    def _write_audit(self, conn, entity_type: str, entity_id: str, action: str, actor: str, detail: dict, tenant_id: str) -> None:
        conn.execute(
            "INSERT INTO audit_events("
            "entity_type, entity_id, action, actor, detail_json, tenant_id, created_at"
            ") VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                entity_type, entity_id, action, actor,
                json.dumps(detail, ensure_ascii=False, default=str),
                tenant_id, now_iso(),
            ),
        )
