# AI-native 接入与 MCP 能力

> 状态：#11 已完成：对话编排、真实画布、两阶段确认、工具轨迹和 MCP HTTP 冒烟均已落地
> 关联：#1 项目工作区、#2 数据接入、#11 AI-native 编排、`web/agent.html`、`app/agent_service.py`、`app/mcp_server.py`

## 1. 问题：现在是“表单驱动”，不是 AI-native

项目工作区把创建流程做成了表单：人选医院、选级别、勾系统、填表数量。它可靠，但产品感是“又一个数据治理后台”。AI-native 不是把表单换成聊天框，而是改变分工：

- **人表达意图**：用自然语言说清楚医院、系统、数据在哪、这次想解决什么。
- **Agent 拆解并调用工具**：查目录、校验范围、登记数据源、预览字段、生成资产。
- **确定性工具执行**：ID 生成、范围校验、审计、脱敏、落库都由代码完成，不靠模型“感觉”。
- **人确认关键写入**：创建项目、生成资产、启动扫描、发布报告必须有确认门禁。
- **界面展示结果与证据**：对话只是入口，右侧画布和工具轨迹才是可复核的产品对象。

一句话：**AI proposes, tools dispose, human confirms.**

## 2. 交互形态：对话 + 画布 + 轨迹

`prototype/agent.html` 验证的是三栏结构：

| 区域 | 作用 | 不能做成什么 |
| --- | --- | --- |
| 接入对话 | 收集意图、澄清歧义、解释影响 | 不能只有聊天记录，不能靠模型口述“已完成” |
| 工作区画布 | 展示项目、数据源、字段预览、资产等真实对象 | 不能是聊天内容的截图或摘要 |
| Agent 轨迹 | 每次工具调用的名称、读写类型、参数、结果、耗时 | 不能隐藏写入，不能没有 actor |

这条原则也适用于后续的扫描、问题分析和报告：对话负责发起，画布负责承载，轨迹负责解释。

## 3. MCP 是能力层，不是另一个 UI

MCP 让 Claude、Codex、院内助手或其他 agent 用同一套工具驱动体检包。UI 和外部 agent 共享同一服务层，避免“聊天里能做的事，界面上做不了”。

### 3.1 传输方式

```powershell
# stdio：给 Claude Desktop、Cursor、Codex 等本机 agent
.venv\Scripts\python.exe -m app.mcp_server

# Streamable HTTP：给内部助手或其他本机进程
.venv\Scripts\python.exe -m app.mcp_server --http --port 8766
```

HTTP 端点为 `http://127.0.0.1:8766/mcp`。v0 只监听 `127.0.0.1`，不做公网暴露。冒烟验证：

```powershell
.venv\Scripts\python.exe research\tools\smoke_mcp_http.py
```

只安装 MCP 依赖（不装测试工具）：

```powershell
uv pip install --python .venv\Scripts\python.exe -r requirements-mcp.txt
```

Claude Desktop 配置示例（路径换成自己的仓库）：

```json
{
  "mcpServers": {
    "checkup": {
      "command": "C:\\path\\to\\DataGovernance\\.venv\\Scripts\\python.exe",
      "args": ["-m", "app.mcp_server"],
      "env": {
        "CHECKUP_DB_PATH": "C:\\path\\to\\DataGovernance\\data\\checkup.db"
      }
    }
  }
}
```

### 3.2 当前工具（v0，已实现）

| 工具 | 类型 | 作用 |
| --- | --- | --- |
| `get_platform_manifest` | 读 | 系统目录、医院级别、数据模式、范围阈值、工作流 |
| `list_projects` | 读 | 按医院/编号/负责人搜索项目 |
| `get_project` | 读 | 项目详情、范围快照、警告 |
| `create_checkup_project` | 写 | 创建 draft 项目，返回项目编号 |
| `update_checkup_project` | 写 | 修改草稿；启动后范围字段被拒 |
| `activate_checkup_project` | 写 | 启动并冻结范围；有警告需 `acknowledge_warnings` |
| `archive_checkup_project` | 写 | 归档，转为只读 |
| `get_project_audit` | 读 | 审计事件倒序 |
| `register_file_source` | 写 | 登记文件/目录/SFTP，只存元数据 |
| `list_sources` / `get_source` | 读 | 数据源状态和错误 |
| `preview_source` | 读 | 前 20 行脱敏预览，返回一次性令牌 |
| `suggest_field_mapping` | 读 | 字段 → 医疗标准字段/业务域 |
| `confirm_source_assets` | 写 | 用 `preview_token` 写入 Asset/Field |
| `prepare_source_import` | 写 | 登记 Source、生成真实预览和 `confirmation_id`，不创建 Asset |
| `commit_source_import` | 写 | 使用确认单写入 Asset/Field，只能执行一次 |
| `get_agent_confirmation` | 读 | 查询确认单状态、摘要和过期时间 |
| `list_assets` / `get_asset` | 读 | 资产搜索和字段下钻 |

资源：

- `checkup://projects`
- `checkup://projects/{project_id}`
- `checkup://catalog`

Prompt：

- `hospital-checkup-intake`：按“先问医院/问题/数据，再给范围建议，最后创建”的顺序引导对话。

### 3.3 #2 已补的工具（MCP-first 实现）

数据接入没有先做一套 REST 再“顺手”包 MCP。工具契约、REST 和芋道页面复用同一服务层：

| 工具 | 类型 | 契约要点 |
| --- | --- | --- |
| `register_file_source` | 写 | 单文件、目录、SFTP；只存访问方式与元数据，不存密码/原始样例 |
| `preview_source` | 读 | 返回前 20 行、编码、分隔符、字段类型；敏感值掩码；结果不落库 |
| `suggest_field_mapping` | 读 | 字段 → 医疗标准字段；返回置信度与待确认项 |
| `confirm_source_assets` | 写 | 只把确认后的字段/类型写成 Asset/Field；写审计 |
| `list_assets` / `get_asset` | 读 | 搜索、筛选、字段详情 |

`prepare_source_import` 返回的 `confirmation_id` 是正式确认对象：绑定项目、actor、操作内容、内容摘要和过期时间，只能使用一次。`preview_token` 不再是外部 agent 需要直接处理的参数；它被封装在确认单里。

### 3.4 确认门禁

写工具是 agent 最容易越界的地方。v0 已升级为两阶段：

```
prepare_source_import(source) -> preview + confirmation_id
commit_source_import(confirmation_id) -> assets
```

确认本身是服务端对象，记录谁在什么时候确认了什么，而不是只依赖模型自觉。actor 不匹配、过期、内容摘要不一致和重复提交都会被服务端拒绝。

### 3.5 内置接入工作区

`/agent` 是可直接运行的 AI 接入工作区：

- 左侧：自然语言收集系统、路径和接入方式；模型不可用时可用手工表单降级。
- 中间：展示真实 Source、Preview、字段建议、确认单和已写入 Asset。
- 右侧：展示服务端工具轨迹，包含名称、读写类型、参数摘要、结果、耗时和 actor。
- 确认按钮调用 `POST /api/agent/confirmations/{id}/commit`；提交前资产数为 0。

相关接口：

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `GET` | `/api/agent/examples` | 合成数据路径 |
| `POST` | `/api/agent/sessions` | 创建接入对话 |
| `POST` | `/api/agent/sessions/{id}/messages` | 发送意图 |
| `POST` | `/api/agent/prepare` | 手工表单生成预览和确认单 |
| `GET` | `/api/agent/confirmations/{id}` | 查询确认单 |
| `POST` | `/api/agent/confirmations/{id}/commit` | 确认写入资产 |
| `GET` | `/api/agent/trace` | 查询工具轨迹 |

浏览器端到端验收：

```powershell
.venv\Scripts\python.exe -m pytest tests\test_ui_agent.py -q
```

## 4. 审计与身份

- 每个写工具都接收 `actor`，默认 `MCP Agent`；建议外部 agent 传真实客户端名（如 `Claude Desktop`、`Codex`）。
- 审计记录动作、actor、变更前后摘要、时间。
- UI 和 MCP 共享同一套审计，不出现“聊天里改过、界面查不到”。
- v0 没有登录；actor 是自报字段，只适合单机可信环境。#9 再补 token/角色/来源校验。

## 5. 模型与供应商无关

- MCP 层不绑定模型；Claude、Codex、Qwen、院内私有模型都可以接。
- 内部助手面板后续只做一个 MCP client + 可配置 OpenAI-compatible endpoint，不把业务逻辑写进 prompt。
- 模型不可用时，UI 仍能完成所有操作；AI 是加速器，不是单点依赖。

## 6. 路线图

| 阶段 | 内容 | 验证 |
| --- | --- | --- |
| M0（已完成） | 项目工作区 + 8 个 MCP 工具 + 对话接入原型 | `tests/test_mcp_server.py`、`smoke_agent.py` |
| M1（#2，已完成） | 文件/SFTP 工具、预览、字段确认、资产查询 | 用 `sample-data/csv` 通过 MCP 导入 12 张表 |
| M2（#4/#5） | 扫描、问题、规则包工具 | 对话触发扫描，返回问题证据 |
| M3（#7/#8） | 报告生成、只读报告页、交付确认 | 对话生成 3 页报告，客户只读查看 |
| M4（已完成） | 内置接入工作区：对话 + 画布 + 轨迹 + 确认 UI | `tests/test_agent_api.py`、`tests/test_ui_agent.py` |

## 7. 非目标

- 不做“只靠聊天”的产品；没有画布和轨迹的 chat 不算 AI-native。
- 不让模型直接生成 Finding，也不让模型绕过规则目录。
- 不做公网 MCP 市场或多租户 agent 网关。
- 不为某一家模型写死 prompt 或 SDK。
