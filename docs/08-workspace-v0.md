# 项目工作区 v0.1

对应 GitHub issue #1（`[checkup-v0] 项目工作区与本地持久化`）。目标是把原型里的 S1/S2 落成可运行、可持久化、可审计的内部交付工具。

> 接入芋道后，`web/` 静态工作区仍作为独立开发/演示入口；产品主入口是芋道管理后台。见 `integrations/yudao/README.md`。

## 已实现

- 创建体检项目：医院名称、级别、负责人、起止日期、数据模式、系统范围、核心表预算、备注。
- 项目编号：`CKP-YYYYMMDD-NNN`，按天顺序生成。
- 项目列表：搜索（医院/编号/负责人）、状态筛选、空/加载/错误状态、统计卡片。
- 项目详情：范围快照、范围提示、下一步、项目信息、审计时间线。
- 状态流转：`draft`（待启动）→ `active`（进行中）→ `archived`（已归档）。
- 范围规则：超过 5 个系统、少于 50 张或多于 100 张表、周期超过 14 天时提示；有提示时启动必须二次确认。
- 审计：创建、修改、启动、归档都记录操作人、动作、变更摘要和时间；项目启动后范围冻结，只能改负责人、结束日期和备注。
- 本地持久化：默认 `data/checkup.db`；进程重启后数据仍在。

## 运行与测试

```powershell
uv venv .venv
uv pip install --python .venv\Scripts\python.exe -r requirements-dev.txt
.venv\Scripts\python.exe -m app.main
.venv\Scripts\python.exe -m app.seed
.venv\Scripts\python.exe -m pytest
```

浏览器冒烟（需先启动 `127.0.0.1:8765`）：

```powershell
.venv\Scripts\python.exe research\tools\smoke_workspace.py
```

## 代码结构

| 路径 | 作用 |
| --- | --- |
| `app/factory.py` | FastAPI 应用工厂、静态资源、异常格式 |
| `app/api.py` | `/api` 路由 |
| `app/repository.py` | 项目读写、状态机、范围提示、审计 |
| `app/schemas.py` | 请求校验 |
| `app/catalog.py` | 18 个医院系统、级别、数据模式、范围阈值 |
| `app/db.py` | SQLite 连接、事务、迁移 |
| `app/migrations/001_init.sql` | `projects`、`audit_events` |
| `web/index.html` | 项目工作区页面 |
| `web/assets/workspace.js` | 列表、详情、表单、启动/归档交互 |
| `tests/test_projects_api.py` | API、校验、审计、持久化测试 |
| `tests/test_ui_projects.py` | 真实浏览器端到端测试 |

`web/assets/app.css` 和 `tokens.css` 复制自 `prototype/assets/`，让交付包不依赖原型目录；原型本身仍可独立打开。

## API

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `GET` | `/api/health` | 健康检查 |
| `GET` | `/api/meta` | 系统目录、医院级别、数据模式、范围阈值 |
| `GET` | `/api/projects?q=&status=` | 项目列表、总数、状态统计 |
| `POST` | `/api/projects` | 创建项目，返回 201 |
| `GET` | `/api/projects/{id}` | 项目详情 |
| `PATCH` | `/api/projects/{id}` | 修改项目；启动后范围字段返回 409 |
| `POST` | `/api/projects/{id}/activate` | 启动；范围有提示时必须 `acknowledge_warnings=true` |
| `POST` | `/api/projects/{id}/archive` | 归档 |
| `GET` | `/api/projects/{id}/audit` | 审计事件，倒序 |

操作人通过 `X-Operator` 请求头传入（前端会做 URL 编码），默认“交付负责人”。v0 没有登录和权限系统，只适合单机内部使用。

## 本票没有做

- 数据源、资产、扫描、问题、报告（#2–#8）。
- 登录、角色权限、客户账号。
- 多租户、公网 SaaS、后台任务队列。
- 编辑已归档项目。

#2 已完成

CSV/Excel/目录/SFTP 接入、脱敏预览、字段映射建议和资产确认已经落地，详见 `docs/10-source-access-v0.md`。

当前 #1–#10 已完成：#1 项目工作区、#2 文件/SFTP 接入、#3 数据库只读连接器、#4 20 条通用规则、#5 12 条病案首页/医保规则、#6 问题工作流、#7 三页执行报告与附录、#8 客户只读交付与确认、#9 安全与离线加固、#10 单机离线打包与合成数据验收。

离线包构建与验收说明见 `packaging/offline/README.md`。干净解压后使用 Python 3.14 实测 A0–A8 全部通过，报告为 3 页正文 + 2 页附录。

#12 五系统仿真包已完成：HIS/EMR/LIS/病案首页/医保分目录，覆盖 GBK、UTF-8 BOM、分号分隔、多 Sheet Excel、SQLite、模拟 SFTP、字段字典、接入勘察表和 17 个可复核预置问题。实测五系统扫描命中全部 17 个期望规则。

#11 AI-native 接入工作区已完成：`/agent` 支持对话或手工表单 → 真实 Source/Preview → `confirmation_id` → 确认写入资产；工具轨迹记录读写类型、参数摘要、结果、耗时和 actor。MCP 新增 `prepare_source_import` / `commit_source_import` / `get_agent_confirmation`。
