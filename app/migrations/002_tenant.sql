ALTER TABLE projects ADD COLUMN tenant_id TEXT NOT NULL DEFAULT '1';
CREATE INDEX idx_projects_tenant ON projects(tenant_id, updated_at DESC);

ALTER TABLE audit_events ADD COLUMN tenant_id TEXT NOT NULL DEFAULT '1';
CREATE INDEX idx_audit_tenant ON audit_events(tenant_id, entity_id, id);
