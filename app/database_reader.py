from __future__ import annotations

import os
import re
import sqlite3
import time
from decimal import Decimal
from pathlib import Path
from typing import Any

import pg8000
import pymysql

from app.errors import AppError
from app.crypto import decrypt_secret
from app.medical_catalog import detect_sensitivity, mask_value, suggest_asset


MAX_TABLES = 200
MAX_SCAN_ROWS = 50_000
SAFE_IDENTIFIER = re.compile(r"^[A-Za-z_\u4e00-\u9fff][A-Za-z0-9_\u4e00-\u9fff.$]*$")


def test_connection(source: dict) -> dict:
    started = time.perf_counter()
    conn = None
    try:
        conn, db_type = _connect(source)
        version = _version(conn, db_type)
        tables = _list_tables(conn, db_type)
        return {
            "ok": True,
            "db_type": db_type,
            "version": version,
            "latency_ms": int((time.perf_counter() - started) * 1000),
            "table_count": len(tables),
            "read_only": True,
            "message": "连接成功，已启用只读会话",
        }
    except AppError:
        raise
    except Exception as exc:
        raise AppError(
            422,
            "DATABASE_CONNECTION_FAILED",
            f"数据库连接失败：{_safe_error(exc)}",
        ) from exc
    finally:
        if conn is not None:
            conn.close()


def preview_database(
    source: dict,
    relative_path: str = "",
    sheet_name: str = "",
    limit: int = 20,
) -> dict:
    limit = max(1, min(int(limit), 20))
    conn = None
    try:
        conn, db_type = _connect(source)
        tables = _list_tables(conn, db_type)
        names = [table["name"] for table in tables]
        if relative_path:
            if relative_path not in names:
                raise AppError(422, "SOURCE_PATH_NOT_FOUND", f"数据库表不存在：{relative_path}")
            selected = [table for table in tables if table["name"] == relative_path]
        else:
            selected = tables[:MAX_TABLES]

        items = []
        errors = []
        for table in selected:
            try:
                items.append(_table_preview(conn, db_type, table, limit if relative_path else 3))
            except Exception as exc:
                errors.append({"file": table["name"], "message": _safe_error(exc)})
        return {"items": items, "errors": errors}
    except AppError:
        raise
    except Exception as exc:
        raise AppError(
            422,
            "DATABASE_READ_FAILED",
            f"读取数据库元数据失败：{_safe_error(exc)}",
        ) from exc
    finally:
        if conn is not None:
            conn.close()


def read_database_table(source: dict, table: str) -> dict:
    conn = None
    try:
        conn, db_type = _connect(source)
        if not SAFE_IDENTIFIER.fullmatch(table):
            raise AppError(422, "DATABASE_TABLE_INVALID", f"非法表名：{table}")
        columns = _columns(conn, db_type, table)
        rows = _fetch(
            conn,
            f"SELECT * FROM {_quote(table, db_type)} LIMIT {MAX_SCAN_ROWS}",
        )
        return {
            "fields": [column["name"] for column in columns],
            "rows": [_normalize_row(row) for row in rows],
        }
    except AppError:
        raise
    except Exception as exc:
        raise AppError(422, "DATABASE_READ_FAILED", f"读取数据表失败：{_safe_error(exc)}") from exc
    finally:
        if conn is not None:
            conn.close()


def _connect(source: dict):
    config = source.get("config") or {}
    db_type = config.get("db_type")
    if db_type == "sqlite":
        path = Path(source["path"]).expanduser()
        if not path.is_file():
            raise AppError(422, "SOURCE_PATH_NOT_FOUND", f"SQLite 文件不存在：{path}")
        conn = sqlite3.connect(str(path), timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA query_only = ON")
        return conn, "sqlite"

    password = _credential(config)
    if db_type == "mysql":
        conn = pymysql.connect(
            host=config.get("db_host"),
            port=int(config.get("db_port") or 3306),
            user=config.get("db_username"),
            password=password,
            database=config.get("db_name"),
            charset="utf8mb4",
            cursorclass=pymysql.cursors.DictCursor,
            connect_timeout=8,
            read_timeout=30,
            write_timeout=30,
        )
        try:
            conn.cursor().execute("SET SESSION TRANSACTION READ ONLY")
        except Exception:
            pass
        return conn, "mysql"
    if db_type == "postgresql":
        conn = pg8000.connect(
            user=config.get("db_username"),
            password=password,
            host=config.get("db_host"),
            port=int(config.get("db_port") or 5432),
            database=config.get("db_name"),
            timeout=8,
        )
        try:
            conn.cursor().execute("SET SESSION CHARACTERISTICS AS TRANSACTION READ ONLY")
        except Exception:
            pass
        return conn, "postgresql"
    raise AppError(422, "DATABASE_TYPE_INVALID", "数据库类型必须是 sqlite、mysql 或 postgresql")


def _credential(config: dict) -> str:
    encrypted = (config.get("secret_enc") or "").strip()
    if encrypted:
        return decrypt_secret(encrypted)
    env_name = (config.get("credential_env") or "").strip()
    if not env_name:
        return ""
    value = os.environ.get(env_name)
    if value is None:
        raise AppError(
            422,
            "DATABASE_CREDENTIAL_MISSING",
            f"数据库凭证环境变量未设置：{env_name}",
        )
    return value


def _version(conn, db_type: str) -> str:
    if db_type == "sqlite":
        return f"SQLite {conn.execute('SELECT sqlite_version()').fetchone()[0]}"
    if db_type == "mysql":
        rows = _fetch(conn, "SELECT VERSION() AS version")
        return f"MySQL {rows[0]['version']}"
    rows = _fetch(conn, "SELECT version() AS version")
    return str(rows[0]["version"]).split(" on ")[0]


def _list_tables(conn, db_type: str) -> list[dict]:
    if db_type == "sqlite":
        rows = _fetch(
            conn,
            "SELECT name, type FROM sqlite_master "
            "WHERE type IN ('table','view') AND name NOT LIKE 'sqlite_%' ORDER BY name",
        )
        return [{"name": row["name"], "type": row["type"]} for row in rows]
    if db_type == "mysql":
        rows = _fetch(
            conn,
            "SELECT table_name AS name, table_type AS type FROM information_schema.tables "
            "WHERE table_schema = DATABASE() AND table_type IN ('BASE TABLE','VIEW') "
            "ORDER BY table_name",
        )
        return [{"name": row["name"], "type": row["type"]} for row in rows]
    rows = _fetch(
        conn,
        "SELECT table_name AS name, table_type AS type FROM information_schema.tables "
        "WHERE table_schema = 'public' AND table_type IN ('BASE TABLE','VIEW') "
        "ORDER BY table_name",
    )
    return [{"name": row["name"], "type": row["type"]} for row in rows]


def _columns(conn, db_type: str, table: str) -> list[dict]:
    if db_type == "sqlite":
        rows = _fetch(conn, f"PRAGMA table_info({_quote(table, db_type)})")
        return [
            {
                "name": row["name"],
                "data_type": _sqlite_type(row["type"]),
                "nullable": not bool(row["notnull"]),
            }
            for row in rows
        ]
    if db_type == "mysql":
        rows = _fetch(
            conn,
            "SELECT column_name AS name, data_type AS data_type, is_nullable AS is_nullable "
            "FROM information_schema.columns WHERE table_schema = DATABASE() "
            f"AND table_name = '{table.replace(chr(39), chr(39) * 2)}' ORDER BY ordinal_position",
        )
    else:
        rows = _fetch(
            conn,
            "SELECT column_name AS name, data_type AS data_type, is_nullable AS is_nullable "
            "FROM information_schema.columns WHERE table_schema = 'public' "
            f"AND table_name = '{table.replace(chr(39), chr(39) * 2)}' ORDER BY ordinal_position",
        )
    return [
        {
            "name": row["name"],
            "data_type": _database_type(row["data_type"]),
            "nullable": str(row["is_nullable"]).upper() == "YES",
        }
        for row in rows
    ]


def _table_preview(conn, db_type: str, table: dict, limit: int) -> dict:
    name = table["name"]
    if not SAFE_IDENTIFIER.fullmatch(name):
        raise AppError(422, "DATABASE_TABLE_INVALID", f"非法表名：{name}")
    columns = _columns(conn, db_type, name)
    count = _fetch(conn, f"SELECT COUNT(*) AS n FROM {_quote(name, db_type)}")[0]["n"]
    rows = _fetch(conn, f"SELECT * FROM {_quote(name, db_type)} LIMIT {limit}")
    normalized = [_normalize_row(row) for row in rows]
    fields = []
    for column in columns:
        sensitivity = detect_sensitivity(column["name"])
        sample = next(
            (row.get(column["name"]) for row in normalized if str(row.get(column["name"], "")).strip()),
            "",
        )
        fields.append(
            {
                "name": column["name"],
                "business_name": "",
                "data_type": column["data_type"],
                "nullable": column["nullable"],
                "null_rate": 0,
                "sensitivity_level": sensitivity,
                "sample_masked": mask_value(sample, sensitivity),
            }
        )
    masked_rows = [
        {
            field["name"]: mask_value(row.get(field["name"]), field["sensitivity_level"])
            for field in fields
        }
        for row in normalized
    ]
    hint = suggest_asset(name)
    return {
        "relative_path": name,
        "sheet_name": "",
        "display_name": name,
        "technical_name": name,
        "encoding": "database",
        "delimiter": "",
        "header_detected": True,
        "row_count": count,
        "field_count": len(fields),
        "fields": fields,
        "rows": masked_rows,
        "warnings": [],
        "asset_suggestion": hint,
    }


def _fetch(conn, sql: str) -> list[dict]:
    cursor = conn.cursor()
    try:
        cursor.execute(sql)
        rows = cursor.fetchall()
        if not rows:
            return []
        if isinstance(rows[0], dict):
            return list(rows)
        columns = [description[0] for description in cursor.description]
        return [dict(zip(columns, row)) for row in rows]
    finally:
        cursor.close()


def _quote(identifier: str, db_type: str) -> str:
    if not SAFE_IDENTIFIER.fullmatch(identifier):
        raise AppError(422, "DATABASE_TABLE_INVALID", f"非法标识符：{identifier}")
    if db_type == "postgresql":
        return '"' + identifier.replace('"', '""') + '"'
    return "`" + identifier.replace("`", "``") + "`"


def _normalize_row(row: dict) -> dict[str, Any]:
    return {
        key: (
            value.isoformat(sep=" ", timespec="seconds")
            if hasattr(value, "isoformat") and not isinstance(value, (str, bytes))
            else str(value) if isinstance(value, Decimal)
            else value
        )
        for key, value in row.items()
    }


def _sqlite_type(value: str) -> str:
    text = (value or "").lower()
    if "int" in text:
        return "integer"
    if any(token in text for token in ("real", "floa", "doub", "numeric", "decimal")):
        return "decimal"
    if "date" in text or "time" in text:
        return "datetime"
    return "text"


def _database_type(value: str) -> str:
    text = (value or "").lower()
    if "int" in text:
        return "integer"
    if any(token in text for token in ("numeric", "decimal", "real", "double", "float")):
        return "decimal"
    if "timestamp" in text:
        return "datetime"
    if text == "date":
        return "date"
    return "text"


def _safe_error(exc: Exception) -> str:
    message = str(exc).replace("\n", " ").strip()
    return message[:300] or type(exc).__name__
