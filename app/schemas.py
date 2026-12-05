from __future__ import annotations

from datetime import date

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

