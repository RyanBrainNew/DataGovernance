-- 清理芋道演示菜单（PostgreSQL）
--
-- 匹配规则（不依赖自增 ID）：
-- 1. 删除 parent_id = 0 的全部根菜单，但保留：
--    - path = '/system' 的系统管理；
--    - path = '/checkup' 的数据治理体检。
-- 2. 系统管理内只保留：租户、用户、角色、菜单、部门、操作日志。
--    删除路径：post、dict、messages、oauth2、social、area、login-log。
-- 3. 按根节点递归删除全部子菜单与 system_role_menu 授权。
--
-- 回滚（首次执行会创建备份表）：
--   BEGIN;
--   DELETE FROM system_menu;
--   INSERT INTO system_menu SELECT * FROM system_menu_backup_cleanup_20261207;
--   DELETE FROM system_role_menu;
--   INSERT INTO system_role_menu SELECT * FROM system_role_menu_backup_cleanup_20261207;
--   COMMIT;

BEGIN;

CREATE TABLE IF NOT EXISTS system_menu_backup_cleanup_20261207
AS TABLE system_menu;

CREATE TABLE IF NOT EXISTS system_role_menu_backup_cleanup_20261207
AS TABLE system_role_menu;

CREATE TEMP TABLE cleanup_roots(id BIGINT PRIMARY KEY) ON COMMIT DROP;

INSERT INTO cleanup_roots(id)
SELECT id
FROM system_menu
WHERE deleted = 0
  AND parent_id = 0
  AND path NOT IN ('/system', '/checkup');

INSERT INTO cleanup_roots(id)
SELECT m.id
FROM system_menu m
JOIN system_menu root ON root.id = m.parent_id
WHERE m.deleted = 0
  AND root.deleted = 0
  AND root.parent_id = 0
  AND root.path = '/system'
  AND m.path IN ('post', 'dict', 'messages', 'oauth2', 'social', 'area');

INSERT INTO cleanup_roots(id)
SELECT child.id
FROM system_menu child
JOIN system_menu audit ON audit.id = child.parent_id
JOIN system_menu root ON root.id = audit.parent_id
WHERE child.deleted = 0
  AND audit.deleted = 0
  AND root.deleted = 0
  AND root.parent_id = 0
  AND root.path = '/system'
  AND audit.path = 'log'
  AND child.path = 'login-log';

CREATE TEMP TABLE cleanup_menu_ids(id BIGINT PRIMARY KEY) ON COMMIT DROP;

INSERT INTO cleanup_menu_ids(id)
WITH RECURSIVE descendants AS (
    SELECT id FROM cleanup_roots
    UNION
    SELECT menu.id
    FROM system_menu menu
    JOIN descendants parent ON menu.parent_id = parent.id
    WHERE menu.deleted = 0
)
SELECT id FROM descendants;

CREATE TEMP TABLE cleanup_result(step TEXT PRIMARY KEY, deleted_rows BIGINT NOT NULL);

WITH deleted AS (
    DELETE FROM system_role_menu
    WHERE menu_id IN (SELECT id FROM cleanup_menu_ids)
    RETURNING 1
)
INSERT INTO cleanup_result(step, deleted_rows)
SELECT 'system_role_menu', COUNT(*) FROM deleted;

WITH deleted AS (
    DELETE FROM system_role_menu role_menu
    WHERE NOT EXISTS (
        SELECT 1 FROM system_menu menu WHERE menu.id = role_menu.menu_id
    )
    RETURNING 1
)
INSERT INTO cleanup_result(step, deleted_rows)
SELECT 'orphan_system_role_menu', COUNT(*) FROM deleted;

WITH deleted AS (
    DELETE FROM system_menu
    WHERE id IN (SELECT id FROM cleanup_menu_ids)
    RETURNING 1
)
INSERT INTO cleanup_result(step, deleted_rows)
SELECT 'system_menu', COUNT(*) FROM deleted;

COMMIT;

SELECT step, deleted_rows
FROM cleanup_result
ORDER BY step DESC;

SELECT id, name, path
FROM system_menu
WHERE deleted = 0
  AND parent_id = 0
ORDER BY sort, id;

SELECT
    (SELECT COUNT(*) FROM system_menu) AS menus_remaining,
    (SELECT COUNT(*) FROM system_role_menu) AS role_menus_remaining,
    (SELECT COUNT(*) FROM system_menu WHERE deleted = 0 AND parent_id = 0) AS root_menus_remaining;
