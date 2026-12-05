PRAGMA foreign_keys = OFF;
BEGIN;

CREATE TABLE data_sources_new (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL DEFAULT '1',
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    system TEXT NOT NULL DEFAULT '',
    source_type TEXT NOT NULL
        CHECK (source_type IN ('file', 'directory', 'sftp', 'database')),
    access_mode TEXT NOT NULL DEFAULT 'local'
        CHECK (access_mode IN ('local', 'sftp', 'database')),
    path TEXT NOT NULL,
    owner TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'connected', 'failed')),
    config_json TEXT NOT NULL DEFAULT '{}',
    asset_count INTEGER NOT NULL DEFAULT 0,
    last_error TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

INSERT INTO data_sources_new (
    id, tenant_id, project_id, name, system, source_type, access_mode,
    path, owner, status, config_json, asset_count, last_error, created_at, updated_at
)
SELECT
    id, tenant_id, project_id, name, system, source_type, access_mode,
    path, owner, status, config_json, asset_count, last_error, created_at, updated_at
FROM data_sources;

DROP TABLE data_sources;
ALTER TABLE data_sources_new RENAME TO data_sources;

CREATE INDEX idx_sources_project ON data_sources(tenant_id, project_id, updated_at DESC);
CREATE INDEX idx_sources_status ON data_sources(tenant_id, status);

COMMIT;
PRAGMA foreign_keys = ON;
