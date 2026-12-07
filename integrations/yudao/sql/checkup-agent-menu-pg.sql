-- AI 接入菜单与权限（PostgreSQL）
-- 挂在「数据治理体检」下，复用 agent_workflow 的两阶段确认。

INSERT INTO system_menu
(id, name, permission, type, sort, parent_id, path, icon, component,
 component_name, status, visible, keep_alive, always_show,
 creator, create_time, updater, update_time, deleted)
VALUES
(910040, 'AI 接入', 'checkup:agent:query', 2, 5, 910000, 'agent', 'ep:magic-stick',
 'checkup/agent/index', 'CheckupAgent', 0, true, true, true,
 'admin', CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, 0),
(910041, '确认 AI 建议', 'checkup:agent:confirm', 3, 1, 910040, '', '#', NULL,
 NULL, 0, true, true, true, 'admin', CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, 0)
ON CONFLICT (id) DO UPDATE SET
    name = EXCLUDED.name,
    permission = EXCLUDED.permission,
    type = EXCLUDED.type,
    sort = EXCLUDED.sort,
    parent_id = EXCLUDED.parent_id,
    path = EXCLUDED.path,
    icon = EXCLUDED.icon,
    component = EXCLUDED.component,
    component_name = EXCLUDED.component_name,
    status = EXCLUDED.status,
    visible = EXCLUDED.visible,
    keep_alive = EXCLUDED.keep_alive,
    always_show = EXCLUDED.always_show,
    updater = '1',
    update_time = CURRENT_TIMESTAMP,
    deleted = 0;

WITH grants AS (
    SELECT role_id,
           menu_id,
           (SELECT COALESCE(MAX(id), 0) FROM system_role_menu)
               + ROW_NUMBER() OVER (ORDER BY role_id, menu_id) AS new_id
    FROM (
        SELECT 1 AS role_id UNION ALL SELECT 2
    ) roles
    CROSS JOIN (
        SELECT 910040 AS menu_id UNION ALL SELECT 910041
    ) menus
    WHERE NOT EXISTS (
        SELECT 1 FROM system_role_menu rm
        WHERE rm.role_id = roles.role_id
          AND rm.menu_id = menus.menu_id
          AND rm.tenant_id = 1
    )
)
INSERT INTO system_role_menu
(id, role_id, menu_id, creator, create_time, updater, update_time, deleted, tenant_id)
SELECT new_id, role_id, menu_id, 'admin', CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, 0, 1
FROM grants;
