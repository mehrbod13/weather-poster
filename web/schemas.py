"""Pydantic request schemas for the Weather Poster dashboard API."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from src.config_manager import AppConfig


def validate_calendar_date(value: str | None) -> str | None:
    if value is None or value == "":
        return value
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError as exc:
        raise ValueError("Invalid calendar date (expected YYYY-MM-DD)") from exc
    return value


class SaveConfigPayload(BaseModel):
    config: AppConfig
    bot_token: str = ""  # Empty preserves the existing saved token.
    chat_id: str = Field(default="", pattern=r"^$|^-?\d+$")


class TokenPayload(BaseModel):
    bot_token: str = ""


class RenderPayload(BaseModel):
    date: str | None = Field(default=None, pattern=r"^$|^\d{4}-\d{2}-\d{2}$")
    preview: bool = True
    phrase: int = Field(default=0, ge=0, le=50)

    @field_validator("date")
    @classmethod
    def check_date(cls, v: str | None) -> str | None:
        return validate_calendar_date(v)


class SendPayload(BaseModel):
    date: str | None = Field(default=None, pattern=r"^$|^\d{4}-\d{2}-\d{2}$")

    @field_validator("date")
    @classmethod
    def check_date(cls, v: str | None) -> str | None:
        return validate_calendar_date(v)
