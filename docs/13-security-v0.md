# 安全、清理与离线加固 v0

## 1. 连接凭据

数据库/SFTP 密码有两种方式：

1. **加密保存**：登记数据源时填写「连接密码」，后端用 `CHECKUP_SECRET_KEY` 派生的 Fernet 密钥加密后存入 `data_sources.config_json.secret_enc`；接口不会回传密文或明文。
2. **环境变量**：填写「凭证环境变量」，服务只保存变量名，运行时读取密码。

生产环境必须设置独立密钥：

```text
CHECKUP_SECRET_KEY=<至少 32 字节的随机字符串>
```

不要使用默认开发密钥。密钥变更后，历史密文无法解密，需要重新登记密码。

## 2. 临时文件清理

- 每次扫描成功、失败或重试结束后，都会清理 `data/tmp/{project_id}`；
- 清理结果写入审计 `scan.cleaned`，包含删除文件数和字节数；
- 文件/SFTP 预览不落原始样例，只保存脱敏预览与字段元数据；
- SFTP 读取使用流式读取，不默认落地原始文件。

如果后续连接器需要临时下载，统一放在 `data/tmp/{project_id}`，即可被清理逻辑覆盖。

## 3. 失败重试

- `POST /api/projects/{project_id}/scans/{scan_id}/retry`：失败/部分完成的扫描重跑；
- `POST /api/projects/{project_id}/reports/{report_id}/retry`：失败的 PDF/HTML 报告重新生成；
- 扫描重试产生新的扫描编号；报告重试产生新的报告编号，历史记录保留；
- 芋道「扫描与问题」「执行报告」页面均提供重试入口。

## 4. 本地日志与审计

- 运行日志：`data/logs/checkup.log`（5MB 轮转，保留 5 份）；
- 审计：`audit_events` 表；
- 查询接口：`GET /api/audit?entity_type=&entity_id=&limit=`；
- MCP：`list_audit_events`；
- 关键审计动作：`scan.started/completed/failed/cleaned`、`report.generating/generated/failed`、`delivery.created/confirmed`、`finding.status_changed`。

## 5. 离线与无遥测

- 服务不主动调用公网 API；
- MCP HTTP 默认只绑定 `127.0.0.1`；
- PDF 使用本机 Chromium/Playwright 渲染，不依赖在线转换服务；
- 报告与只读交付页不加载外部字体、脚本或图片；
- 未配置 OpenTelemetry exporter 时不会外发遥测；如需彻底关闭可在启动环境设置：

```text
OTEL_SDK_DISABLED=true
```

## 6. 部署检查

- [ ] 设置 `CHECKUP_SECRET_KEY`；
- [ ] 设置 `CHECKUP_PUBLIC_BASE_URL` 为院内可访问地址；
- [ ] `CHECKUP_DATA_DIR` 指向受控目录；
- [ ] 只开放 FastAPI 端口给院内网段；
- [ ] 定期备份 `data/checkup.db` 与 `data/reports`；
- [ ] 检查 `data/logs/checkup.log` 与 `/api/audit`；
- [ ] 确认 `data/tmp` 为空。
