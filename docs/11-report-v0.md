# 执行报告 v0

## 1. 目标

把一次体检扫描变成可直接交付给院方的报告：

- 3 页 A4 正文：执行摘要、资产与质量问题、合规风险与 90 天路线；
- 完整问题附录：全部问题、脱敏证据摘要、责任人/截止日期、整改建议；
- PDF 内嵌中文字体、页码、项目/扫描/规则版本；
- 同扫描、同规则版本可复现。

## 2. 生成方式

后端：`app/report.py`，由 FastAPI 同步生成 HTML，再用 Playwright Chromium 打印为 PDF。

```powershell
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

生成接口：

```http
POST /api/projects/{project_id}/reports
{"scan_id": "SCAN-..."}
```

`scan_id` 为空时使用最近一次扫描。生成成功后返回报告编号、HTML/PDF 路径与摘要。

其他接口：

```http
GET /api/projects/{project_id}/reports
GET /api/projects/{project_id}/reports/{report_id}
GET /api/projects/{project_id}/reports/{report_id}/html
GET /api/projects/{project_id}/reports/{report_id}/pdf
```

## 3. 报告结构

### 第 1 页：执行摘要

- 医院、周期、项目编号、扫描编号、规则版本；
- 质量得分与评级；
- 资产/字段/行数、问题数量；
- 执行摘要、关键结论、报告结构。

### 第 2 页：资产与质量问题

- 资产概览（最多 14 张，其余提示见资产地图）；
- 质量维度通过率；
- Top 5 重点问题。

### 第 3 页：合规风险与治理路线

- 合规类问题与敏感字段；
- 30/60/90 天路线；
- 签字确认。

### 附录

- 全部问题；
- 级别、状态、规则、资产/字段、影响条数、责任人/截止、脱敏证据摘要、整改建议。

## 4. 选择规则

正文只放 5 条重点问题：

1. 优先已确认问题；
2. 其次待确认的高优先级问题；
3. 不足 5 条时，用其余问题按严重级别和影响条数补齐。

附录保留全部问题。报告正文不包含原始 PHI；证据摘要来自规则引擎的脱敏证据。

## 5. PDF 依赖

- Playwright（Python）与 Chromium；
- Windows 默认使用 `ms-playwright/chromium-1255/chrome-win64/chrome.exe`；
- 可用 `CHECKUP_CHROME_PATH` 指定 Chromium 路径。

PDF 生成失败会返回可读错误（`REPORT_PDF_FAILED` / `REPORT_PDF_UNAVAILABLE`），报告状态标记为 `failed`，并写入审计。

## 6. 数据与审计

- 报告记录：`reports` 表（迁移 `007_reports.sql`）；
- HTML/PDF 默认保存到 `data/reports/{project_id}/{report_id}/`；
- 可用 `CHECKUP_DATA_DIR` 覆盖数据目录；
- 生成、失败均写入 `audit_events`；
- 报告不包含原始敏感样例。
