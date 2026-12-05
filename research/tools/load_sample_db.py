"""把 sample-data/csv 灌入 PostgreSQL/MySQL，用于数据库连接器联调。

用法（默认本机 checkup 开发库）：
    .venv\\Scripts\\python.exe research\\tools\\load_sample_db.py --db postgresql
    .venv\\Scripts\\python.exe research\\tools\\load_sample_db.py --db mysql

仅用于本地合成数据，不要指向真实医院库。
"""

from __future__ import annotations

import argparse
import csv
import os
from pathlib import Path

import pg8000
import pymysql


ROOT = Path(__file__).resolve().parents[2]
CSV_DIR = ROOT / "sample-data" / "csv"


def quote(name: str, db: str) -> str:
    mark = '"' if db == "postgresql" else "`"
    return f"{mark}{name.replace(mark, mark + mark)}{mark}"


def connect(db: str):
    if db == "postgresql":
        return pg8000.connect(
            host=os.environ.get("PGHOST", "127.0.0.1"),
            port=int(os.environ.get("PGPORT", "5432")),
            user=os.environ.get("PGUSER", "yudao"),
            password=os.environ.get("PGPASSWORD", "yudao123"),
            database=os.environ.get("PGDATABASE", "checkup_demo"),
        )
    return pymysql.connect(
        host=os.environ.get("MYSQL_HOST", "127.0.0.1"),
        port=int(os.environ.get("MYSQL_PORT", "3307")),
        user=os.environ.get("MYSQL_USER", "root"),
        password=os.environ.get("MYSQL_PASSWORD", "test123"),
        database=os.environ.get("MYSQL_DATABASE", "checkup"),
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
    )


def load(db: str) -> None:
    conn = connect(db)
    cursor = conn.cursor()
    try:
        for path in sorted(CSV_DIR.glob("*.csv")):
            with path.open("r", encoding="utf-8-sig", newline="") as handle:
                reader = csv.reader(handle)
                header = next(reader)
                rows = [row for row in reader if row]
            table = path.stem
            cursor.execute(f"DROP TABLE IF EXISTS {quote(table, db)}")
            columns = ", ".join(f"{quote(name, db)} TEXT" for name in header)
            cursor.execute(f"CREATE TABLE {quote(table, db)} ({columns})")
            if rows:
                placeholders = ", ".join(["%s"] * len(header))
                cursor.executemany(
                    f"INSERT INTO {quote(table, db)} VALUES ({placeholders})",
                    rows,
                )
            print(f"{table}: {len(rows)} rows")
        conn.commit()
    finally:
        cursor.close()
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", choices=["postgresql", "mysql"], required=True)
    args = parser.parse_args()
    load(args.db)


if __name__ == "__main__":
    main()
