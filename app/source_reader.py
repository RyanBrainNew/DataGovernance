from __future__ import annotations

import csv
import io
import itertools
import os
import posixpath
import re
import stat
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Iterable, Iterator, Sequence

import openpyxl
import paramiko
import xlrd

from app.crypto import decrypt_secret
from app.errors import AppError
from app.medical_catalog import detect_sensitivity, mask_value, suggest_asset


SUPPORTED_EXTENSIONS = {".csv", ".tsv", ".txt", ".xlsx", ".xlsm", ".xls"}
MAX_FILES = 200
MAX_FILE_BYTES = 50 * 1024 * 1024


def preview_source(
    source: dict,
    relative_path: str = "",
    sheet_name: str = "",
    limit: int = 20,
) -> dict:
    limit = max(1, min(int(limit), 20))
    if source["access_mode"] == "sftp":
        return _preview_sftp(source, relative_path.strip(), sheet_name.strip(), limit)
    return _preview_local(source, relative_path.strip(), sheet_name.strip(), limit)


def suggest_mapping(
    source: dict,
    relative_path: str = "",
    sheet_name: str = "",
) -> dict:
    preview = preview_source(source, relative_path, sheet_name, limit=20)
    return suggest_mapping_from_preview(preview, source["id"])


def suggest_mapping_from_preview(preview: dict, source_id: str) -> dict:
    if not preview["items"]:
        raise AppError(
            422,
            "SOURCE_PREVIEW_EMPTY",
            "没有可预览的数据文件，请检查路径、文件格式或 SFTP 配置",
            {"errors": preview["errors"]},
        )
    item = preview["items"][0]
    fields = []
    for field in item["fields"]:
        suggestion = {
            "name": field["name"],
            "data_type": field["data_type"],
            "sensitivity_level": field["sensitivity_level"],
            "mapping": None,
        }
        from app.medical_catalog import suggest_field

        fields.append(suggestion | {"mapping": suggest_field(field["name"])})
    return {
        "source_id": source_id,
        "relative_path": item["relative_path"],
        "sheet_name": item["sheet_name"],
        "technical_name": item["technical_name"],
        "asset_suggestion": suggest_asset(item["technical_name"], item["relative_path"]),
        "fields": fields,
    }


def read_source_table(
    source: dict,
    relative_path: str,
    sheet_name: str = "",
) -> dict:
    """读取资产原始行，仅供服务端规则引擎使用，不对外返回原始样例。"""
    if source["access_mode"] == "sftp":
        return _read_sftp_table(source, relative_path.strip(), sheet_name.strip())
    return _read_local_table(source, relative_path.strip(), sheet_name.strip())


def _preview_local(source: dict, relative_path: str, sheet_name: str, limit: int) -> dict:
    base = Path(source["path"]).expanduser()
    if source["source_type"] == "file":
        if not base.is_file():
            raise AppError(422, "SOURCE_PATH_NOT_FOUND", f"文件不存在：{base}")
        paths = [base]
        if relative_path and relative_path not in {base.name, str(base)}:
            raise AppError(422, "SOURCE_PATH_INVALID", "单文件数据源不能指定其他相对路径")
    else:
        if not base.is_dir():
            raise AppError(422, "SOURCE_PATH_NOT_FOUND", f"目录不存在：{base}")
        if relative_path:
            candidate = (base / relative_path).resolve()
            if not candidate.is_relative_to(base.resolve()):
                raise AppError(422, "SOURCE_PATH_INVALID", "相对路径不能跳出数据源目录")
            paths = [candidate]
        else:
            paths = sorted(
                path for path in base.rglob("*")
                if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS
            )[:MAX_FILES]

    items = []
    errors = []
    for path in paths:
        try:
            items.extend(_read_local_file(base, path, sheet_name, limit))
        except AppError as exc:
            errors.append({"file": _display_path(base, path), "message": exc.message})
        except Exception as exc:
            errors.append({"file": _display_path(base, path), "message": f"读取失败：{exc}"})
    return {"items": items, "errors": errors}


def _read_local_table(source: dict, relative_path: str, sheet_name: str) -> dict:
    base = Path(source["path"]).expanduser()
    if source["source_type"] == "file":
        path = base
    else:
        candidate = (base / relative_path).resolve()
        if not candidate.is_relative_to(base.resolve()):
            raise AppError(422, "SOURCE_PATH_INVALID", "相对路径不能跳出数据源目录")
        path = candidate
    if not path.is_file():
        raise AppError(422, "SOURCE_PATH_NOT_FOUND", f"文件不存在：{path}")
    if path.stat().st_size > MAX_FILE_BYTES:
        raise AppError(422, "SOURCE_FILE_TOO_LARGE", f"文件超过 {MAX_FILE_BYTES // 1024 // 1024}MB")
    data = path.read_bytes()
    return _read_bytes_table(data, relative_path or path.name, sheet_name)


def _read_sftp_table(source: dict, relative_path: str, sheet_name: str) -> dict:
    config = source.get("config") or {}
    remote_path = source["path"].rstrip("/")
    if source["source_type"] != "file":
        remote_path = posixpath.join(remote_path, relative_path)
    with _sftp_connection(config) as sftp:
        if not stat.S_ISREG(sftp.stat(remote_path).st_mode):
            raise AppError(422, "SOURCE_PATH_INVALID", f"SFTP 资产不是普通文件：{remote_path}")
        with sftp.open(remote_path, "rb") as handle:
            data = handle.read()
    return _read_bytes_table(data, relative_path or posixpath.basename(remote_path), sheet_name)


def _read_local_file(base: Path, path: Path, sheet_name: str, limit: int) -> list[dict]:
    if not path.exists() or not path.is_file():
        raise AppError(422, "SOURCE_PATH_NOT_FOUND", f"文件不存在：{path}")
    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise AppError(422, "SOURCE_FORMAT_UNSUPPORTED", f"不支持的文件格式：{path.suffix}")
    if path.stat().st_size > MAX_FILE_BYTES:
        raise AppError(422, "SOURCE_FILE_TOO_LARGE", f"文件超过 {MAX_FILE_BYTES // 1024 // 1024}MB：{path.name}")
    relative = path.relative_to(base).as_posix() if path != base else path.name
    data = path.read_bytes()
    return _read_bytes(data, relative, sheet_name, limit)


def _preview_sftp(source: dict, relative_path: str, sheet_name: str, limit: int) -> dict:
    config = source.get("config") or {}
    remote_path = source["path"].rstrip("/") or "/"
    with _sftp_connection(config) as sftp:
        try:
            base_stat = sftp.stat(remote_path)
        except OSError as exc:
            raise AppError(422, "SOURCE_PATH_NOT_FOUND", f"SFTP 路径不存在：{remote_path}") from exc

        if stat.S_ISDIR(base_stat.st_mode):
            if relative_path:
                candidates = [posixpath.join(remote_path, relative_path)]
            else:
                candidates = _sftp_files(sftp, remote_path)
        else:
            candidates = [remote_path]
            if relative_path and posixpath.basename(remote_path) != relative_path:
                raise AppError(422, "SOURCE_PATH_INVALID", "SFTP 单文件数据源不能指定其他相对路径")

        items = []
        errors = []
        for remote_file in candidates[:MAX_FILES]:
            display = posixpath.relpath(remote_file, remote_path) if stat.S_ISDIR(base_stat.st_mode) else posixpath.basename(remote_file)
            try:
                attr = sftp.stat(remote_file)
                if attr.st_size > MAX_FILE_BYTES:
                    raise AppError(422, "SOURCE_FILE_TOO_LARGE", f"文件超过 {MAX_FILE_BYTES // 1024 // 1024}MB：{display}")
                with sftp.open(remote_file, "rb") as handle:
                    data = handle.read()
                items.extend(_read_bytes(data, display, sheet_name, limit))
            except AppError as exc:
                errors.append({"file": display, "message": exc.message})
            except Exception as exc:
                errors.append({"file": display, "message": f"读取失败：{exc}"})
    return {"items": items, "errors": errors}


def _sftp_files(sftp: paramiko.SFTPClient, remote_dir: str, depth: int = 0) -> list[str]:
    files: list[str] = []
    for attr in sorted(sftp.listdir_attr(remote_dir), key=lambda item: item.filename):
        remote = posixpath.join(remote_dir, attr.filename)
        if stat.S_ISDIR(attr.st_mode):
            if depth < 2:
                files.extend(_sftp_files(sftp, remote, depth + 1))
            continue
        if Path(attr.filename).suffix.lower() in SUPPORTED_EXTENSIONS:
            files.append(remote)
    return files


@contextmanager
def _sftp_connection(config: dict) -> Iterator[paramiko.SFTPClient]:
    host = (config.get("sftp_host") or "").strip()
    username = (config.get("sftp_username") or "").strip()
    if not host or not username:
        raise AppError(422, "SFTP_CONFIG_INVALID", "SFTP 需要填写主机和用户名")
    credential_env = (config.get("credential_env") or "").strip()
    encrypted = (config.get("secret_enc") or "").strip()
    password = decrypt_secret(encrypted) if encrypted else (
        os.environ.get(credential_env) if credential_env else None
    )
    key_path = (config.get("private_key_path") or "").strip() or None
    if not password and not key_path:
        raise AppError(
            422,
            "SFTP_CREDENTIAL_MISSING",
            "SFTP 需要配置密码（加密保存）、凭证环境变量或私钥路径",
        )

    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(
            hostname=host,
            port=int(config.get("sftp_port") or 22),
            username=username,
            password=password,
            key_filename=key_path,
            timeout=8,
            banner_timeout=8,
            auth_timeout=8,
            look_for_keys=False,
            allow_agent=False,
        )
        sftp = client.open_sftp()
        try:
            yield sftp
        finally:
            sftp.close()
    except AppError:
        raise
    except Exception as exc:
        raise AppError(422, "SFTP_CONNECTION_FAILED", f"SFTP 连接失败：{exc}") from exc
    finally:
        client.close()


def _read_bytes(data: bytes, relative_path: str, sheet_name: str, limit: int) -> list[dict]:
    suffix = Path(relative_path).suffix.lower()
    if suffix in {".xlsx", ".xlsm", ".xls"}:
        return _read_excel(data, relative_path, sheet_name, limit)
    return [_read_csv(data, relative_path, limit)]


def _read_bytes_table(data: bytes, relative_path: str, sheet_name: str) -> dict:
    suffix = Path(relative_path).suffix.lower()
    if suffix in {".xlsx", ".xlsm", ".xls"}:
        return _read_excel_table(data, relative_path, sheet_name)
    return _read_csv_table(data, relative_path)


def _read_csv_table(data: bytes, relative_path: str) -> dict:
    text, _ = _decode_bytes(data)
    delimiter = _detect_delimiter(text)
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    iterator = iter(reader)
    try:
        first = _row_values(next(iterator))
    except StopIteration as exc:
        raise AppError(422, "SOURCE_FILE_EMPTY", f"文件为空：{relative_path}") from exc
    if _looks_like_data_row(first):
        headers = [f"column_{index + 1}" for index in range(len(first))]
        data_rows = itertools.chain([first], iterator)
    else:
        headers = _normalize_headers(first)
        data_rows = iterator
    rows = []
    for row in data_rows:
        values = _row_values(row)
        values = values[:len(headers)] + [""] * max(0, len(headers) - len(values))
        rows.append(dict(zip(headers, values)))
    return {"fields": headers, "rows": rows}


def _read_excel_table(data: bytes, relative_path: str, sheet_name: str) -> dict:
    suffix = Path(relative_path).suffix.lower()
    sheet_count = 0
    if suffix == ".xls":
        workbook = xlrd.open_workbook(file_contents=data)
        sheet_count = len(workbook.sheet_names())
        name = sheet_name or workbook.sheet_names()[0]
        if name not in workbook.sheet_names():
            raise AppError(422, "SOURCE_SHEET_NOT_FOUND", f"Excel 中找不到工作表：{name}")
        sheet = workbook.sheet_by_name(name)
        rows = (sheet.row_values(index) for index in range(sheet.nrows))
    else:
        workbook = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        try:
            sheet_count = len(workbook.sheetnames)
            name = sheet_name or workbook.sheetnames[0]
            if name not in workbook.sheetnames:
                raise AppError(422, "SOURCE_SHEET_NOT_FOUND", f"Excel 中找不到工作表：{name}")
            rows = workbook[name].iter_rows(values_only=True)
            return _build_table_from_rows(rows, relative_path)
        finally:
            workbook.close()
    return _build_table_from_rows(rows, relative_path)


def _build_table_from_rows(rows: Iterable[Sequence], relative_path: str) -> dict:
    iterator = iter(rows)
    try:
        first = _row_values(next(iterator))
    except StopIteration as exc:
        raise AppError(422, "SOURCE_FILE_EMPTY", f"文件为空：{relative_path}") from exc
    if _looks_like_data_row(first):
        headers = [f"column_{index + 1}" for index in range(len(first))]
        data_rows = itertools.chain([first], iterator)
    else:
        headers = _normalize_headers(first)
        data_rows = iterator
    result = []
    for row in data_rows:
        values = _row_values(row)
        values = values[:len(headers)] + [""] * max(0, len(headers) - len(values))
        result.append(dict(zip(headers, values)))
    return {"fields": headers, "rows": result}


def _read_csv(data: bytes, relative_path: str, limit: int) -> dict:
    text, encoding = _decode_bytes(data)
    delimiter = _detect_delimiter(text)
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    technical_name = _technical_name(relative_path)
    return _build_preview(
        reader,
        relative_path=relative_path,
        sheet_name="",
        encoding=encoding,
        delimiter=delimiter,
        technical_name=technical_name,
        limit=limit,
    )


def _read_excel(data: bytes, relative_path: str, sheet_name: str, limit: int) -> list[dict]:
    suffix = Path(relative_path).suffix.lower()
    if suffix == ".xls":
        workbook = xlrd.open_workbook(file_contents=data)
        sheet_names = workbook.sheet_names()
        if sheet_name and sheet_name not in sheet_names:
            raise AppError(422, "SOURCE_SHEET_NOT_FOUND", f"Excel 中找不到工作表：{sheet_name}")
        selected = [sheet_name] if sheet_name else sheet_names
        items = []
        for name in selected:
            sheet = workbook.sheet_by_name(name)
            rows = (sheet.row_values(index) for index in range(sheet.nrows))
            items.append(
                _build_preview(
                    rows,
                    relative_path=relative_path,
                    sheet_name=name,
                    encoding="excel",
                    delimiter="",
                    technical_name=_technical_name(relative_path, name, len(sheet_names)),
                    limit=limit,
                )
            )
        return items

    workbook = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    try:
        sheet_names = workbook.sheetnames
        if sheet_name and sheet_name not in sheet_names:
            raise AppError(422, "SOURCE_SHEET_NOT_FOUND", f"Excel 中找不到工作表：{sheet_name}")
        selected = [sheet_name] if sheet_name else sheet_names
        items = []
        for name in selected:
            sheet = workbook[name]
            rows = sheet.iter_rows(values_only=True)
            items.append(
                _build_preview(
                    rows,
                    relative_path=relative_path,
                    sheet_name=name,
                    encoding="excel",
                    delimiter="",
                    technical_name=_technical_name(relative_path, name, len(sheet_names)),
                    limit=limit,
                )
            )
        return items
    finally:
        workbook.close()


def _build_preview(
    rows: Iterable[Sequence],
    *,
    relative_path: str,
    sheet_name: str,
    encoding: str,
    delimiter: str,
    technical_name: str,
    limit: int,
) -> dict:
    iterator = iter(rows)
    try:
        first = _row_values(next(iterator))
    except StopIteration as exc:
        raise AppError(422, "SOURCE_FILE_EMPTY", f"文件为空：{relative_path}") from exc

    header_detected = not _looks_like_data_row(first)
    if header_detected:
        headers = _normalize_headers(first)
        data_iterator: Iterator[Sequence] = iterator
    else:
        headers = [f"column_{index + 1}" for index in range(len(first))]
        data_iterator = itertools.chain([first], iterator)

    if not headers:
        raise AppError(422, "SOURCE_HEADER_MISSING", f"文件没有可用表头：{relative_path}")

    warnings: list[str] = []
    raw_preview: list[list[str]] = []
    row_count = 0
    for row in data_iterator:
        values = _row_values(row)
        if len(values) != len(headers):
            if not warnings:
                warnings.append(
                    f"第 {row_count + 1} 行列数为 {len(values)}，表头为 {len(headers)}；已按表头对齐"
                )
        values = values[:len(headers)] + [""] * max(0, len(headers) - len(values))
        row_count += 1
        if len(raw_preview) < limit:
            raw_preview.append(values)

    fields = _infer_fields(headers, raw_preview)
    masked_rows = []
    for values in raw_preview:
        masked_rows.append(
            {
                field["name"]: mask_value(value, field["sensitivity_level"])
                for field, value in zip(fields, values)
            }
        )

    return {
        "relative_path": relative_path,
        "sheet_name": sheet_name,
        "display_name": f"{relative_path} / {sheet_name}" if sheet_name else relative_path,
        "technical_name": technical_name,
        "encoding": encoding,
        "delimiter": delimiter,
        "header_detected": header_detected,
        "row_count": row_count,
        "field_count": len(fields),
        "fields": fields,
        "rows": masked_rows,
        "warnings": warnings,
    }


def _infer_fields(headers: list[str], rows: list[list[str]]) -> list[dict]:
    fields = []
    for index, name in enumerate(headers):
        values = [row[index] for row in rows if index < len(row)]
        nonempty = [value.strip() for value in values if value and value.strip()]
        sensitivity = detect_sensitivity(name)
        fields.append(
            {
                "name": name,
                "business_name": "",
                "data_type": _infer_type(nonempty, name),
                "nullable": len(nonempty) < len(values),
                "null_rate": round((len(values) - len(nonempty)) / len(values), 4) if values else 0,
                "sensitivity_level": sensitivity,
                "sample_masked": mask_value(nonempty[0], sensitivity) if nonempty else "",
            }
        )
    return fields


def _infer_type(values: list[str], name: str) -> str:
    if not values:
        return "text"
    lowered = [value.lower() for value in values]
    if all(value in {"true", "false", "是", "否", "y", "n", "1", "0"} for value in lowered):
        return "boolean"
    if all(re.fullmatch(r"-?\d+", value) for value in values):
        if any(value.startswith("0") and len(value) > 1 for value in values):
            return "text"
        lowered_name = name.lower()
        identifier_tokens = (
            "id", "code", "phone", "mobile", "tel", "card", "patient", "visit",
            "empi", "settlement", "report", "followup", "surgery", "order", "no",
        )
        if len(name) > 12 or any(token in lowered_name for token in identifier_tokens):
            return "text"
        return "integer"
    if all(re.fullmatch(r"-?\d+(\.\d+)?", value) for value in values):
        return "decimal"
    if all(_is_date(value) for value in values):
        return "date"
    if all(_is_datetime(value) for value in values):
        return "datetime"
    return "text"


def _is_date(value: str) -> bool:
    return bool(
        re.fullmatch(r"\d{4}[-/]\d{1,2}[-/]\d{1,2}", value)
        or re.fullmatch(r"\d{8}", value)
        or re.fullmatch(r"\d{4}年\d{1,2}月\d{1,2}日", value)
    )


def _is_datetime(value: str) -> bool:
    return bool(
        re.fullmatch(r"\d{4}[-/]\d{1,2}[-/]\d{1,2}[ T]\d{1,2}:\d{2}(:\d{2})?", value)
    )


def _decode_bytes(data: bytes) -> tuple[str, str]:
    if data.startswith(b"\xef\xbb\xbf"):
        return data.decode("utf-8-sig"), "utf-8-sig"
    for encoding in ("utf-8", "gb18030"):
        try:
            return data.decode(encoding), encoding
        except UnicodeDecodeError:
            continue
    raise AppError(422, "SOURCE_ENCODING_UNSUPPORTED", "无法识别文件编码，请导出为 UTF-8 或 GBK")


def _detect_delimiter(text: str) -> str:
    sample = text[:8192]
    try:
        return csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
    except csv.Error:
        counts = {delimiter: sample.count(delimiter) for delimiter in ",;\t|"}
        return max(counts, key=counts.get) if max(counts.values()) else ","


def _normalize_headers(row: Sequence) -> list[str]:
    headers = []
    seen: dict[str, int] = {}
    for index, value in enumerate(_row_values(row)):
        name = str(value).strip().lstrip("\ufeff") or f"column_{index + 1}"
        base = name
        count = seen.get(base, 0) + 1
        seen[base] = count
        headers.append(base if count == 1 else f"{base}_{count}")
    return headers


def _row_values(row: Sequence) -> list[str]:
    values = []
    for value in row:
        if value is None:
            values.append("")
        elif isinstance(value, datetime):
            values.append(value.isoformat(sep=" ", timespec="seconds"))
        elif isinstance(value, date):
            values.append(value.isoformat())
        elif isinstance(value, float) and value.is_integer():
            values.append(str(int(value)))
        else:
            values.append(str(value).strip())
    return values


def _looks_like_data_row(row: Sequence) -> bool:
    values = [str(value).strip() for value in row if value is not None and str(value).strip()]
    if not values:
        return False
    return all(_is_date(value) or _is_datetime(value) or re.fullmatch(r"-?\d+(\.\d+)?", value) for value in values)


def _technical_name(relative_path: str, sheet_name: str = "", sheet_count: int = 1) -> str:
    stem = Path(relative_path).stem
    name = re.sub(r"[^\w\u4e00-\u9fff]+", "_", stem).strip("_") or "asset"
    if sheet_name and sheet_count > 1:
        suffix = re.sub(r"[^\w\u4e00-\u9fff]+", "_", sheet_name).strip("_") or "sheet"
        name = f"{name}__{suffix}"
    return name


def _display_path(base: Path, path: Path) -> str:
    try:
        return path.relative_to(base).as_posix() if path != base else path.name
    except ValueError:
        return str(path)
