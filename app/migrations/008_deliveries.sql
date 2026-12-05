CREATE TABLE report_deliveries (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL DEFAULT '1',
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    report_id TEXT NOT NULL REFERENCES reports(id) ON DELETE CASCADE,
    token TEXT NOT NULL UNIQUE,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'confirmed')),
    customer_name TEXT NOT NULL DEFAULT '',
    customer_title TEXT NOT NULL DEFAULT '',
    note TEXT NOT NULL DEFAULT '',
    confirmed_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(tenant_id, report_id)
);

CREATE INDEX idx_deliveries_project ON report_deliveries(tenant_id, project_id, created_at DESC);
CREATE INDEX idx_deliveries_token ON report_deliveries(token);
