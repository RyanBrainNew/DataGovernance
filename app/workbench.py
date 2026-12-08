from __future__ import annotations

import json

from app.delivery import DeliveryRepository
from app.errors import AppError
from app.repository import ProjectRepository
from app.report import ReportRepository
from app.rules import RULE_BY_ID
from app.scan_repository import ScanRepository
from app.source_repository import SourceRepository


EVENT_LABELS = {
    "project.created": "创建项目",
    "project.updated": "修改项目",
    "project.activated": "启动项目",
    "project.archived": "归档项目",
    "source.created": "登记数据源",
    "source.previewed": "脱敏预览",
    "source.assets_confirmed": "确认资产",
    "source.failed": "数据源失败",
    "scan.started": "开始扫描",
    "scan.completed": "扫描完成",
    "scan.failed": "扫描失败",
    "scan.cleaned": "清理临时文件",
    "finding.created": "发现新问题",
    "finding.updated": "更新问题",
    "finding.status_changed": "问题状态变更",
    "finding.assigned": "分派问题",
    "report.generating": "生成报告",
    "report.generated": "报告完成",
    "report.failed": "报告失败",
    "delivery.created": "创建交付链接",
    "delivery.confirmed": "客户确认交付",
    "agent.prepared": "AI 准备确认单",
    "agent.committed": "AI 建议已确认",
    "agent.commit_failed": "AI 建议执行失败",
}


class WorkbenchRepository:
    """只读聚合视图，不改变项目、扫描、报告或交付的业务流程。"""

    def __init__(
        self,
        db,
        projects: ProjectRepository,
        sources: SourceRepository,
        scans: ScanRepository,
        reports: ReportRepository,
        deliveries: DeliveryRepository,
        agent,
    ):
        self.db = db
        self.projects = projects
        self.sources = sources
        self.scans = scans
        self.reports = reports
        self.deliveries = deliveries
        self.agent = agent

    def get(self, project_id: str, tenant_id: str = "1") -> dict:
        project = self.projects.get(project_id, tenant_id)
        source_items, source_total = self.sources.list_sources(
            project_id, limit=100, tenant_id=tenant_id
        )
        asset_items, asset_total, asset_stats = self.sources.list_assets(
            project_id, limit=200, tenant_id=tenant_id
        )
        source_counts = {"connected": 0, "pending": 0, "failed": 0}
        for item in source_items:
            status = item.get("status")
            if status in source_counts:
                source_counts[status] += 1

        scan_items, scan_total = self.scans.list_scans(
            project_id, limit=10, tenant_id=tenant_id
        )
        latest_scan = scan_items[0] if scan_items else None
        finding_items, finding_total, finding_severity = self.scans.list_findings(
            project_id, limit=6, tenant_id=tenant_id
        )
        finding_status, finding_rules = self._finding_distribution(
            project_id, tenant_id
        )

        report_data = self.reports.list(project_id, tenant_id, limit=10)
        report_items = report_data["items"]
        report_total = report_data["total"]
        latest_report = report_items[0] if report_items else None
        delivery = None
        delivery_status = "none"
        if latest_report:
            try:
                delivery = self.deliveries.get(
                    project_id, latest_report["id"], tenant_id
                )
                delivery_status = delivery["status"]
            except AppError as exc:
                if exc.status_code != 404:
                    raise

        try:
            agent_status = self.agent.project_status(project_id, tenant_id)
        except AppError:
            agent_status = {}

        sensitivity = {"high": 0, "medium": 0, "low": 0}
        domains: dict[str, int] = {}
        for item in asset_items:
            level = item.get("sensitivity_level")
            if level in sensitivity:
                sensitivity[level] += 1
            domain = (item.get("domain") or "未分类").strip() or "未分类"
            domains[domain] = domains.get(domain, 0) + 1

        return {
            "project": project,
            "sources": {
                "total": source_total,
                **source_counts,
                "items": source_items[:20],
            },
            "assets": {
                "total": asset_total,
                "rows": asset_stats.get("rows", 0),
                "fields": asset_stats.get("fields", 0),
                "sensitivity": sensitivity,
                "domains": [
                    {"name": name, "count": count}
                    for name, count in sorted(
                        domains.items(), key=lambda item: (-item[1], item[0])
                    )
                ],
            },
            "scan": {
                "total": scan_total,
                "latest": latest_scan,
                "items": scan_items,
            },
            "findings": {
                "total": finding_total,
                "severity": finding_severity,
                "status": finding_status,
                "by_rule": finding_rules,
                "recent": finding_items,
            },
            "report": {
                "total": report_total,
                "latest": latest_report,
            },
            "delivery": {
                "status": delivery_status,
                "item": delivery,
            },
            "agent": agent_status,
            "events": self._events(project_id, tenant_id),
        }

    def _finding_distribution(
        self, project_id: str, tenant_id: str
    ) -> tuple[dict[str, int], list[dict]]:
        conn = self.db.connect()
        try:
            status_rows = conn.execute(
                "SELECT status, COUNT(*) AS n FROM findings "
                "WHERE tenant_id = ? AND project_id = ? GROUP BY status",
                (tenant_id, project_id),
            ).fetchall()
            rule_rows = conn.execute(
                "SELECT rule_id, COUNT(*) AS n, "
                "COALESCE(SUM(affected_count), 0) AS affected "
                "FROM findings WHERE tenant_id = ? AND project_id = ? "
                "GROUP BY rule_id ORDER BY n DESC, rule_id LIMIT 8",
                (tenant_id, project_id),
            ).fetchall()
        finally:
            conn.close()
        status = {row["status"]: row["n"] for row in status_rows}
        rules = []
        for row in rule_rows:
            rule = RULE_BY_ID.get(row["rule_id"])
            rules.append(
                {
                    "rule_id": row["rule_id"],
                    "rule_name": rule.name if rule else row["rule_id"],
                    "dimension": rule.dimension if rule else "",
                    "severity": rule.severity if rule else "",
                    "count": row["n"],
                    "affected_count": row["affected"],
                }
            )
        return status, rules

    def _events(self, project_id: str, tenant_id: str, limit: int = 300) -> list[dict]:
        conn = self.db.connect()
        try:
            rows = conn.execute(
                "SELECT id, entity_type, entity_id, action, actor, detail_json, created_at "
                "FROM audit_events WHERE tenant_id = ? ORDER BY id DESC LIMIT ?",
                (tenant_id, limit),
            ).fetchall()
        finally:
            conn.close()
        items: list[dict] = []
        for row in rows:
            if row["action"].startswith(("finding.", "asset.", "field.")):
                continue
            detail = json.loads(row["detail_json"] or "{}")
            if not (
                (row["entity_type"] == "project" and row["entity_id"] == project_id)
                or detail.get("project_id") == project_id
            ):
                continue
            items.append(
                {
                    "id": row["id"],
                    "entity_type": row["entity_type"],
                    "entity_id": row["entity_id"],
                    "action": row["action"],
                    "label": EVENT_LABELS.get(row["action"], row["action"]),
                    "actor": row["actor"],
                    "detail": detail,
                    "created_at": row["created_at"],
                }
            )
            if len(items) >= 12:
                break
        return items
