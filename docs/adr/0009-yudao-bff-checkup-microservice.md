# 芋道做门户与 RBAC，体检域保持独立微服务

**体检包 v0** 需要一个带登录、角色、菜单、租户和审计的管理后台。我们决定复用芋道 `ruoyi-vue-pro` 的前端与 `yudao-server`，把体检域做成独立 FastAPI 服务：Vue 只调用 `/admin-api/checkup/**`，芋道控制器负责鉴权、租户透传、操作人透传和错误转换，FastAPI 继续持有项目、数据源、扫描、问题和报告。

这不是把体检业务搬进 Java，也不是直接上 `yudao-cloud`。当前芋道版本是单体版，v0 用 BFF 模式可以省掉 Nacos/Gateway 的部署成本，同时保住服务边界；以后迁移到 Cloud 时，只需把 `CheckupServiceClient` 换成 Gateway 路由，领域 API 不变。

代价是芋道与 FastAPI 之间多一跳，且需要维护一份 Java 代理模块。v0 的规模下，这一跳换来现成的 RBAC/租户/菜单，值得。ADR-0008 中关于 FastAPI + SQLite 的领域服务选型继续有效，但前端不再以 `web/` 静态页为主入口。

本地开发使用 Docker PostgreSQL 16 + Redis 7。芋道数据源从 MySQL 切到 PostgreSQL，并用 HikariCP 规避 Druid 在 PG 下的 PreparedStatement 缓存问题。
