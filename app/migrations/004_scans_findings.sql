CREATE TABLE scans (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL DEFAULT '1',
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    status TEXT NOT NULL DEFAULT 'queued'
        CHECK (status IN ('queued', 'running', 'completed', 'failed', 'partial')),
    rule_catalog_version TEXT NOT NULL,
    started_at TEXT,
    finished_at TEXT,
    stats_json TEXT NOT NULL DEFAULT '{}',
    error_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL
);

CREATE INDEX idx_scans_project ON scans(tenant_id, project_id, created_at DESC);

CREATE TABLE rule_runs (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL DEFAULT '1',
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    scan_id TEXT NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
    rule_id TEXT NOT NULL,
    asset_id TEXT REFERENCES assets(id) ON DELETE CASCADE,
    status TEXT NOT NULL
        CHECK (status IN ('pass', 'fail', 'not_applicable', 'error')),
    affected_count INTEGER NOT NULL DEFAULT 0,
    evidence_json TEXT NOT NULL DEFAULT '{}',
    error TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE INDEX idx_rule_runs_scan ON rule_runs(tenant_id, scan_id, rule_id);

CREATE TABLE findings (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL DEFAULT '1',
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    scan_id TEXT NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
    rule_id TEXT NOT NULL,
    asset_id TEXT REFERENCES assets(id) ON DELETE SET NULL,
    field_ids_json TEXT NOT NULL DEFAULT '[]',
    severity TEXT NOT NULL
        CHECK (severity IN ('high', 'medium', 'low')),
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'confirmed', 'false_positive', 'remediated', 'verified', 'closed')),
    affected_count INTEGER NOT NULL DEFAULT 0,
    evidence_json TEXT NOT NULL DEFAULT '{}',
    impact TEXT NOT NULL DEFAULT '',
    recommendation TEXT NOT NULL DEFAULT '',
    owner TEXT NOT NULL DEFAULT '',
    first_seen TEXT NOT NULL,
    last_seen TEXT NOT NULL,
    dismissed_reason TEXT NOT NULL DEFAULT '',
    dedupe_key TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(tenant_id, project_id, dedupe_key)
);

CREATE INDEX idx_findings_scan ON findings(tenant_id, scan_id, severity, status);
CREATE INDEX idx_findings_project ON findings(tenant_id, project_id, updated_at DESC);

CREATE TABLE rule_baselines (
    tenant_id TEXT NOT NULL DEFAULT '1',
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    rule_id TEXT NOT NULL,
    asset_id TEXT NOT NULL DEFAULT '',
    baseline_key TEXT NOT NULL,
    value_json TEXT NOT NULL DEFAULT '{}',
    captured_at TEXT NOT NULL,
    PRIMARY KEY(tenant_id, project_id, rule_id, asset_id, baseline_key)
);
