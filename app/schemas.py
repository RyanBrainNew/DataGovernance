from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.catalog import DATA_MODE_LABELS, HOSPITAL_LEVELS, SYSTEM_BY_CODE


FIELD_LABELS = {
    "hospital_name": "医院名称",
    "hospital_level": "医院级别",
    "owner": "交付负责人",
    "start_date": "开始日期",
    "end_date": "结束日期",
    "data_mode": "数据模式",
    "systems": "体检范围",
    "table_budget": "核心表数量",
    "notes": "备注",
    "name": "名称",
    "system": "所属系统",
    "source_type": "数据源类型",
    "path": "文件路径",
    "sftp_host": "SFTP 主机",
    "sftp_port": "SFTP 端口",
    "sftp_username": "SFTP 用户名",
    "credential_env": "凭证环境变量",
    "credential_secret": "连接密码",
    "private_key_path": "私钥路径",
    "relative_path": "相对路径",
    "sheet_name": "工作表",
    "limit": "预览行数",
    "preview_token": "预览确认令牌",
    "assets": "资产列表",
    "technical_name": "技术名称",
    "business_name": "业务名称",
    "domain": "业务域",
    "row_count": "行数",
    "fields": "字段列表",
    "data_type": "数据类型",
    "sensitivity_level": "敏感级别",
    "db_type": "数据库类型",
    "db_host": "数据库主机",
    "db_port": "数据库端口",
    "db_name": "数据库名",
    "db_username": "数据库用户名",
    "db_ssl_mode": "数据库 SSL 模式",
    "rule_ids": "规则范围",
    "scan_id": "扫描编号",
    "severity": "严重级别",
    "status": "状态",
    "rule_id": "规则编号",
}


class ProjectCreate(BaseModel):
    hospital_name: str = Field(min_length=2, max_length=80)
    hospital_level: str
    owner: str = Field(min_length=1, max_length=40)
    start_date: date
    end_date: date
    data_mode: str
    systems: list[str] = Field(min_length=1, max_length=18)
    table_budget: int = Field(ge=1, le=500)
    notes: str = Field(default="", max_length=500)

    @field_validator("hospital_name", "owner", "notes", mode="before")
    @classmethod
    def strip_text(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("hospital_level")
    @classmethod
    def known_level(cls, value: str) -> str:
        if value not in HOSPITAL_LEVELS:
            raise ValueError(f"不支持的医院级别：{value}")
        return value

    @field_validator("data_mode")
    @classmethod
    def known_mode(cls, value: str) -> str:
        if value not in DATA_MODE_LABELS:
            raise ValueError(f"不支持的数据模式：{value}")
        return value

    @field_validator("systems")
    @classmethod
    def known_systems(cls, value: list[str]) -> list[str]:
        unknown = [code for code in value if code not in SYSTEM_BY_CODE]
        if unknown:
            raise ValueError(f"未知系统编码：{'、'.join(unknown)}")
        return list(dict.fromkeys(value))

    @model_validator(mode="after")
    def valid_period(self):
        if self.end_date < self.start_date:
            raise ValueError("结束日期不能早于开始日期")
        return self


class ProjectUpdate(BaseModel):
    hospital_name: str | None = Field(default=None, min_length=2, max_length=80)
    hospital_level: str | None = None
    owner: str | None = Field(default=None, min_length=1, max_length=40)
    start_date: date | None = None
    end_date: date | None = None
    data_mode: str | None = None
    systems: list[str] | None = Field(default=None, min_length=1, max_length=18)
    table_budget: int | None = Field(default=None, ge=1, le=500)
    notes: str | None = Field(default=None, max_length=500)

    @field_validator("hospital_name", "owner", "notes", mode="before")
    @classmethod
    def strip_text(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("hospital_level")
    @classmethod
    def known_level(cls, value: str | None) -> str | None:
        if value is not None and value not in HOSPITAL_LEVELS:
            raise ValueError(f"不支持的医院级别：{value}")
        return value

    @field_validator("data_mode")
    @classmethod
    def known_mode(cls, value: str | None) -> str | None:
        if value is not None and value not in DATA_MODE_LABELS:
            raise ValueError(f"不支持的数据模式：{value}")
        return value

    @field_validator("systems")
    @classmethod
    def known_systems(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return value
        unknown = [code for code in value if code not in SYSTEM_BY_CODE]
        if unknown:
            raise ValueError(f"未知系统编码：{'、'.join(unknown)}")
        return list(dict.fromkeys(value))


class ActivateRequest(BaseModel):
    acknowledge_warnings: bool = False


class SourceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    system: str = Field(default="", max_length=20)
    source_type: Literal["file", "directory", "sftp", "database"]
    path: str = Field(default="", max_length=1024)
    owner: str = Field(default="", max_length=40)
    sftp_host: str = Field(default="", max_length=255)
    sftp_port: int = Field(default=22, ge=1, le=65535)
    sftp_username: str = Field(default="", max_length=120)
    credential_env: str = Field(default="", max_length=120)
    credential_secret: str = Field(default="", max_length=200)
    private_key_path: str = Field(default="", max_length=1024)
    db_type: Literal["sqlite", "mysql", "postgresql"] | None = None
    db_host: str = Field(default="", max_length=255)
    db_port: int = Field(default=0, ge=0, le=65535)
    db_name: str = Field(default="", max_length=120)
    db_username: str = Field(default="", max_length=120)
    db_ssl_mode: str = Field(default="", max_length=40)

    @field_validator(
        "name", "system", "path", "owner", "sftp_host", "sftp_username",
        "credential_env", "credential_secret", "private_key_path", "db_host", "db_name",
        "db_username", "db_ssl_mode", mode="before",
    )
    @classmethod
    def strip_source_text(cls, value):
        return value.strip() if isinstance(value, str) else value

    @model_validator(mode="after")
    def validate_sftp(self):
        if self.source_type in {"file", "directory", "sftp"} and not self.path:
            raise ValueError("文件/目录/SFTP 数据源需要填写路径")
        if self.source_type == "sftp" and (not self.sftp_host or not self.sftp_username):
            raise ValueError("SFTP 数据源需要填写主机和用户名")
        if self.source_type == "database":
            if not self.db_type:
                raise ValueError("数据库数据源需要选择数据库类型")
            if self.db_type == "sqlite" and not self.path:
                raise ValueError("SQLite 数据源需要填写文件路径")
            if self.db_type != "sqlite" and (not self.db_host or not self.db_name or not self.db_username):
                raise ValueError("MySQL/PostgreSQL 数据源需要填写主机、数据库名和用户名")
        return self


class SourcePreviewRequest(BaseModel):
    relative_path: str = Field(default="", max_length=512)
    sheet_name: str = Field(default="", max_length=128)
    limit: int = Field(default=20, ge=1, le=20)

    @field_validator("relative_path", "sheet_name", mode="before")
    @classmethod
    def strip_preview_text(cls, value):
        return value.strip() if isinstance(value, str) else value


class SourceMappingRequest(BaseModel):
    relative_path: str = Field(default="", max_length=512)
    sheet_name: str = Field(default="", max_length=128)

    @field_validator("relative_path", "sheet_name", mode="before")
    @classmethod
    def strip_mapping_text(cls, value):
        return value.strip() if isinstance(value, str) else value


class FieldConfirm(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    business_name: str = Field(default="", max_length=128)
    data_type: Literal["text", "integer", "decimal", "date", "datetime", "boolean"] = "text"
    nullable: bool = True
    position: int = Field(default=0, ge=0, le=10000)
    sensitivity_level: Literal["low", "medium", "high"] = "low"
    null_rate: float = Field(default=0, ge=0, le=1)
    distinct_count: int | None = Field(default=None, ge=0)
    sample_masked: str = Field(default="", max_length=256)

    @field_validator("name", "business_name", "sample_masked", mode="before")
    @classmethod
    def strip_field_text(cls, value):
        return value.strip() if isinstance(value, str) else value


class AssetConfirm(BaseModel):
    relative_path: str = Field(default="", max_length=512)
    sheet_name: str = Field(default="", max_length=128)
    technical_name: str = Field(min_length=1, max_length=128)
    business_name: str = Field(min_length=1, max_length=128)
    domain: str = Field(default="", max_length=80)
    row_count: int = Field(default=0, ge=0)
    fields: list[FieldConfirm] = Field(min_length=1, max_length=500)

    @field_validator("relative_path", "sheet_name", "technical_name", "business_name", "domain", mode="before")
    @classmethod
    def strip_asset_text(cls, value):
        return value.strip() if isinstance(value, str) else value

    @model_validator(mode="after")
    def unique_fields(self):
        names = [field.name for field in self.fields]
        if len(names) != len(set(names)):
            raise ValueError("同一资产内字段名不能重复")
        return self


class ConfirmAssetsRequest(BaseModel):
    preview_token: str = Field(min_length=16, max_length=128)
    assets: list[AssetConfirm] = Field(min_length=1, max_length=200)


class AgentSessionCreate(BaseModel):
    project_id: str = Field(min_length=1, max_length=64)


class AgentMessageRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)

    @field_validator("message", mode="before")
    @classmethod
    def strip_message(cls, value):
        return value.strip() if isinstance(value, str) else value


class AgentPrepareRequest(BaseModel):
    project_id: str = Field(min_length=1, max_length=64)
    source: SourceCreate
    relative_path: str = Field(default="", max_length=512)
    sheet_name: str = Field(default="", max_length=128)
    limit: int = Field(default=20, ge=1, le=20)

    @field_validator("relative_path", "sheet_name", mode="before")
    @classmethod
    def strip_prepare_text(cls, value):
        return value.strip() if isinstance(value, str) else value


class ScanCreate(BaseModel):
    rule_ids: list[str] | None = Field(default=None, max_length=32)


class FindingUpdate(BaseModel):
    status: Literal[
        "pending", "confirmed", "false_positive", "remediated", "verified"
    ] | None = None
    owner: str | None = Field(default=None, max_length=40)
    due_date: str | None = Field(default=None, max_length=10)
    false_positive_reason: str = Field(default="", max_length=500)
    note: str = Field(default="", max_length=500)

    @field_validator("owner", "due_date", "false_positive_reason", "note", mode="before")
    @classmethod
    def strip_finding_text(cls, value):
        return value.strip() if isinstance(value, str) else value

    @model_validator(mode="after")
    def validate_workflow(self):
        if self.due_date:
            try:
                date.fromisoformat(self.due_date)
            except ValueError as exc:
                raise ValueError("截止日期格式应为 YYYY-MM-DD") from exc
        if self.status == "false_positive" and not self.false_positive_reason:
            raise ValueError("标记误报必须填写原因")
        return self


class ReportCreate(BaseModel):
    scan_id: str = Field(default="", max_length=64)


class DeliveryConfirm(BaseModel):
    customer_name: str = Field(min_length=2, max_length=40)
    customer_title: str = Field(default="", max_length=60)
    note: str = Field(default="", max_length=500)

    @field_validator("customer_name", "customer_title", "note", mode="before")
    @classmethod
    def strip_delivery_text(cls, value):
        return value.strip() if isinstance(value, str) else value

