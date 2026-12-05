CREATE TABLE data_sources (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL DEFAULT '1',
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    system TEXT NOT NULL DEFAULT '',
    source_type TEXT NOT NULL
        CHECK (source_type IN ('file', 'directory', 'sftp')),
    access_mode TEXT NOT NULL DEFAULT 'local'
        CHECK (access_mode IN ('local', 'sftp')),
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

CREATE INDEX idx_sources_project ON data_sources(tenant_id, project_id, updated_at DESC);
CREATE INDEX idx_sources_status ON data_sources(tenant_id, status);

CREATE TABLE assets (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL DEFAULT '1',
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    data_source_id TEXT NOT NULL REFERENCES data_sources(id) ON DELETE CASCADE,
    business_name TEXT NOT NULL,
    technical_name TEXT NOT NULL,
    domain TEXT NOT NULL DEFAULT '',
    relative_path TEXT NOT NULL DEFAULT '',
    sheet_name TEXT NOT NULL DEFAULT '',
    row_count INTEGER NOT NULL DEFAULT 0,
    field_count INTEGER NOT NULL DEFAULT 0,
    sensitivity_level TEXT NOT NULL DEFAULT 'low'
        CHECK (sensitivity_level IN ('low', 'medium', 'high')),
    quality_score REAL,
    owner_id TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(project_id, data_source_id, technical_name)
);

CREATE INDEX idx_assets_project ON assets(tenant_id, project_id, updated_at DESC);
CREATE INDEX idx_assets_source ON assets(tenant_id, data_source_id);
CREATE INDEX idx_assets_domain ON assets(tenant_id, project_id, domain);

CREATE TABLE fields (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL DEFAULT '1',
    asset_id TEXT NOT NULL REFERENCES assets(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    business_name TEXT NOT NULL DEFAULT '',
    data_type TEXT NOT NULL DEFAULT 'text',
    nullable INTEGER NOT NULL DEFAULT 1,
    position INTEGER NOT NULL DEFAULT 0,
    sensitivity_level TEXT NOT NULL DEFAULT 'low'
        CHECK (sensitivity_level IN ('low', 'medium', 'high')),
    null_rate REAL NOT NULL DEFAULT 0,
    distinct_count INTEGER,
    sample_masked TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    UNIQUE(asset_id, name)
);

CREATE INDEX idx_fields_asset ON fields(tenant_id, asset_id, position);

CREATE TABLE preview_tokens (
    token TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL DEFAULT '1',
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    data_source_id TEXT NOT NULL REFERENCES data_sources(id) ON DELETE CASCADE,
    actor TEXT NOT NULL,
    relative_path TEXT NOT NULL DEFAULT '',
    sheet_name TEXT NOT NULL DEFAULT '',
    expires_at TEXT NOT NULL,
    used_at TEXT,
    created_at TEXT NOT NULL
);

CREATE INDEX idx_preview_tokens_source
    ON preview_tokens(tenant_id, data_source_id, created_at DESC);
