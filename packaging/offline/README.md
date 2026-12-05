# 澄源体检 · 单机离线交付包

## 1. 内容

```text
checkup-offline-v0.1/
  app/                 FastAPI 体检微服务
  web/                 独立工作区 + 客户只读页
  prototype/           产品原型
  sample-data/         合成医院数据（12 张表 + 五系统仿真包）
  docs/                产品/规则/交付文档
  wheelhouse/          离线 Python 依赖
  start.ps1            Windows 启动
  start.sh             Linux 启动
  acceptance.py        A0–A8 验收脚本
  acceptance.ps1       Windows 验收入口
```

## 2. 前置条件

- Python 3.12 / 3.13 / 3.14（安装时勾选 Add to PATH，交付包已内置对应 Windows 轮子）；
- PDF 导出需要本机 Edge/Chrome/Chromium 之一；
- 不需要公网；不需要 Docker；不需要数据库。

If no browser is found, HTML 报告仍可生成，PDF 会返回可读错误；设置 `CHECKUP_CHROME_PATH` 指向浏览器可执行文件即可。

## 3. Windows 启动

```powershell
.\start.ps1
```

自定义端口：

```powershell
.\start.ps1 -Port 8010
```

打开：

- 工作区：`http://127.0.0.1:8000`
- API 文档：`http://127.0.0.1:8000/api/docs`

首次启动会在 `data/` 下生成：

- `checkup.db`：项目/资产/扫描/报告；
- `.secret_key`：连接凭据加密密钥；
- `logs/checkup.log`：本地日志；
- `reports/`：报告 HTML/PDF。

## 4. Linux 启动

```bash
chmod +x start.sh
./start.sh
```

## 5. 离线依赖

交付包已包含 Windows `win_amd64` wheelhouse（cp312/cp313/cp314）。若目标机器是 Linux，请在**同架构 Linux 联网机器**运行：

```bash
./build_wheelhouse.sh
```

然后把生成的 `wheelhouse/` 放回交付包。Windows 重新构建：

```powershell
.\build_wheelhouse.ps1
```

## 6. 一键验收

Windows：

```powershell
.\acceptance.ps1
```

或直接：

```powershell
.\.venv\Scripts\python.exe acceptance.py
```

验收覆盖：

- A0 五系统仿真包：五个系统目录、字段字典、勘察表、SQLite、GBK/BOM 文件接入；
- A1 合成 SQLite：12 张表、扫描完成；
- A2 合成 CSV：12 个资产、同样扫描；
- A3 预置问题命中 ≥8 类，12 条 HDR 规则全部命中，问题要素完整、无原始 PHI；
- A4 3 页报告 + 附录 PDF；
- A5 问题确认与状态历史；
- A6 客户只读页内容一致、无原始数据、确认记录；
- A7 临时文件清理、审计、本地日志。
- A8 AI 接入：对话生成真实预览、确认前无资产、确认后写入 12 个资产、工具轨迹完整。

结果写入 `dist/acceptance-report.json`。

## 7. 常用环境变量

| 变量 | 说明 |
| --- | --- |
| `CHECKUP_SECRET_KEY` | 凭据加密密钥；启动脚本会自动生成并保存在 `data/.secret_key` |
| `CHECKUP_PUBLIC_BASE_URL` | 客户只读链接的对外地址 |
| `CHECKUP_CHROME_PATH` | Edge/Chrome/Chromium 路径 |
| `CHECKUP_DATA_DIR` | 数据目录，默认 `data/` |
| `CHECKUP_INTERNAL_TOKEN` | 内部服务令牌；单机独立使用可留空 |

## 8. 交付检查

- [ ] `start.ps1` / `start.sh` 可启动；
- [ ] `acceptance.ps1` 全部 PASS；
- [ ] `data/tmp` 为空；
- [ ] `data/logs/checkup.log` 有扫描/报告日志；
- [ ] `data/reports` 有 HTML/PDF；
- [ ] 客户只读链接使用 `CHECKUP_PUBLIC_BASE_URL` 可打开。
