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
| `frontend/src/views/checkup` | 体检工作台、体检项目、数据接入、扫描与问题、执行报告、AI 接入页面 |
| `sql/checkup-menu.sql` | 菜单与按钮权限 |
| `sql/checkup-workbench-menu-pg.sql` | 体检工作台菜单（幂等） |
| `apply.ps1` | 把 overlay 应用到本机芋道源码 |

## 一键启动与自检

日常启动不需要记多个命令，先确认 `.env.local` 已填写 `DB_*` / `REDIS_*`，然后执行：

```powershell
pwsh -File integrations\yudao\dev\start-all.ps1
```

脚本会：

1. 重放 `apply.ps1`（可用 `-SkipApply` 跳过）；
2. 加载 `.env.local`；
3. 启动 FastAPI `127.0.0.1:8000`、芋道后端 `127.0.0.1:48080`、前端 `127.0.0.1:5173`；
4. 等待端口就绪并执行健康自检。

`start-all.ps1` 会自动使用仓库同级 `..\_tools` 下的 JDK 17 与 Maven；前端 `node_modules` 缺失时会自动执行 `pnpm install`。日志写入 `data\logs`。需要重启时加 `-Restart`：

```powershell
pwsh -File integrations\yudao\dev\start-all.ps1 -Restart
```

单独做自检：

```powershell
pwsh -File integrations\yudao\dev\check-health.ps1
```

自检覆盖端口 `5173` / `48080` / `8000`、`GET /login` 与 `GET /index` 返回 200、登录页无“芋道”且标题为“数据治理体检平台”、`admin/admin123` 与 `checkupagentuser/Test1234` 真实登录、体检 BFF `/checkup/project/meta`。任何一项失败都会返回非零退出码，便于定时任务或交付前检查“服务停了没人知道”的问题。

## 应用

```powershell
.\integrations\yudao\apply.ps1
```

脚本默认查找 `..\_upstream\ruoyi-vue-pro-*` 和 `..\_upstream\yudao-ui-admin-vue3-*`，也可以用 `-YudaoRoot` / `-UiRoot` 指定。

应用后：

0. 如使用动态菜单，执行一次工作台菜单脚本（幂等）：
   ```powershell
   docker cp integrations\yudao\sql\checkup-workbench-menu-pg.sql checkup-postgres:/tmp/checkup-workbench-menu-pg.sql
   docker exec checkup-postgres psql -U yudao -d ruoyi-vue-pro -v ON_ERROR_STOP=1 -f /tmp/checkup-workbench-menu-pg.sql
   ```

1. 配置环境变量。复制仓库根 `.env.example` 为 `.env.local`，填写远端 PostgreSQL / Redis：
   ```powershell
   Copy-Item .env.example .env.local
   # DB_HOST / DB_PORT / DB_NAME / DB_USER / DB_PASSWORD
   # REDIS_HOST / REDIS_PORT / REDIS_PASSWORD / REDIS_DB
   ```
   `.env.local` 已被 `.gitignore` 忽略，不要提交真实凭据。
2. 初始化远端库（只需一次）。库名默认是 `data_governance`，以 `.env.local` 的 `DB_NAME` 为准；建库后恢复备份，`psql` 可使用一次性客户端：
   ```powershell
   psql -h $env:DB_HOST -p $env:DB_PORT -U $env:DB_USER -d postgres -c "CREATE DATABASE data_governance"
   psql -h $env:DB_HOST -p $env:DB_PORT -U $env:DB_USER -d data_governance -f <backup.sql>
   ```
3. 启动 FastAPI：
   ```powershell
   $env:CHECKUP_INTERNAL_TOKEN='dev-checkup-token'
   .venv\Scripts\python.exe -m app.main
   ```
4. 启动芋道后端（需要 Java 17 + Maven）。`application-local.yaml` 只使用占位符，必须先从 `.env.local` 导入 `DB_*` / `REDIS_*` 环境变量：
   ```powershell
   mvn -pl yudao-server -am -DskipTests package
   java -jar yudao-server\target\yudao-server.jar --spring.profiles.active=local
   ```
5. 启动前端：
   ```powershell
   cd ..\_upstream\yudao-ui-admin-vue3-*
   pnpm install
   pnpm dev
   ```

默认地址：前端 `http://127.0.0.1:5173`，后端 `http://127.0.0.1:48080`，FastAPI `http://127.0.0.1:8000`。

`apply.ps1` 会把 `application-local.yaml` 的 master/slave 数据源切到 PostgreSQL，并改为读取 `DB_HOST` / `DB_PORT` / `DB_NAME` / `DB_USER` / `DB_PASSWORD`；Redis 读取 `REDIS_HOST` / `REDIS_PORT` / `REDIS_PASSWORD` / `REDIS_DB`。yaml 中不再保留真实默认值。PG 下 Druid 的 PreparedStatement 缓存会出现 `statement has been closed` 的间歇错误，因此数据源使用 HikariCP。

品牌 overlay 也在 `apply.ps1` 中：会覆盖 `index.html`、登录页组件、顶部布局、logo，并把 `VITE_APP_TITLE`、`VITE_APP_DEFAULT_LOGIN_TENANT`、`VITE_PORT` 写入前端 `.env` / `.env.local`。单租户部署下顶部租户切换入口已隐藏。所有改动只落在 `_upstream` 的副本，重新拉取上游后重跑 `apply.ps1` 即可恢复，不需要手工改 `_upstream`。

`up.ps1` 默认不启动任何容器；`docker-compose.yml` 仅保留为离线演示。需要本地容器时显式执行：

```powershell
.\integrations\yudao\dev\up.ps1 -OfflineDemo
```

回滚：恢复备份到原库或新建库，并将 `.env.local` 的 `DB_*` / `REDIS_*` 改回目标环境；本次迁移前的完整备份为 `C:\Users\Administrator.SC-202402081735\orca\backups\data_governance-20261208.dump`（`pg_restore` 格式）。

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
.venv\Scripts\python.exe research\tools\smoke_yudao_branding.py
```

`smoke_yudao_branding.py` 会检查 `/login` 与 `/index` 的标题、DOM、meta 不含“芋道”，并验证管理员与普通账号真实登录进入 `/index`；截图输出到 `research/source/login_branding_*.png` 与 `index_branding_*.png`。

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
- 体检工作台：登录首页直接展示项目、五步流程、问题分布、AI 建议和操作时间线；登记数据源、确认资产、扫描、报告下载和交付确认都在工作台完成。
- 首页：`apply.ps1` 会用 overlay 的 `frontend/src/views/Home/Index.vue` 替换芋道演示首页，直接渲染体检工作台。
- 菜单与按钮权限，包含 `checkup:agent:query` / `checkup:agent:confirm`。
- 租户隔离与操作人审计。

扫描、问题、报告仍按 #3–#8 逐步接入；Java 模块只做透传，不复制业务逻辑。
