# 医疗数据治理产品研究

本仓库包含十二部分内容：

1. **颐邦科技竞品拆解**：基于公开官网、汇报材料和招投标信息，还原其产品矩阵、技术路线与商业路径。
2. **产品方向草案**：从“高质量数据集工具链”转向“医疗数据治理平台”的定位、架构、MVP 与 90 天推进方案。
3. **可点击产品原型**：一个面向医院数据治理的原创演示原型，用于验证信息架构和核心闭环。
4. **可运行的体检工作区 v0.1**：项目创建、范围快照、状态流转和审计，FastAPI + SQLite 本地持久化。
5. **芋道管理后台接入**：登录、RBAC、租户和菜单复用芋道，体检域作为独立 FastAPI 微服务接入。
6. **数据接入与资产元数据 v0.1**：CSV/Excel/目录/SFTP 接入、脱敏预览、字段映射建议和资产确认。
7. **规则扫描与问题工作流 v0.1**：SQLite/MySQL/PostgreSQL 只读连接器、32 条规则、问题状态流转和审计。
8. **执行报告 v0**：3 页正文 + 完整问题附录，HTML/PDF 导出。
9. **单机离线交付包 v0.1**：内置 Python 依赖、启动脚本、合成数据和 A0–A8 验收，断网环境可直接演示。
10. **五系统医院数据仿真包**：HIS/EMR/LIS/病案首页/医保五套目录，覆盖 GBK、BOM、多 Sheet Excel、SQLite 和模拟 SFTP。
11. **AI 接入工作区**：对话收集意图、真实预览画布、两阶段确认单、工具轨迹，以及可供 Claude/Codex 调用的 MCP 工具。
12. **体检工作台**：登录后一屏串起项目、接入、扫描、报告和交付，主操作直接完成并即时刷新。

## 快速入口

- 产品方向简报：`prototype/index.html`
- 体检包交付版原型：`prototype/checkup.html`
- 完整平台原型：`prototype/app.html`
- 竞品拆解：`docs/01-yibang-teardown.md`
- 产品方向：`docs/02-product-direction.md`
- 原型说明：`docs/03-prototype-guide.md`
- 医院数据源地图：`docs/04-hospital-data-source-map.md`
- 体检包交付手册：`docs/05-checkup-delivery-playbook.md`
- 体检包 v0 PRD：`docs/06-prd-checkup-v0.md`
- 规则目录 v0：`docs/07-rule-catalog-v0.md`
- 合成医院数据包：`sample-data/README.md`
- 五系统仿真包：`sample-data/five-systems/README.md`
- 公开资料索引：`research/sources.md`
- 项目工作区实现说明：`docs/08-workspace-v0.md`
- AI-native 接入与 MCP：`docs/09-ai-native-mcp.md`
- 数据接入与资产 v0：`docs/10-source-access-v0.md`
- 执行报告 v0：`docs/11-report-v0.md`
- 客户只读交付 v0：`docs/12-delivery-v0.md`
- 安全与离线加固 v0：`docs/13-security-v0.md`
- 体检工作台 v0：`docs/14-workbench-v0.md`
- 单机离线交付包：`packaging/offline/README.md`
- AI 接入工作区：`/agent`、`docs/09-ai-native-mcp.md`
- 芋道接入说明：`integrations/yudao/README.md`

## 离线体验包

构建（联网机器，Windows）：

```powershell
pwsh -File packaging\offline\build_wheelhouse.ps1
pwsh -File packaging\offline\build_bundle.ps1
```

产物为 `dist/checkup-offline-v0.1.0.zip`（不提交到仓库）。目标机器解压后运行：

```powershell
.\start.ps1
.\acceptance.ps1
```

`start.ps1` 会创建本地 `.venv`、从内置 wheelhouse 安装依赖并启动服务；`acceptance.ps1` 在临时数据目录跑 A0–A8，不会污染演示数据。

## 运行体检工作区（v0.1）

技术栈：Python 3.12+ / FastAPI / SQLite / 原生 HTML + CSS + JS（复用 `prototype/assets` 的设计系统）。

```powershell
uv venv .venv
uv pip install --python .venv\Scripts\python.exe -r requirements.txt -r requirements-dev.txt
.venv\Scripts\python.exe -m app.main
```

打开 `http://127.0.0.1:8000`。数据默认保存到 `data/checkup.db`，可用环境变量 `CHECKUP_DB_PATH` 覆盖；接口文档在 `http://127.0.0.1:8000/api/docs`。

首次体验可以先写入三条演示项目（已有项目时不会重复写入）：

```powershell
.venv\Scripts\python.exe -m app.seed
```

```powershell
.venv\Scripts\python.exe -m pytest
```

原有静态原型仍可直接双击打开：`prototype/index.html`、`prototype/checkup.html`、`prototype/app.html`。

AI-native 接入原型：`prototype/agent.html`（对话 + 画布 + 工具轨迹）。

## MCP

把体检项目能力暴露给 Claude Desktop、Codex、Cursor 或院内助手：

```powershell
.venv\Scripts\python.exe -m app.mcp_server
```

本机 HTTP 模式：

```powershell
.venv\Scripts\python.exe -m app.mcp_server --http --port 8766
```

当前工具覆盖项目、数据接入、扫描、问题处理、报告生成和报告查询。工具、资源和客户端配置见 `docs/09-ai-native-mcp.md`。

## 芋道后台

产品主入口改为芋道 `ruoyi-vue-pro` 管理后台；体检域保持独立 FastAPI 服务：

```powershell
pwsh -File integrations\yudao\apply.ps1
pwsh -File integrations\yudao\dev\start-all.ps1
pwsh -File integrations\yudao\dev\check-health.ps1
```

`start-all.ps1` 会加载 `.env.local`、启动前端 `5173`、芋道后端 `48080` 与 FastAPI `8000`，并执行健康自检；`-Restart` 可重启三个服务。`check-health.ps1` 单独检查端口、登录页、`/index` 和两个账号的真实登录。`apply.ps1` 会把 Java 代理模块、Vue 页面、品牌 overlay、PostgreSQL 驱动和菜单权限应用到本机芋道源码。需要本地 PostgreSQL + Redis 容器时显式执行 `up.ps1 -OfflineDemo`。详细步骤、鉴权与租户说明见 `integrations/yudao/README.md`。

## 重要说明

- 原型中的医院、患者、指标、金额均为演示数据，不代表真实机构或真实病例。
- `sample-data/` 中全部为合成数据，不含真实患者信息；表结构为示意，不代表任何厂商。
- 竞品材料中的“3 天建设”“99.99% 准确率”等表述，均按其公开宣传口径引用，未做独立验证。
- 原型复刻的是业务闭环、信息架构和交互模式，界面、文案与代码均为原创，不使用对方图片或受版权保护的素材。
