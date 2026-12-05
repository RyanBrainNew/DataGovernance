CREATE TABLE reports (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL DEFAULT '1',
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    scan_id TEXT NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
    rule_catalog_version TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'generating'
        CHECK (status IN ('generating', 'completed', 'failed')),
    html_path TEXT NOT NULL DEFAULT '',
    pdf_path TEXT NOT NULL DEFAULT '',
    summary_json TEXT NOT NULL DEFAULT '{}',
    error TEXT NOT NULL DEFAULT '',
    generated_at TEXT,
    created_at TEXT NOT NULL
);

CREATE INDEX idx_reports_project ON reports(tenant_id, project_id, created_at DESC);
CREATE INDEX idx_reports_scan ON reports(tenant_id, scan_id, created_at DESC);
