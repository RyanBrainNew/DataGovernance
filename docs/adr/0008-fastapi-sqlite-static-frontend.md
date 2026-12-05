# v0 采用 FastAPI + SQLite + 原生静态前端

> 注：前端入口已被 ADR-0009 取代（改为芋道管理后台）；FastAPI + SQLite 的体检域选型继续有效。

**体检包 v0** 需要在医院侧或隔离环境单机运行，交付团队要能快速迭代、离线安装、少依赖。我们决定后端用 Python/FastAPI 单体进程，持久化用单文件 SQLite（标准库 `sqlite3`，SQL 迁移放在 `app/migrations/`），前端复用 `prototype/assets` 的设计系统，用原生 HTML/CSS/JS 直接调用同源 `/api`，不引入 Node 构建链、ORM 或前端框架。

这样做的代价是：并发上限受 SQLite 约束，前端状态管理要靠约定而不是框架。v0 是单机、少量内部用户的交付工具，这些代价可以接受；等连接器扫描需要后台任务或多人并发时，再在 ADR 里重新评估任务队列和数据库。
