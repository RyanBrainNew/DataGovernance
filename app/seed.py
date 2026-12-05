"""写入三条演示项目，方便首次打开工作区时查看效果。

幂等：数据库里已有项目时直接退出，不覆盖真实数据。
"""

from __future__ import annotations

from app.config import db_path
from app.db import Database
from app.repository import ProjectRepository
from app.schemas import ProjectCreate


DEMO_PROJECTS = (
    (
        {
            "hospital_name": "鲁中医科大学附属医院",
            "hospital_level": "三级甲等",
            "owner": "王工",
            "start_date": "2026-12-08",
            "end_date": "2026-12-19",
            "data_mode": "mixed",
            "systems": ["HIS", "EMR", "LIS", "HDR", "PACS"],
            "table_budget": 80,
            "notes": "演示项目：PACS 审批可能超期，先做 HIS/EMR/LIS/病案。",
        },
        "draft",
    ),
    (
        {
            "hospital_name": "平阴县人民医院",
            "hospital_level": "二级甲等",
            "owner": "李工",
            "start_date": "2026-12-01",
            "end_date": "2026-12-12",
            "data_mode": "file",
            "systems": ["HIS", "EMR", "LIS", "HDR", "YB"],
            "table_budget": 60,
            "notes": "演示项目：医院只提供脱敏 CSV，走文件接入。",
        },
        "active",
    ),
    (
        {
            "hospital_name": "商河县人民医院",
            "hospital_level": "二级乙等",
            "owner": "张工",
            "start_date": "2026-11-10",
            "end_date": "2026-11-21",
            "data_mode": "database",
            "systems": ["HIS", "EMR", "LIS", "HDR"],
            "table_budget": 55,
            "notes": "演示项目：上一轮体检已交付，报告归档。",
        },
        "archived",
    ),
)


def main() -> None:
    database = Database(db_path())
    database.migrate()
    repository = ProjectRepository(database)
    _, total, _ = repository.list(limit=1)
    if total:
        print(f"数据库中已有 {total} 个项目，跳过演示数据写入。")
        return
    for payload, target in DEMO_PROJECTS:
        project = repository.create(ProjectCreate.model_validate(payload), "演示数据")
        if target == "active":
            repository.activate(project["id"], "演示数据", True)
        elif target == "archived":
            repository.archive(project["id"], "演示数据")
        print(f"已创建 {project['id']} · {project['hospital_name']} · {target}")


if __name__ == "__main__":
    main()
