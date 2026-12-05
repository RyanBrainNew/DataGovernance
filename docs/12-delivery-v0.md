# 客户只读交付 v0

## 1. 目标

让医院在没有芋道账号的情况下，也能通过一个只读链接查看报告、下载 PDF 并确认收到：

- 客户只读页与内部报告内容一致；
- 客户不能编辑项目、配置数据源或查看原始数据；
- 记录确认人、职务、确认时间和备注；
- 确认后报告保持只读，不能重复确认；
- 创建和确认动作写入审计；
- 无账号场景可用本地只读页面/PDF。

## 2. 使用流程

1. 内部人员在芋道「执行报告」页生成报告；
2. 点击「客户交付」，系统创建交付链接；
3. 把链接发给医院确认人；
4. 医院打开链接查看报告，填写姓名/职务并确认；
5. 内部可再次打开交付弹窗查看确认状态。

客户链接形如：

```text
http://<fastapi-host>:8000/read/<token>
```

## 3. 接口

内部（需要内部服务令牌）：

```http
POST /api/projects/{project_id}/reports/{report_id}/delivery
GET  /api/projects/{project_id}/reports/{report_id}/delivery
```

客户（凭 token，不需要内部令牌）：

```http
GET  /api/delivery/{token}
GET  /api/delivery/{token}/html
GET  /api/delivery/{token}/pdf
POST /api/delivery/{token}/confirm
```

只读页面：

```http
GET /read/{token}
```

## 4. 安全边界

- token 由 `secrets.token_urlsafe(32)` 生成，一个报告一个交付记录；
- 客户接口只返回医院、项目周期、报告摘要和交付状态，不返回 Findings、证据或原始数据；
- 报告 HTML/PDF 与内部报告是同一份文件，保证内容一致；
- 交付页不提供任何编辑、配置、数据源或问题处理入口；
- 重复确认返回 `409 DELIVERY_ALREADY_CONFIRMED`；
- 无效 token 返回可读的「交付链接无效或已失效」。

## 5. 审计

写入 `audit_events`：

- `delivery.created`：创建交付链接；
- `delivery.confirmed`：记录确认人、职务、备注和时间。

## 6. 部署配置

客户链接必须指向 FastAPI，而不是芋道前端。默认：

```text
CHECKUP_PUBLIC_BASE_URL=http://127.0.0.1:8000
```

部署到院内服务器时改为实际地址，例如：

```text
CHECKUP_PUBLIC_BASE_URL=http://10.0.0.20:8000
```

只读页和 PDF 不依赖公网资源，可在内网离线使用。
