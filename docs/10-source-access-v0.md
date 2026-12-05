# 数据接入与资产元数据 v0.1

> 对应 GitHub issue #2。目标：让医院在没有开放数据库的情况下，也能先把脱敏 CSV/Excel、目录或 SFTP 文件接进来，形成可确认的 Asset/Field。

## 1. 这一版解决什么

医院真实项目里，数据库开放往往要过信息中心、业务科室、安全和厂商四道关。文件/SFTP 是最现实的一等入口。

v0.1 的闭环是：

```
登记数据源 → 脱敏预览前 20 行 → 字段映射建议 → 用户确认 → 写入 Asset/Field → 资产搜索
```

没有确认的预览不会落库；预览只返回掩码值，不持久化原始样例。

## 2. 支持范围

| 维度 | v0.1 |
| --- | --- |
| 单文件 | CSV、TSV、TXT、XLSX、XLSM、XLS |
| 目录 | 递归发现受支持文件，单文件失败不阻塞其他文件 |
| SFTP | 远端文件或目录；密码只从环境变量读取，私钥路径可选 |
| 编码 | UTF-8、UTF-8 BOM、GB18030/GBK |
| Excel | 多 Sheet；每个 Sheet 可形成一个候选资产 |
| 预览 | 前 20 行，字段类型、空值率、敏感级别、脱敏样例 |
| 字段映射 | 医疗字段字典 + 同义词 + 相似度，低置信度标记待确认 |
| 资产 | 技术名、业务名、业务域、行数、字段数、敏感级别、审计 |

不在 v0.1：SQL Server/Oracle/达梦、HL7/FHIR、DICOM、OCR、临床 NLP、自动 ICD 编码。

## 3. 数据模型

新增三张表：

- `data_sources`：项目下的一个系统/文件集，保存接入方式、路径、状态和安全配置摘要。
- `assets`：确认后的一张表/文件/Sheet，保存业务名、技术名、业务域、行数和敏感级别。
- `fields`：资产字段，保存类型、空值率、敏感级别和脱敏样例。
- `preview_tokens`：一次性预览确认令牌，绑定项目、数据源、范围和过期时间。

安全约束：

- `config_json` 不保存密码；SFTP 密码通过 `credential_env` 指向环境变量。
- 预览返回的姓名、身份证、手机号、地址等直接标识符全部掩码。
- `fields.sample_masked` 只保存掩码值。
- 所有登记、预览、确认和失败都写 `audit_events`。

## 4. REST API

前缀：`/api/projects/{project_id}`

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `POST` | `/sources` | 登记文件、目录或 SFTP |
| `GET` | `/sources` | 数据源列表 |
| `GET` | `/sources/{id}` | 数据源详情 |
| `POST` | `/sources/{id}/preview` | 脱敏预览并返回 `preview_token` |
| `POST` | `/sources/{id}/mapping` | 字段映射建议 |
| `POST` | `/sources/{id}/confirm` | 确认预览并生成资产 |
| `GET` | `/sources/{id}/audit` | 数据源审计 |
| `GET` | `/assets` | 资产搜索、来源/业务域/敏感级别筛选 |
| `GET` | `/assets/{id}` | 资产字段详情 |

芋道 BFF 对应 `/admin-api/checkup/source/**`，页面入口为“数据治理体检 → 数据接入”。

## 5. MCP 工具

| 工具 | 类型 | 作用 |
| --- | --- | --- |
| `register_file_source` | 写 | 登记文件/目录/SFTP，不保存密码 |
| `list_sources` / `get_source` | 读 | 查看数据源状态和错误 |
| `preview_source` | 读 | 前 20 行脱敏预览，返回一次性令牌 |
| `suggest_field_mapping` | 读 | 字段 → 医疗标准字段/业务域/敏感级别 |
| `confirm_source_assets` | 写 | 用 `preview_token` 写入 Asset/Field |
| `list_assets` / `get_asset` | 读 | 资产搜索和字段下钻 |

## 6. 验收

已覆盖：

- 12 个合成 CSV 导入为 12 个资产、116 个字段。
- UTF-8/GBK、XLSX 多 Sheet、缺失路径可读错误、项目未启动拦截。
- 预览令牌一次性、过期和范围校验。
- 姓名/身份证/手机号掩码；数据库不保存原始样例。
- MCP 走完“登记 → 预览 → 确认 → 资产查询”。
- 芋道页面完成“项目选择 → 数据源列表 → 预览 → 资产地图”。

测试：

```powershell
.venv\Scripts\python.exe -m pytest
.venv\Scripts\python.exe -X utf8 research\tools\smoke_yudao_sources.py
```

## 7. 已知限制

- SFTP 已实现配置、连接和读取，但当前自动化测试没有起真实 SFTP 服务；上线前需用院内测试账号验一次。
- 大文件目前会完整读取后计算行数；v0.1 适合体检包的 50–100 张核心表，不适合全量生产库。
- 字段映射是确定性字典 + 相似度，不是 LLM；低置信度字段必须在界面确认。
- 资产业务名和字段业务名可在确认前修改；v0.1 还没有单独的字段编辑接口。
- 数据源目录权限、临时文件清理和凭据加密在 #9 继续加固。
