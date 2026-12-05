from __future__ import annotations

from typing import Iterable

from app.rules import (
    RULES,
    RULE_BY_ID,
    AssetContext,
    RuleDefinition,
    RuleResult,
    ScanContext,
)
from app.source_reader import read_source_table
from app.source_repository import SourceRepository


MAX_SCAN_ROWS = 50_000


def load_context(
    project_id: str,
    source_repo: SourceRepository,
    tenant_id: str = "1",
) -> ScanContext:
    items: list[dict] = []
    offset = 0
    while True:
        page, total, _ = source_repo.list_assets(
            project_id, limit=200, offset=offset, tenant_id=tenant_id
        )
        items.extend(page)
        offset += len(page)
        if offset >= total or not page:
            break

    assets: list[AssetContext] = []
    errors: list[dict] = []
    for item in items:
        detail = source_repo.get_asset(project_id, item["id"], tenant_id)
        source = source_repo.get_source(project_id, detail["data_source_id"], tenant_id)
        reader_source = source_repo.get_source_with_config(
            source, project_id, source["id"], tenant_id
        )
        if source["access_mode"] == "database":
            from app.database_reader import read_database_table

            try:
                table = read_database_table(
                    reader_source,
                    detail["relative_path"] or detail["technical_name"],
                )
                rows = table["rows"][:MAX_SCAN_ROWS]
            except Exception as exc:
                rows = []
                errors.append({"asset_id": item["id"], "message": str(exc)})
        else:
            try:
                table = read_source_table(
                    reader_source, detail["relative_path"], detail["sheet_name"]
                )
                rows = table["rows"][:MAX_SCAN_ROWS]
            except Exception as exc:
                rows = []
                errors.append({"asset_id": item["id"], "message": str(exc)})
        assets.append(
            AssetContext(
                asset=detail,
                source=source,
                fields=detail["fields"],
                rows=rows,
                error=next((e["message"] for e in errors if e["asset_id"] == item["id"]), ""),
            )
        )
    return ScanContext(project_id=project_id, assets=assets, load_errors=errors)


def evaluate(
    ctx: ScanContext,
    rule_ids: Iterable[str] | None = None,
    baselines: dict | None = None,
) -> list[tuple[RuleDefinition, RuleResult]]:
    if baselines:
        ctx.baselines = baselines
    selected = set(rule_ids) if rule_ids else None
    output: list[tuple[RuleDefinition, RuleResult]] = []
    for rule in RULES:
        if selected is not None and rule.id not in selected:
            continue
        try:
            results = rule.evaluator(ctx)
            if not results:
                results = [
                    RuleResult(
                        status="pass",
                        evidence={"assets": len(ctx.assets)},
                    )
                ]
        except Exception as exc:
            results = [
                RuleResult(
                    status="error",
                    error=f"{type(exc).__name__}: {exc}",
                    evidence={"rule_id": rule.id},
                )
            ]
        for result in results:
            if result.status == "fail" and result.asset_id is None and ctx.assets:
                result.asset_id = ctx.assets[0].asset["id"]
            output.append((rule, result))
    return output


def rule_catalog() -> list[dict]:
    return [
        {
            "id": rule.id,
            "name": rule.name,
            "dimension": rule.dimension,
            "severity": rule.severity,
            "recommendation": rule.recommendation,
            "owner": rule.owner,
            "impact": rule.impact,
        }
        for rule in RULES
    ]


def rule_by_id(rule_id: str) -> RuleDefinition | None:
    return RULE_BY_ID.get(rule_id)
