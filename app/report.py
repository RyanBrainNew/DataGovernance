from __future__ import annotations

import html
import json
import logging
import os
from pathlib import Path
from typing import Any

from app.config import data_dir
from app.db import Database, now_iso
from app.errors import AppError
from app.rules import RULE_BY_ID
from app.scan_repository import (
    FINDING_STATUS_LABELS,
    SEVERITY_LABELS,
    ScanRepository,
)


SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}
STATUS_ORDER = {"confirmed": 0, "pending": 1, "remediated": 2, "verified": 3, "false_positive": 4}
DIMENSION_LABELS = {
    "完整性": "完整性",
    "唯一性": "唯一性",
    "一致性": "一致性",
    "及时性": "及时性",
    "有效性": "有效性",
    "合规": "合规",
}
CHROME_CANDIDATES = [
    Path(
        r"C:\Users\Administrator.SC-202402081735\AppData\Local\ms-playwright"
        r"\chromium-1255\chrome-win64\chrome.exe"
    ),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path("/usr/bin/chromium"),
    Path("/usr/bin/chromium-browser"),
    Path("/usr/bin/google-chrome"),
]

logger = logging.getLogger("checkup.report")


def _e(value: Any) -> str:
    return html.escape("" if value is None else str(value))


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, default=str)


def _evidence_snippet(value: Any, limit: int = 180) -> str:
    text = _json(value)
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _grade(score: int) -> str:
    if score >= 85:
        return "优"
    if score >= 70:
        return "良"
    if score >= 55:
        return "中"
    return "待改进"


class ReportRepository:
    def __init__(self, db: Database, scans: ScanRepository):
        self.db = db
        self.scans = scans

    def generate(
        self,
        project_id: str,
        scan_id: str,
        actor: str,
        tenant_id: str = "1",
    ) -> dict:
        logger.info("report generate project=%s scan=%s actor=%s", project_id, scan_id or "latest", actor)
        project = self._project(project_id, tenant_id)
        if scan_id:
            scan = self.scans.get_scan(project_id, scan_id, tenant_id)
        else:
            scans, _ = self.scans.list_scans(project_id, limit=1, tenant_id=tenant_id)
            if not scans:
                raise AppError(409, "REPORT_NO_SCAN", "还没有扫描记录，请先执行扫描")
            scan = scans[0]
        if scan["status"] not in {"completed", "partial"}:
            raise AppError(409, "REPORT_SCAN_NOT_READY", "扫描尚未完成，暂时不能生成报告")

        report_id = self._next_id(tenant_id)
        report_dir = data_dir() / "reports" / project_id / report_id
        report_dir.mkdir(parents=True, exist_ok=True)
        html_path = report_dir / "report.html"
        pdf_path = report_dir / "report.pdf"
        created_at = now_iso()
        with self.db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO reports(
                    id, tenant_id, project_id, scan_id, rule_catalog_version,
                    status, html_path, pdf_path, summary_json, error,
                    generated_at, created_at
                ) VALUES (?, ?, ?, ?, ?, 'generating', '', '', '{}', '', NULL, ?)
                """,
                (
                    report_id, tenant_id, project_id, scan["id"],
                    scan["rule_catalog_version"], created_at,
                ),
            )
            self._audit(conn, report_id, "report.generating", actor, {
                "project_id": project_id, "scan_id": scan["id"],
            }, tenant_id)

        try:
            data = self._collect(project, scan, tenant_id)
            html_text = self._render_html(data)
            html_path.write_text(html_text, encoding="utf-8")
            self._render_pdf(html_path, pdf_path)
            generated_at = now_iso()
            summary = data["summary"]
            with self.db.transaction() as conn:
                conn.execute(
                    """
                    UPDATE reports
                    SET status = 'completed', html_path = ?, pdf_path = ?,
                        summary_json = ?, generated_at = ?, error = ''
                    WHERE id = ? AND tenant_id = ?
                    """,
                    (
                        str(html_path), str(pdf_path),
                        _json(summary), generated_at, report_id, tenant_id,
                    ),
                )
                self._audit(conn, report_id, "report.generated", actor, {
                    "project_id": project_id,
                    "scan_id": scan["id"],
                    "summary": summary,
                }, tenant_id)
            logger.info("report completed report=%s scan=%s", report_id, scan["id"])
        except Exception as exc:
            message = f"报告生成失败：{exc}"
            logger.exception("report failed report=%s", report_id)
            with self.db.transaction() as conn:
                conn.execute(
                    "UPDATE reports SET status = 'failed', error = ? WHERE id = ? AND tenant_id = ?",
                    (message[:1000], report_id, tenant_id),
                )
                self._audit(conn, report_id, "report.failed", actor, {
                    "project_id": project_id, "message": message[:500],
                }, tenant_id)
            raise AppError(500, "REPORT_GENERATION_FAILED", message) from exc
        return self.get(project_id, report_id, tenant_id)

    def retry(
        self, project_id: str, report_id: str, actor: str, tenant_id: str = "1"
    ) -> dict:
        report = self.get(project_id, report_id, tenant_id)
        if report["status"] != "failed":
            raise AppError(409, "REPORT_RETRY_NOT_ALLOWED", "只有失败的生成任务可以重试")
        logger.info("report retry report=%s scan=%s", report_id, report["scan_id"])
        return self.generate(project_id, report["scan_id"], actor, tenant_id)

    def list(self, project_id: str, tenant_id: str = "1", limit: int = 50) -> dict:
        conn = self.db.connect()
        try:
            rows = conn.execute(
                "SELECT * FROM reports WHERE tenant_id = ? AND project_id = ? "
                "ORDER BY created_at DESC, id DESC LIMIT ?",
                (tenant_id, project_id, max(1, min(limit, 100))),
            ).fetchall()
            total = conn.execute(
                "SELECT COUNT(*) AS n FROM reports WHERE tenant_id = ? AND project_id = ?",
                (tenant_id, project_id),
            ).fetchone()["n"]
            return {"items": [self._row(row) for row in rows], "total": total}
        finally:
            conn.close()

    def get(self, project_id: str, report_id: str, tenant_id: str = "1") -> dict:
        conn = self.db.connect()
        try:
            row = conn.execute(
                "SELECT * FROM reports WHERE id = ? AND project_id = ? AND tenant_id = ?",
                (report_id, project_id, tenant_id),
            ).fetchone()
        finally:
            conn.close()
        if row is None:
            raise AppError(404, "REPORT_NOT_FOUND", f"找不到报告 {report_id}")
        return self._row(row)

    def file_path(self, project_id: str, report_id: str, kind: str, tenant_id: str = "1") -> Path:
        report = self.get(project_id, report_id, tenant_id)
        raw = report["html_path"] if kind == "html" else report["pdf_path"]
        if not raw:
            raise AppError(404, "REPORT_FILE_NOT_FOUND", "报告文件尚未生成")
        path = Path(raw)
        if not path.is_file():
            raise AppError(404, "REPORT_FILE_NOT_FOUND", "报告文件不存在，请重新生成")
        return path

    def _row(self, row) -> dict:
        return {
            "id": row["id"],
            "tenant_id": row["tenant_id"],
            "project_id": row["project_id"],
            "scan_id": row["scan_id"],
            "rule_catalog_version": row["rule_catalog_version"],
            "status": row["status"],
            "html_path": row["html_path"],
            "pdf_path": row["pdf_path"],
            "summary": json.loads(row["summary_json"] or "{}"),
            "error": row["error"],
            "generated_at": row["generated_at"],
            "created_at": row["created_at"],
        }

    def _next_id(self, tenant_id: str) -> str:
        from datetime import date

        prefix = f"RPT-{date.today():%Y%m%d}"
        conn = self.db.connect()
        try:
            row = conn.execute(
                "SELECT id FROM reports WHERE id LIKE ? AND tenant_id = ? "
                "ORDER BY id DESC LIMIT 1",
                (f"{prefix}-%", tenant_id),
            ).fetchone()
        finally:
            conn.close()
        sequence = int(row["id"].rsplit("-", 1)[1]) + 1 if row else 1
        return f"{prefix}-{sequence:03d}"

    def _audit(self, conn, report_id: str, action: str, actor: str, detail: dict, tenant_id: str) -> None:
        conn.execute(
            "INSERT INTO audit_events("
            "entity_type, entity_id, action, actor, detail_json, tenant_id, created_at"
            ") VALUES ('report', ?, ?, ?, ?, ?, ?)",
            (report_id, action, actor, _json(detail), tenant_id, now_iso()),
        )

    def _project(self, project_id: str, tenant_id: str) -> dict:
        conn = self.db.connect()
        try:
            row = conn.execute(
                "SELECT * FROM projects WHERE id = ? AND tenant_id = ?",
                (project_id, tenant_id),
            ).fetchone()
        finally:
            conn.close()
        if row is None:
            raise AppError(404, "PROJECT_NOT_FOUND", f"找不到体检项目 {project_id}")
        project = dict(row)
        project["scope"] = json.loads(project.get("scope_json") or "{}")
        return project

    def _collect(self, project: dict, scan: dict, tenant_id: str) -> dict:
        findings = self._all_findings(project["id"], scan["id"], tenant_id)
        runs = self._rule_runs(scan["id"], tenant_id)
        assets = self._assets(project["id"], tenant_id)
        sensitive = self._sensitive_fields(project["id"], tenant_id)
        summary = self._summary(project, scan, findings, runs, assets)
        return {
            "project": project,
            "scan": scan,
            "findings": findings,
            "runs": runs,
            "assets": assets,
            "sensitive": sensitive,
            "summary": summary,
            "top": self._top_findings(findings, summary["score"]),
            "dimensions": self._dimensions(runs),
            "roadmap": self._roadmap(findings),
            "generated_at": now_iso(),
        }

    def _all_findings(self, project_id: str, scan_id: str, tenant_id: str) -> list[dict]:
        items: list[dict] = []
        offset = 0
        while True:
            page, total, _ = self.scans.list_findings(
                project_id, scan_id=scan_id, limit=500, offset=offset, tenant_id=tenant_id
            )
            items.extend(page)
            offset += len(page)
            if offset >= total or not page:
                break
        return items

    def _rule_runs(self, scan_id: str, tenant_id: str) -> list[dict]:
        conn = self.db.connect()
        try:
            rows = conn.execute(
                "SELECT * FROM rule_runs WHERE scan_id = ? AND tenant_id = ? ORDER BY rule_id",
                (scan_id, tenant_id),
            ).fetchall()
        finally:
            conn.close()
        return [dict(row) for row in rows]

    def _assets(self, project_id: str, tenant_id: str) -> list[dict]:
        conn = self.db.connect()
        try:
            rows = conn.execute(
                """
                SELECT a.*, s.system, s.name AS source_name
                FROM assets a JOIN data_sources s ON s.id = a.data_source_id
                WHERE a.project_id = ? AND a.tenant_id = ?
                ORDER BY a.row_count DESC, a.technical_name
                """,
                (project_id, tenant_id),
            ).fetchall()
        finally:
            conn.close()
        return [dict(row) for row in rows]

    def _sensitive_fields(self, project_id: str, tenant_id: str) -> list[dict]:
        conn = self.db.connect()
        try:
            rows = conn.execute(
                """
                SELECT f.name, f.business_name, f.sensitivity_level,
                       a.business_name AS asset_name
                FROM fields f JOIN assets a ON a.id = f.asset_id
                WHERE a.project_id = ? AND a.tenant_id = ?
                  AND f.sensitivity_level IN ('high', 'medium')
                ORDER BY CASE f.sensitivity_level WHEN 'high' THEN 0 ELSE 1 END, a.business_name
                LIMIT 40
                """,
                (project_id, tenant_id),
            ).fetchall()
        finally:
            conn.close()
        return [dict(row) for row in rows]

    def _summary(self, project: dict, scan: dict, findings: list[dict], runs: list[dict], assets: list[dict]) -> dict:
        by_severity = {"high": 0, "medium": 0, "low": 0}
        by_status: dict[str, int] = {}
        for item in findings:
            by_severity[item["severity"]] = by_severity.get(item["severity"], 0) + 1
            by_status[item["status"]] = by_status.get(item["status"], 0) + 1
        fail_weight = 0.0
        total_weight = 0.0
        for run in runs:
            rule = RULE_BY_ID.get(run["rule_id"])
            weight = 3.0 if rule and rule.severity == "high" else 2.0 if rule and rule.severity == "medium" else 1.0
            if run["status"] == "not_applicable":
                continue
            total_weight += weight
            if run["status"] in {"fail", "error"}:
                fail_weight += weight if run["status"] == "fail" else weight * 0.5
        score = round(100 * (1 - fail_weight / total_weight)) if total_weight else 100
        score = max(0, min(100, score))
        return {
            "score": score,
            "grade": _grade(score),
            "findings": len(findings),
            "by_severity": by_severity,
            "by_status": by_status,
            "assets": len(assets),
            "fields": sum(item.get("field_count") or 0 for item in assets),
            "rows": sum(item.get("row_count") or 0 for item in assets),
            "systems": len(project.get("scope", {}).get("systems") or []),
            "rules": scan.get("stats", {}).get("rules") or len({run["rule_id"] for run in runs}),
            "rule_results": len(runs),
            "duration_ms": scan.get("stats", {}).get("duration_ms", 0),
        }

    def _top_findings(self, findings: list[dict], score: int) -> list[dict]:
        def rank(item: dict):
            return (
                SEVERITY_ORDER.get(item["severity"], 9),
                STATUS_ORDER.get(item["status"], 9),
                -int(item.get("affected_count") or 0),
                item["rule_id"],
            )

        primary = [
            item for item in findings
            if item["status"] == "confirmed"
            or (item["status"] == "pending" and item["severity"] == "high")
        ]
        top = sorted(primary, key=rank)[:5]
        if len(top) < 5:
            chosen = {item["id"] for item in top}
            rest = [item for item in findings if item["id"] not in chosen]
            top.extend(sorted(rest, key=rank)[: 5 - len(top)])
        return top

    def _dimensions(self, runs: list[dict]) -> list[dict]:
        buckets: dict[str, dict] = {}
        for run in runs:
            rule = RULE_BY_ID.get(run["rule_id"])
            dimension = rule.dimension if rule else "其他"
            bucket = buckets.setdefault(
                dimension, {"dimension": dimension, "pass": 0, "fail": 0, "not_applicable": 0, "error": 0}
            )
            bucket[run["status"]] = bucket.get(run["status"], 0) + 1
        result = []
        for bucket in buckets.values():
            applicable = bucket["pass"] + bucket["fail"] + bucket["error"]
            bucket["rate"] = round(100 * bucket["pass"] / applicable) if applicable else 100
            result.append(bucket)
        return sorted(result, key=lambda item: (item["rate"], item["dimension"]))

    def _roadmap(self, findings: list[dict]) -> dict:
        high = sorted(
            [item for item in findings if item["severity"] == "high"],
            key=lambda item: -int(item.get("affected_count") or 0),
        )
        medium = sorted(
            [item for item in findings if item["severity"] == "medium"],
            key=lambda item: -int(item.get("affected_count") or 0),
        )

        def rule_names(items: list[dict], limit: int = 3) -> list[str]:
            seen: list[str] = []
            for item in items:
                name = f"{item['rule_id']} {item.get('rule_name', '')}".strip()
                if name not in seen:
                    seen.append(name)
                if len(seen) >= limit:
                    break
            return seen

        return {
            "d30": [
                "完成高优先级问题整改：" + "、".join(rule_names(high)) if high else "保持现有数据质量监控",
                "明确责任人、截止日期和整改证据，病案室/医保办优先",
            ],
            "d60": [
                "完成中优先级问题整改：" + "、".join(rule_names(medium)) if medium else "复核中优先级问题",
                "建立字段标准、字典映射和主数据维护流程",
            ],
            "d90": [
                "复扫验证，目标问题数量较首次下降 50%",
                "建立月度数据质量例会、指标看板和版本化规则机制",
            ],
        }

    def _render_html(self, data: dict) -> str:
        project = data["project"]
        scan = data["scan"]
        summary = data["summary"]
        findings = data["findings"]
        assets = data["assets"]
        dimensions = data["dimensions"]
        top = data["top"]
        sensitive = data["sensitive"]
        roadmap = data["roadmap"]
        score = summary["score"]
        high = summary["by_severity"]["high"]
        medium = summary["by_severity"]["medium"]
        low = summary["by_severity"]["low"]
        confirmed = summary["by_status"].get("confirmed", 0)
        pending = summary["by_status"].get("pending", 0)
        false_positive = summary["by_status"].get("false_positive", 0)
        top_rule = top[0] if top else None
        top_asset_findings = {}
        for item in findings:
            top_asset_findings[item.get("asset_name") or item.get("technical_name") or "—"] = (
                top_asset_findings.get(item.get("asset_name") or "—", 0) + 1
            )
        hot_asset = max(top_asset_findings, key=top_asset_findings.get) if top_asset_findings else "—"
        top_dimension = dimensions[0] if dimensions else {"dimension": "—", "rate": 100}

        asset_rows = "".join(
            f"<tr><td>{_e(item['business_name'])}</td><td>{_e(item['system'])}</td>"
            f"<td class='num'>{int(item.get('row_count') or 0):,}</td>"
            f"<td class='num'>{int(item.get('field_count') or 0)}</td>"
            f"<td>{_e(item.get('domain'))}</td></tr>"
            for item in assets[:14]
        )
        if len(assets) > 14:
            asset_rows += (
                f"<tr><td colspan='5' class='muted'>其余 {len(assets) - 14} 张资产见系统资产地图</td></tr>"
            )

        dimension_rows = "".join(
            f"<tr><td>{_e(item['dimension'])}</td>"
            f"<td class='num'>{item['rate']}%</td>"
            f"<td class='num'>{item['fail']}</td>"
            f"<td class='num'>{item['not_applicable']}</td></tr>"
            for item in dimensions
        )

        top_rows = "".join(
            f"<tr><td><span class='sev {item['severity']}'>{SEVERITY_LABELS.get(item['severity'], item['severity'])}</span></td>"
            f"<td><b>{_e(item['rule_id'])}</b><br/><span class='muted'>{_e(item.get('rule_name'))}</span></td>"
            f"<td>{_e(item.get('asset_name') or item.get('technical_name'))}<br/>"
            f"<span class='muted'>{_e('、'.join(item.get('field_names') or []) or '—')}</span></td>"
            f"<td class='num'>{int(item.get('affected_count') or 0)}</td>"
            f"<td>{_e(item.get('owner'))}<br/><span class='muted'>{_e(item.get('due_date') or '未设置')}</span></td>"
            f"<td>{_e(item.get('recommendation'))}</td></tr>"
            for item in top
        )

        sensitive_chips = "".join(
            f"<span class='chip {item['sensitivity_level']}'>{_e(item['asset_name'])} · {_e(item['name'])}</span>"
            for item in sensitive[:18]
        ) or "<span class='muted'>未识别到敏感字段</span>"

        compliance = [item for item in findings if item["rule_id"] in {"GEN-018", "GEN-019"}]
        compliance_text = (
            "发现合规类问题：" + "、".join(sorted({f"{item['rule_id']} {item.get('rule_name', '')}" for item in compliance}))
            if compliance else "本期未发现合规类规则问题；仍需结合人工复核确认授权与脱敏流程。"
        )

        def roadmap_card(title: str, items: list[str]) -> str:
            lis = "".join(f"<li>{_e(item)}</li>" for item in items)
            return f"<div class='road'><div class='road-title'>{_e(title)}</div><ul>{lis}</ul></div>"

        appendix_rows = "".join(
            f"<tr><td class='num'>{index}</td>"
            f"<td><span class='sev {item['severity']}'>{SEVERITY_LABELS.get(item['severity'], item['severity'])}</span></td>"
            f"<td>{_e(FINDING_STATUS_LABELS.get(item['status'], item['status']))}</td>"
            f"<td>{_e(item['rule_id'])}<br/><span class='muted'>{_e(item.get('rule_name'))}</span></td>"
            f"<td>{_e(item.get('asset_name') or item.get('technical_name'))}<br/>"
            f"<span class='muted'>{_e('、'.join(item.get('field_names') or []) or '—')}</span></td>"
            f"<td class='num'>{int(item.get('affected_count') or 0)}</td>"
            f"<td>{_e(item.get('owner'))}<br/><span class='muted'>{_e(item.get('due_date') or '未设置')}</span></td>"
            f"<td class='ev'>{_e(_evidence_snippet(item.get('evidence')))}</td>"
            f"<td>{_e(item.get('recommendation'))}</td></tr>"
            for index, item in enumerate(findings, start=1)
        )

        score_note = (
            "得分按规则严重级别加权计算：初始 100 分，高/中/低问题分别按 3/2/1 权重扣分，"
            "不适用规则不计入分母。"
        )
        logo = "澄源"
        return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<title>数据治理体检执行报告 · {_e(project['hospital_name'])}</title>
<style>
@page {{ size: A4; margin: 0; }}
* {{ box-sizing: border-box; }}
body {{ margin: 0; background: #fff; color: #1f2937; font-family: "Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", sans-serif; }}
.page {{ width: 210mm; min-height: 297mm; padding: 13mm 15mm 16mm; page-break-after: always; position: relative; }}
.page:last-child {{ page-break-after: auto; }}
.brand {{ display: flex; justify-content: space-between; align-items: center; color: #0f766e; font-size: 11px; letter-spacing: 1px; }}
.brand .mark {{ font-weight: 700; font-size: 14px; }}
h1 {{ margin: 8mm 0 2mm; font-size: 24px; line-height: 1.2; color: #0f172a; }}
.subtitle {{ color: #64748b; font-size: 11px; margin-bottom: 5mm; }}
h2 {{ margin: 6mm 0 2.5mm; font-size: 13px; color: #0f172a; border-left: 3px solid #0f766e; padding-left: 7px; }}
.meta {{ width: 100%; border-collapse: collapse; font-size: 9.5px; }}
.meta td {{ border-bottom: 1px solid #e2e8f0; padding: 4px 6px; }}
.meta td:nth-child(odd) {{ color: #64748b; width: 17%; }}
.score-band {{ display: flex; align-items: center; gap: 8mm; margin: 7mm 0 5mm; padding: 5mm; background: #f0fdfa; border: 1px solid #99f6e4; border-radius: 8px; }}
.score-ring {{ width: 32mm; height: 32mm; border-radius: 50%; border: 6px solid #0f766e; display: flex; flex-direction: column; align-items: center; justify-content: center; background: #fff; flex: none; }}
.score-ring span {{ font-size: 26px; font-weight: 700; color: #0f766e; line-height: 1; }}
.score-ring small {{ font-size: 8px; color: #64748b; margin-top: 2px; }}
.score-copy {{ flex: 1; }}
.score-copy .grade {{ font-size: 15px; font-weight: 700; margin-bottom: 2mm; }}
.score-copy p {{ margin: 0; font-size: 9.5px; line-height: 1.65; color: #475569; }}
.score-stats {{ display: flex; gap: 4mm; }}
.stat {{ text-align: center; min-width: 19mm; }}
.stat b {{ display: block; font-size: 18px; color: #0f172a; }}
.stat span {{ font-size: 8px; color: #64748b; }}
.summary {{ margin: 0; padding-left: 5mm; font-size: 9.5px; line-height: 1.8; }}
.conclusions {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 3mm; }}
.conclusion {{ border: 1px solid #e2e8f0; border-radius: 6px; padding: 3mm; font-size: 9px; line-height: 1.6; }}
.conclusion b {{ display: block; color: #0f766e; margin-bottom: 1mm; }}
.structure {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 3mm; }}
.structure div {{ background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 5px; padding: 2.5mm; font-size: 8.5px; color: #475569; }}
.structure b {{ display: block; color: #0f766e; font-size: 13px; margin-bottom: 1mm; }}
.footnote {{ position: absolute; left: 15mm; right: 15mm; bottom: 8mm; color: #94a3b8; font-size: 7.5px; line-height: 1.5; }}
.page-no {{ position: absolute; right: 15mm; bottom: 5mm; color: #94a3b8; font-size: 7.5px; }}
.page-head {{ display: flex; justify-content: space-between; align-items: baseline; border-bottom: 1px solid #e2e8f0; padding-bottom: 2mm; }}
.page-head h1 {{ margin: 0; font-size: 17px; }}
.page-head span {{ color: #64748b; font-size: 8.5px; }}
.cols {{ display: grid; grid-template-columns: 1fr 1fr; gap: 5mm; }}
table.grid {{ width: 100%; border-collapse: collapse; font-size: 8.5px; }}
table.grid th {{ background: #f1f5f9; color: #475569; text-align: left; padding: 4px 5px; font-weight: 600; }}
table.grid td {{ border-bottom: 1px solid #eef2f7; padding: 4px 5px; vertical-align: top; }}
.num {{ text-align: right; }}
.muted {{ color: #94a3b8; font-size: 8px; }}
.sev {{ display: inline-block; padding: 1px 5px; border-radius: 3px; font-size: 8px; color: #fff; white-space: nowrap; }}
.sev.high {{ background: #dc2626; }} .sev.medium {{ background: #d97706; }} .sev.low {{ background: #2563eb; }}
.chip {{ display: inline-block; margin: 0 3px 3px 0; padding: 2px 6px; border-radius: 10px; font-size: 7.5px; background: #f1f5f9; color: #475569; }}
.chip.high {{ background: #fee2e2; color: #991b1b; }} .chip.medium {{ background: #fef3c7; color: #92400e; }}
.compliance {{ border: 1px solid #e2e8f0; border-radius: 6px; padding: 3mm; font-size: 9px; line-height: 1.6; }}
.roadmap {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 3mm; }}
.road {{ border: 1px solid #e2e8f0; border-radius: 6px; padding: 3mm; }}
.road-title {{ font-weight: 700; color: #0f766e; font-size: 10px; margin-bottom: 2mm; }}
.road ul {{ margin: 0; padding-left: 4mm; font-size: 8.5px; line-height: 1.65; color: #475569; }}
.sign {{ width: 100%; border-collapse: collapse; font-size: 9px; }}
.sign th, .sign td {{ border: 1px solid #e2e8f0; padding: 5mm 3mm; text-align: left; }}
.sign th {{ background: #f8fafc; color: #64748b; font-weight: 500; width: 18%; }}
.appendix-title {{ margin: 0 0 1mm; font-size: 18px; }}
.appendix-meta {{ color: #64748b; font-size: 8.5px; margin-bottom: 3mm; }}
table.appendix {{ width: 100%; border-collapse: collapse; font-size: 7.3px; table-layout: fixed; }}
table.appendix th {{ background: #f1f5f9; color: #475569; padding: 3px; text-align: left; }}
table.appendix td {{ border-bottom: 1px solid #eef2f7; padding: 3px; vertical-align: top; word-break: break-all; }}
table.appendix .ev {{ font-family: Consolas, monospace; font-size: 6.6px; color: #64748b; }}
</style>
</head>
<body>
<section class="page">
  <div class="brand"><span class="mark">{logo} · 医院数据治理体检</span><span>先治理，再智能</span></div>
  <h1>数据治理体检执行报告</h1>
  <div class="subtitle">脱敏数据 · 仅限内部使用 · 本报告仅用于数据治理评估，不构成临床或医保结算建议</div>
  <table class="meta">
    <tr><td>医院</td><td>{_e(project['hospital_name'])}</td><td>级别</td><td>{_e(project['hospital_level'])}</td></tr>
    <tr><td>体检周期</td><td>{_e(project['start_date'])} 至 {_e(project['end_date'])}</td><td>项目编号</td><td>{_e(project['id'])}</td></tr>
    <tr><td>扫描编号</td><td>{_e(scan['id'])}</td><td>规则版本</td><td>{_e(scan['rule_catalog_version'])}</td></tr>
    <tr><td>覆盖系统</td><td>{summary['systems']} 个</td><td>生成时间</td><td>{_e(data['generated_at'].replace('T', ' ')[:16])}</td></tr>
  </table>
  <div class="score-band">
    <div class="score-ring"><span>{score}</span><small>质量得分</small></div>
    <div class="score-copy">
      <div class="grade">综合评级：{summary['grade']}</div>
      <p>{_e(score_note)}<br/>本期共执行 {summary['rules']} 条规则、{summary['rule_results']} 次规则检查，耗时 {summary['duration_ms']} ms。</p>
    </div>
    <div class="score-stats">
      <div class="stat"><b>{high}</b><span>高优先级</span></div>
      <div class="stat"><b>{medium}</b><span>中优先级</span></div>
      <div class="stat"><b>{low}</b><span>低优先级</span></div>
    </div>
  </div>
  <h2>执行摘要</h2>
  <ul class="summary">
    <li>本次体检覆盖 <b>{summary['systems']}</b> 个系统、<b>{summary['assets']}</b> 张资产、<b>{summary['fields']}</b> 个字段、约 <b>{summary['rows']:,}</b> 行数据。</li>
    <li>共发现 <b>{summary['findings']}</b> 条问题：高 {high} / 中 {medium} / 低 {low}；已确认 {confirmed} 条，待确认 {pending} 条，误报 {false_positive} 条。</li>
    <li>问题最集中的资产是 <b>{_e(hot_asset)}</b>；质量通过率最低的维度是 <b>{_e(top_dimension['dimension'])}</b>（{top_dimension['rate']}%）。</li>
    <li>建议先处理高优先级问题，再建立字段标准与月度复扫机制；本期报告正文仅列 5 条重点问题，完整清单见附录。</li>
  </ul>
  <h2>关键结论</h2>
  <div class="conclusions">
    <div class="conclusion"><b>最紧迫</b>{_e(top_rule['rule_id'] + ' ' + top_rule.get('rule_name', '')) if top_rule else '暂无高优先级问题'}<br/>影响 {int(top_rule.get('affected_count') or 0) if top_rule else 0} 条记录，建议 7 天内确认责任人。</div>
    <div class="conclusion"><b>系统性</b>问题集中在{_e(top_dimension['dimension'])}维度，单点修补不足以解决，需要源头字段标准和接口校验。</div>
    <div class="conclusion"><b>下一步</b>先完成高优先级整改并复扫；复扫后问题数量应明显下降，再进入高质量数据集和智能应用阶段。</div>
  </div>
  <h2>报告结构</h2>
  <div class="structure">
    <div><b>01</b>执行摘要与关键结论</div>
    <div><b>02</b>资产概览与 Top 5 问题</div>
    <div><b>03</b>合规风险与 90 天路线</div>
    <div><b>附</b>全部问题清单与脱敏证据</div>
  </div>
  <div class="footnote">说明：报告中的患者标识、证件号、电话等均已脱敏；样例证据仅保留规则判断所需的最小信息。</div>
</section>

<section class="page">
  <div class="page-head"><h1>资产与质量问题</h1><span>扫描 {_e(scan['id'])} · 规则版本 {_e(scan['rule_catalog_version'])}</span></div>
  <div class="cols">
    <div>
      <h2>资产概览</h2>
      <table class="grid">
        <tr><th>资产</th><th>系统</th><th class="num">行数</th><th class="num">字段</th><th>域</th></tr>
        {asset_rows}
      </table>
    </div>
    <div>
      <h2>质量维度通过率</h2>
      <table class="grid">
        <tr><th>维度</th><th class="num">通过率</th><th class="num">失败</th><th class="num">不适用</th></tr>
        {dimension_rows}
      </table>
      <div class="footnote" style="position:static;margin-top:3mm;">通过率按规则执行次数统计；不适用表示缺少依赖资产或字段。</div>
    </div>
  </div>
  <h2>Top 5 重点问题</h2>
  <table class="grid">
    <tr><th style="width:8%">级别</th><th style="width:19%">规则</th><th style="width:20%">资产 / 字段</th><th class="num" style="width:7%">影响</th><th style="width:14%">责任人 / 截止</th><th>整改建议</th></tr>
    {top_rows}
  </table>
  <div class="footnote">正文只列 5 条重点问题；全部 {summary['findings']} 条问题、证据摘要和整改建议见附录。</div>
</section>

<section class="page">
  <div class="page-head"><h1>合规风险与治理路线</h1><span>脱敏数据 · 本地交付</span></div>
  <h2>合规与敏感数据</h2>
  <div class="compliance">
    <div>{_e(compliance_text)}</div>
    <div style="margin-top:2mm;">共识别 {len(sensitive)} 个中/高敏感字段（展示前 18 个）：</div>
    <div style="margin-top:1.5mm;">{sensitive_chips}</div>
  </div>
  <h2>30 / 60 / 90 天治理路线</h2>
  <div class="roadmap">
    {roadmap_card('0–30 天：止血', roadmap['d30'])}
    {roadmap_card('31–60 天：固本', roadmap['d60'])}
    {roadmap_card('61–90 天：长效', roadmap['d90'])}
  </div>
  <h2>签字确认</h2>
  <table class="sign">
    <tr><th>编制</th><td>{_e(project['owner'])}</td><th>审核</th><td>信息中心：____________</td></tr>
    <tr><th>院方确认</th><td>分管院长：____________</td><th>日期</th><td>____ 年 __ 月 __ 日</td></tr>
  </table>
  <div class="footnote">本报告由确定性规则引擎生成，规则目录版本 {_e(scan['rule_catalog_version'])}；同扫描与同规则版本的结果可复现。报告不包含原始 PHI。</div>
</section>

<section class="page">
  <h1 class="appendix-title">附录：全部问题清单</h1>
  <div class="appendix-meta">项目 {_e(project['id'])} · 扫描 {_e(scan['id'])} · 规则版本 {_e(scan['rule_catalog_version'])} · 共 {summary['findings']} 条</div>
  <table class="appendix">
    <colgroup>
      <col style="width:3%" /><col style="width:5%" /><col style="width:6%" /><col style="width:12%" />
      <col style="width:15%" /><col style="width:5%" /><col style="width:10%" /><col style="width:22%" /><col style="width:22%" />
    </colgroup>
    <tr><th>#</th><th>级别</th><th>状态</th><th>规则</th><th>资产 / 字段</th><th class="num">影响</th><th>责任人 / 截止</th><th>证据摘要（脱敏）</th><th>整改建议</th></tr>
    {appendix_rows}
  </table>
  <div class="footnote">证据摘要仅用于定位问题，不包含原始 PHI；如对规则结果有异议，请标记误报并填写原因。</div>
</section>
</body>
</html>"""

    def _render_pdf(self, html_path: Path, pdf_path: Path) -> None:
        try:
            from playwright.sync_api import sync_playwright
        except Exception as exc:
            raise AppError(
                500, "REPORT_PDF_UNAVAILABLE", "PDF 渲染组件不可用，请检查 Playwright 安装"
            ) from exc
        chrome = Path(os.environ.get("CHECKUP_CHROME_PATH", ""))
        if not chrome.is_file():
            chrome = next((item for item in CHROME_CANDIDATES if item.is_file()), None)
        kwargs = {"headless": True, "args": ["--no-sandbox"]}
        if chrome:
            kwargs["executable_path"] = str(chrome)
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(**kwargs)
                page = browser.new_page()
                page.goto(html_path.as_uri(), wait_until="load")
                page.pdf(
                    path=str(pdf_path),
                    format="A4",
                    print_background=True,
                    prefer_css_page_size=True,
                    display_header_footer=True,
                    header_template="<div></div>",
                    footer_template=(
                        "<div style=\"width:100%;text-align:center;font-size:7px;"
                        "color:#94a3b8;font-family:Microsoft YaHei,sans-serif;\">"
                        "第 <span class='pageNumber'></span> 页 / 共 "
                        "<span class='totalPages'></span> 页 · 脱敏数据"
                        "</div>"
                    ),
                    margin={"top": "0", "bottom": "7mm", "left": "0", "right": "0"},
                )
                browser.close()
        except Exception as exc:
            raise AppError(500, "REPORT_PDF_FAILED", f"PDF 生成失败：{exc}") from exc
