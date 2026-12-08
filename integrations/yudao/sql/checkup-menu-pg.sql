-- 数据治理体检菜单与权限（PostgreSQL）
-- 适用：芋道 ruoyi-vue-pro 2026.10-SNAPSHOT / PostgreSQL
-- 菜单 ID 使用 910000–910033，避免与现有自增区间冲突。

INSERT INTO system_menu
(id, name, permission, type, sort, parent_id, path, icon, component,
 component_name, status, visible, keep_alive, always_show,
 creator, create_time, updater, update_time, deleted)
VALUES
(910000, '数据治理体检', '', 1, 35, 0, '/checkup', 'ep:data-analysis', NULL,
 NULL, 0, true, true, true, 'admin', CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, 0),
(910042, '体检工作台', 'checkup:project:query', 2, 0, 910000, 'workbench', 'ep:monitor',
 'checkup/workbench/index', 'CheckupWorkbench', 0, true, true, true, 'admin', CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, 0),
(910001, '体检项目', 'checkup:project:query', 2, 1, 910000, 'project', 'ep:document-checked',
 'checkup/project/index', 'CheckupProject', 0, true, true, true, 'admin', CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, 0),
(910002, '项目创建', 'checkup:project:create', 3, 1, 910001, '', '#', NULL,
 NULL, 0, true, true, true, 'admin', CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, 0),
(910003, '项目修改', 'checkup:project:update', 3, 2, 910001, '', '#', NULL,
 NULL, 0, true, true, true, 'admin', CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, 0),
(910004, '项目启动归档', 'checkup:project:manage', 3, 3, 910001, '', '#', NULL,
 NULL, 0, true, true, true, 'admin', CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, 0),
(910010, '数据接入', 'checkup:source:query', 2, 2, 910000, 'source', 'ep:upload-filled',
 'checkup/source/index', 'CheckupSource', 0, true, true, true, 'admin', CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, 0),
(910011, '登记数据源', 'checkup:source:create', 3, 1, 910010, '', '#', NULL,
 NULL, 0, true, true, true, 'admin', CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, 0),
(910012, '确认资产', 'checkup:source:manage', 3, 2, 910010, '', '#', NULL,
 NULL, 0, true, true, true, 'admin', CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, 0),
(910013, '查看资产', 'checkup:asset:query', 3, 3, 910010, '', '#', NULL,
 NULL, 0, true, true, true, 'admin', CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, 0),
(910020, '扫描与问题', 'checkup:scan:query', 2, 3, 910000, 'scan', 'ep:data-line',
 'checkup/scan/index', 'CheckupScan', 0, true, true, true, 'admin', CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, 0),
(910021, '执行扫描', 'checkup:scan:run', 3, 1, 910020, '', '#', NULL,
 NULL, 0, true, true, true, 'admin', CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, 0),
(910022, '查看问题', 'checkup:finding:query', 3, 2, 910020, '', '#', NULL,
 NULL, 0, true, true, true, 'admin', CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, 0),
(910023, '处理问题', 'checkup:finding:manage', 3, 3, 910020, '', '#', NULL,
 NULL, 0, true, true, true, 'admin', CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, 0),
(910030, '执行报告', 'checkup:report:query', 2, 4, 910000, 'report', 'ep:document',
 'checkup/report/index', 'CheckupReport', 0, true, true, true, 'admin', CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, 0),
(910031, '生成报告', 'checkup:report:generate', 3, 1, 910030, '', '#', NULL,
 NULL, 0, true, true, true, 'admin', CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, 0),
(910032, '下载报告', 'checkup:report:download', 3, 2, 910030, '', '#', NULL,
 NULL, 0, true, true, true, 'admin', CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, 0),
(910033, '客户交付', 'checkup:report:delivery', 3, 3, 910030, '', '#', NULL,
 NULL, 0, true, true, true, 'admin', CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, 0)
ON CONFLICT (id) DO NOTHING;

-- PostgreSQL 的 system_role_menu.id 由应用雪花算法生成，SQL 初始化时手动补齐。
WITH grants AS (
    SELECT r.role_id,
           m.id AS menu_id,
           (SELECT COALESCE(MAX(id), 0) FROM system_role_menu)
               + ROW_NUMBER() OVER (ORDER BY r.role_id, m.id) AS new_id
    FROM (SELECT 1 AS role_id UNION ALL SELECT 2) r
    JOIN system_menu m ON m.id BETWEEN 910000 AND 910042
    WHERE NOT EXISTS (
        SELECT 1 FROM system_role_menu rm
        WHERE rm.role_id = r.role_id AND rm.menu_id = m.id AND rm.tenant_id = 1
    )
)
INSERT INTO system_role_menu
(id, role_id, menu_id, creator, create_time, updater, update_time, deleted, tenant_id)
SELECT new_id, role_id, menu_id, 'admin', CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, 0, 1
FROM grants;
