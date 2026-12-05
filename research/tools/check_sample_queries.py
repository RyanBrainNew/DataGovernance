import sqlite3
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2] / "sample-data"


def main():
    conn = sqlite3.connect(ROOT / "hospital_demo.db")
    sql = (ROOT / "validation_queries.sql").read_text(encoding="utf-8")
    lines = [line for line in sql.splitlines() if not line.strip().startswith("--")]
    statements = [statement.strip() for statement in "\n".join(lines).split(";") if statement.strip()]
    for index, statement in enumerate(statements, start=1):
        try:
            rows = conn.execute(statement).fetchall()
            print(index, "rows", len(rows), rows[:2])
        except Exception as exc:
            print(index, "ERROR", exc)
            print(statement[:200])
    conn.close()


if __name__ == "__main__":
    main()
