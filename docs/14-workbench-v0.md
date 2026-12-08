# 体检工作台 v0

目标：登录后先看到单个**体检包**的全流程，而不是入口卡片。工作台把项目、数据接入、扫描、报告和交付串在一屏内；需要细节时再进入现有四个页面。

## 页面结构

1. 顶部项目选择器，默认最近更新的项目，并提供「新建体检项目」。
2. 项目信息条：医院、级别、周期、范围、负责人、状态。
3. 五步流程条：
   - 登记项目 → 数据接入 → 规则扫描 → 执行报告 → 客户交付；
   - 每步显示状态徽章、关键数字、主操作按钮和「查看明细」；
   - 主操作直接调用现有接口，完成后刷新工作台数字。
4. 下方左栏：问题分布（严重度 + 规则）与最近问题。
5. 下方右栏：AI 建议与待确认项（复用 `agent_workflow`）与操作时间线（`audit_events`）。

登录首页 `/index` 直接渲染工作台；动态菜单中的「体检工作台」指向 `/checkup/workbench`。两者使用同一个 Vue 组件。

## 工作台内动作

| 步骤 | 主操作 | 复用接口 |
| --- | --- | --- |
| 登记项目 | 启动项目 / 编辑负责人、结束日期、备注 | `project/activate`、`project/update` |
| 数据接入 | 登记数据源、脱敏预览、确认资产 | `source/create`、`source/preview`、`source/confirm` |
| 规则扫描 | 执行扫描 / 重试扫描 | `scan/run`、`scan/retry` |
| 执行报告 | 生成报告 / 重新生成 / 下载 PDF | `report/generate`、`report/retry`、`report/pdf` |
| 客户交付 | 创建只读链接 / 确认交付 / 打开只读页 | `report/delivery`、`report/delivery/confirm` |

「确认交付」只是把现有客户确认动作通过 BFF 暴露给有 `checkup:report:delivery` 权限的交付人员；FastAPI 仍走原来的 `POST /api/delivery/{token}/confirm`。

## 只读聚合接口

```http
GET /api/projects/{projectId}/workbench
```

返回：

- 项目详情；
- 数据源状态与数量、资产数量、字段数、敏感级别、业务域；
- 最近扫描、扫描次数；
- 问题总数、严重级别、状态、按规则分布、最近 6 条问题；
- 最近报告与交付状态；
- `agent_workflow` 的项目状态；
- 项目相关审计事件（过滤掉重复的 finding/asset 明细，保留操作时间线）。

芋道 BFF：

```http
GET /admin-api/checkup/workbench/{projectId}
```

权限沿用 `checkup:project:query`；按钮级动作继续使用各自原有权限。

## 菜单

新环境执行：

```powershell
docker cp integrations\yudao\sql\checkup-workbench-menu-pg.sql checkup-postgres:/tmp/checkup-workbench-menu-pg.sql
docker exec checkup-postgres psql -U yudao -d ruoyi-vue-pro -v ON_ERROR_STOP=1 -f /tmp/checkup-workbench-menu-pg.sql
```

脚本是幂等的，菜单 ID 为 `910042`，授权角色 1 和 2。

## 验收

```powershell
.venv\Scripts\python.exe -m pytest
cd ..\_upstream\yudao-ui-admin-vue3-283486db
pnpm build:local
```

工作台全流程冒烟（管理员 + 普通账号）：

```powershell
.venv\Scripts\python.exe -X utf8 research\tools\smoke_yudao_workbench.py
```

截图与下载文件在 `research/source/workbench_*.png`、`research/source/workbench_report_download_*.pdf`。
