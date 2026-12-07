# 芋道接入

目标：芋道负责登录、RBAC、租户、菜单和操作入口；体检域作为独立 FastAPI 微服务，通过芋道 BFF 暴露。

```
Vue3 管理后台
   │  /admin-api/checkup/**
   ▼
芋道 yudao-server（Spring Boot）
   │  @PreAuthorize + TenantContextHolder + X-Actor
   ▼
FastAPI 体检微服务（:8000）
   │
   ▼
SQLite / 后续 PostgreSQL
```

## 为什么不是直接上 yudao-cloud

当前仓库是 `ruoyi-vue-pro` 单体版（`yudao-server`），已经自带 RBAC、租户、菜单、审计和前端。v0 先用单体做 BFF：

- 不引入 Nacos、Gateway、Spring Cloud 的运维成本；
- 体检服务仍是独立进程、独立数据库，边界不糊；
- 芋道侧只做鉴权、租户透传和协议转换，不写体检业务；
- 以后要上 `yudao-cloud`，把 `CheckupServiceClient` 换成 Gateway 路由即可，领域 API 不变。

## 目录

| 路径 | 内容 |
| --- | --- |
| `backend/yudao-module-checkup` | Java 代理模块，提供 `/checkup/project/**`、`/checkup/source/**`、`/checkup/scan/**`、`/checkup/report/**`、`/checkup/agent/**` |
| `frontend/src/api/checkup` | 前端 API |
| `frontend/src/views/checkup` | 体检项目、数据接入、扫描与问题、执行报告、AI 接入页面 |
| `sql/checkup-menu.sql` | 菜单与按钮权限 |
| `apply.ps1` | 把 overlay 应用到本机芋道源码 |

## 应用

```powershell
.\integrations\yudao\apply.ps1
```

脚本默认查找 `..\_upstream\ruoyi-vue-pro-*` 和 `..\_upstream\yudao-ui-admin-vue3-*`，也可以用 `-YudaoRoot` / `-UiRoot` 指定。

应用后：

1. 启动 PostgreSQL + Redis 并初始化（首次会导入芋道 PG 脚本和体检菜单）：
   ```powershell
   .\integrations\yudao\dev\up.ps1
   ```
   本地默认：`ruoyi-vue-pro` / `yudao` / `yudao123`，Redis 无密码。
2. 启动 FastAPI：
   ```powershell
   $env:CHECKUP_INTERNAL_TOKEN='dev-checkup-token'
   .venv\Scripts\python.exe -m app.main
   ```
3. 启动芋道后端（需要 Java 17 + Maven）：
   ```powershell
   mvn -pl yudao-server -am -DskipTests package
   java -jar yudao-server\target\yudao-server.jar --spring.profiles.active=local
   ```
4. 启动前端：
   ```powershell
   cd ..\_upstream\yudao-ui-admin-vue3-*
   pnpm install
   pnpm dev
   ```

默认地址：前端 `http://localhost:80`，后端 `http://localhost:48080`，FastAPI `http://127.0.0.1:8000`。

`apply.ps1` 会把 `application-local.yaml` 的 master/slave 数据源从 MySQL 切到 PostgreSQL，并补 PostgreSQL runtime 驱动。PG 下 Druid 的 PreparedStatement 缓存会出现 `statement has been closed` 的间歇错误，因此本地数据源改用 HikariCP；MySQL 版菜单 SQL 保留在 `sql/checkup-menu.sql`，PostgreSQL 版为 `sql/checkup-menu-pg.sql`。

## 清理芋道演示菜单

首次接入产品环境时，执行：

```powershell
docker cp integrations\yudao\sql\cleanup-demo-menus-pg.sql checkup-postgres:/tmp/cleanup-demo-menus-pg.sql
docker exec checkup-postgres psql -U yudao -d ruoyi-vue-pro -v ON_ERROR_STOP=1 -f /tmp/cleanup-demo-menus-pg.sql
```

规则：

- 只保留根菜单 `系统管理（/system）` 与 `数据治理体检（/checkup）`；
- 系统管理只保留租户、用户、角色、菜单、部门、操作日志；
- 递归删除其余根模块及子菜单，并清除 `system_role_menu` 授权和悬空授权；
- 首次执行会创建 `system_menu_backup_cleanup_20261207` 与 `system_role_menu_backup_cleanup_20261207`。

回滚：

```sql
BEGIN;
DELETE FROM system_menu;
INSERT INTO system_menu SELECT * FROM system_menu_backup_cleanup_20261207;
DELETE FROM system_role_menu;
INSERT INTO system_role_menu SELECT * FROM system_role_menu_backup_cleanup_20261207;
COMMIT;
```

## 已验证

- Docker PostgreSQL 16 + Redis 7 启动、芋道 PG 初始化脚本导入成功。
- 芋道 `admin/admin123` 连续 10 次登录成功。
- 芋道登录 → `/admin-api/checkup/project/**` → FastAPI → SQLite 全链路通过。
- Vue 页面完成“列表 → 新建 → 详情 → 启动”，审计 actor 记录为 `芋道源码#1`。
- 数据接入页面完成“项目选择 → 数据源登记 → 脱敏预览 → 资产确认 → 资产地图”。

浏览器冒烟：

```powershell
.venv\Scripts\python.exe research\tools\smoke_yudao.py
.venv\Scripts\python.exe -X utf8 research\tools\smoke_yudao_sources.py
```

## 鉴权与租户

- 前端只访问 `/admin-api/checkup/**`，不直接访问 FastAPI。
- 芋道安全框架校验登录态；控制器上的 `@PreAuthorize("@ss.hasPermission('checkup:project:*')")` 做按钮级 RBAC。
- `TenantContextHolder` 的租户号通过 `X-Tenant-Id` 透传；FastAPI 的 `projects` / `audit_events` 按 `tenant_id` 隔离。
- 操作人通过 `X-Actor` 透传（昵称#用户编号），写入体检审计。
- `X-Checkup-Internal-Token` 只用于芋道 → FastAPI 的内部调用；FastAPI 默认不校验（本地开发），生产必须同时设置两端。

## 当前覆盖

- 体检项目列表、创建、编辑、详情、审计、启动、归档。
- 文件/目录/SFTP 数据源登记、脱敏预览、字段映射建议、资产确认、资产搜索。
- 扫描与问题、执行报告页面。
- AI 接入：项目会话、结构化建议、两阶段确认、工具轨迹、MCP 服务状态。
- 项目详情「AI 状态」：最近会话、待确认数、最近建议摘要。
- 首页：`apply.ps1` 会用 overlay 的 `frontend/src/views/Home/Index.vue` 替换芋道演示首页，只保留体检工作区入口。
- 菜单与按钮权限，包含 `checkup:agent:query` / `checkup:agent:confirm`。
- 租户隔离与操作人审计。

扫描、问题、报告仍按 #3–#8 逐步接入；Java 模块只做透传，不复制业务逻辑。
