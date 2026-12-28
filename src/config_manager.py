#!/usr/bin/env python3
"""Centralized configuration, .env management, caption formatting, and schedule helpers."""

from __future__ import annotations

import html
import json
import os
import pathlib
import re
import shlex
import tempfile
import zoneinfo
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT_DIR / "config.json"
CONFIG_EXAMPLE_PATH = ROOT_DIR / "config.example.json"
ENV_PATH = ROOT_DIR / ".env"
OUTPUT_DIR = ROOT_DIR / "output"

QUALITY_PRESETS: dict[str, dict[str, Any]] = {
    "low": {"width": 1200, "height": 1600, "label": "سریع / سبک (1200×1600)"},
    "medium": {"width": 2400, "height": 3200, "label": "استاندارد (2400×3200)"},
    "high": {"width": 3600, "height": 4800, "label": "باکیفیت (3600×4800)"},
    "ultra": {"width": 4800, "height": 6400, "label": "فوق‌العاده (4800×6400)"},
}

BOT_TOKEN_RE = re.compile(r"^\d{6,}:[A-Za-z0-9_-]{30,}$")
_TZ_FALLBACK_RE = re.compile(r"^[A-Za-z0-9_+-]+(?:/[A-Za-z0-9_+-]+)*$")
_ENV_KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_FILENAME_TEMPLATE_RE = re.compile(r"^(?:[A-Za-z0-9._-]|\{slug\}|\{date\})+\.png$", re.IGNORECASE)
_CAPTION_PLACEHOLDER_RE = re.compile(r"\{([a-z_]+)\}")
_TELEGRAM_CAPTION_MAX = 1024
_AVAILABLE_TIMEZONES = frozenset(zoneinfo.available_timezones())


def validate_timezone(value: str) -> str:
    tz = (value or "").strip()
    if not tz or any(ch in tz for ch in ("\r", "\n", "\0")) or len(tz) > 64:
        raise ValueError("Invalid timezone value")
    if _AVAILABLE_TIMEZONES:
        if tz not in _AVAILABLE_TIMEZONES:
            raise ValueError(f"Invalid IANA timezone: {tz}")
    elif not _TZ_FALLBACK_RE.fullmatch(tz):
        raise ValueError(f"Invalid timezone format: {tz}")
    return tz


def _atomic_write_text(path: pathlib.Path, content: str, *, mode: int = 0o644) -> None:
    if path.is_symlink():
        raise ValueError(f"Refusing to write through symlink: {path.name}")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    tmp_path = pathlib.Path(tmp_name)
    try:
        if hasattr(os, "fchmod"):
            os.fchmod(fd, mode)
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, path)
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def slugify(text: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", (text or "").strip().lower()).strip("-")
    return cleaned or "city"


class CityConfig(BaseModel):
    name_fa: str = Field(default="تهران", min_length=1, max_length=80)
    name_en: str = Field(default="Tehran", max_length=80)
    slug: str = Field(default="", max_length=80)
    region_fa: str = Field(default="تهران", max_length=80)
    country_fa: str = Field(default="ایران", max_length=80)
    latitude: float = Field(default=35.6892, ge=-90.0, le=90.0)
    longitude: float = Field(default=51.3890, ge=-180.0, le=180.0)
    timezone: str = Field(default="Asia/Tehran", min_length=2, max_length=64)

    @field_validator("name_fa")
    @classmethod
    def check_name_fa(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("City name cannot be empty")
        return cleaned

    @field_validator("timezone")
    @classmethod
    def check_city_timezone(cls, value: str) -> str:
        return validate_timezone(value)

    @model_validator(mode="after")
    def ensure_slug(self) -> "CityConfig":
        if not self.slug or not re.fullmatch(r"[a-z0-9-]+", self.slug):
            self.slug = slugify(self.name_en or self.name_fa)
        return self


class OutputConfig(BaseModel):
    quality: Literal["low", "medium", "high", "ultra", "custom"] = "high"
    width: int = Field(default=3600, ge=600, le=6000)
    save_svg: bool = False
    filename_template: str = Field(default="weather-{slug}-{date}.png", min_length=5, max_length=120)

    @field_validator("filename_template")
    @classmethod
    def check_filename_template(cls, value: str) -> str:
        tmpl = (value or "").strip()
        if (
            not tmpl
            or tmpl.startswith(".")
            or "/" in tmpl
            or "\\" in tmpl
            or ".." in tmpl
            or any(ord(ch) < 32 for ch in tmpl)
            or not _FILENAME_TEMPLATE_RE.fullmatch(tmpl)
        ):
            raise ValueError("filename_template must be a simple .png filename containing only {slug}/{date} placeholders")
        return tmpl

    @model_validator(mode="after")
    def sync_quality_width(self) -> "OutputConfig":
        if self.quality in QUALITY_PRESETS:
            self.width = QUALITY_PRESETS[self.quality]["width"]
        return self


class PosterConfig(BaseModel):
    theme: Literal["auto", "clear", "partly", "cloud", "fog", "rain", "snow", "storm"] = "auto"
    calendar: Literal["jalali", "gregorian"] = "jalali"
    temperature_unit: Literal["celsius", "fahrenheit"] = "celsius"
    wind_unit: Literal["kmh", "ms", "mph"] = "kmh"
    show_headline: bool = True
    custom_headline: str = Field(default="", max_length=120)
    show_footer_source: bool = True


class TelegramConfig(BaseModel):
    send_mode: Literal["document", "photo", "both"] = "document"
    caption_template: str = Field(
        default="🌦 پوستر هوای {city} | {weekday} {day} {month} {year}\n🌡 دما: {temp_min}° تا {temp_max}° | وضعیت: {condition}",
        max_length=1000,
    )
    disable_notification: bool = False
    parse_mode: Literal["", "HTML", "Markdown"] = ""


class NetworkConfig(BaseModel):
    timeout_seconds: int = Field(default=30, ge=5, le=180)
    retries: int = Field(default=3, ge=1, le=10)
    retry_delay_seconds: int = Field(default=10, ge=1, le=120)


class ScheduleConfig(BaseModel):
    enabled: bool = True
    time: str = Field(default="06:00", pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    timezone: str = Field(default="Asia/Tehran", min_length=2, max_length=64)

    @field_validator("timezone")
    @classmethod
    def check_schedule_timezone(cls, value: str) -> str:
        return validate_timezone(value)


class AppConfig(BaseModel):
    city: CityConfig = Field(default_factory=CityConfig)
    output: OutputConfig = Field(default_factory=OutputConfig)
    poster: PosterConfig = Field(default_factory=PosterConfig)
    telegram: TelegramConfig = Field(default_factory=TelegramConfig)
    network: NetworkConfig = Field(default_factory=NetworkConfig)
    schedule: ScheduleConfig = Field(default_factory=ScheduleConfig)

    @model_validator(mode="before")
    @classmethod
    def migrate_legacy_schedule(cls, value: Any) -> Any:
        # Backward compatibility with v1 config.json where schedule was a string
        if isinstance(value, dict) and isinstance(value.get("schedule"), str):
            raw = dict(value)
            m = re.search(r"(\d{2}:\d{2})", raw["schedule"])
            city_tz = (
                raw.get("city", {}).get("timezone")
                if isinstance(raw.get("city"), dict)
                else None
            ) or "Asia/Tehran"
            raw["schedule"] = {"enabled": True, "time": m.group(1) if m else "06:00", "timezone": city_tz}
            return raw
        return value


def load_config(path: pathlib.Path = CONFIG_PATH) -> AppConfig:
    target = path if path.exists() else CONFIG_EXAMPLE_PATH
    if not target.exists():
        return AppConfig()
    raw = json.loads(target.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("Configuration file root must be a JSON object")
    # Migrate v1 top-level caption_template if present
    if "caption_template" in raw and "telegram" not in raw:
        raw["telegram"] = {"caption_template": raw["caption_template"]}
    return AppConfig.model_validate(raw)


def save_config(cfg: AppConfig, path: pathlib.Path = CONFIG_PATH) -> AppConfig:
    content = json.dumps(cfg.model_dump(), ensure_ascii=False, indent=2) + "\n"
    _atomic_write_text(path, content, mode=0o600)
    return cfg


def read_env(path: pathlib.Path = ENV_PATH) -> dict[str, str]:
    out: dict[str, str] = {}
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        k, v = stripped.split("=", 1)
        key = k.strip()
        if key:
            out[key] = v.strip().strip('"').strip("'")
    return out


def save_env(updates: dict[str, str], path: pathlib.Path = ENV_PATH) -> dict[str, str]:
    existing = read_env(path)
    for k, v in updates.items():
        if not _ENV_KEY_RE.fullmatch(k):
            raise ValueError(f"Invalid environment variable key: {k}")
        val = str(v)
        if any(ch in val for ch in ("\r", "\n", "\0")):
            raise ValueError(f"Environment value for {k} must not contain control characters or newlines")
        existing[k] = val
    lines = [f"{k}={v}" for k, v in existing.items()]
    _atomic_write_text(path, "\n".join(lines) + "\n", mode=0o600)
    return existing


def load_env_into_os(path: pathlib.Path = ENV_PATH, *, override: bool = False) -> dict[str, str]:
    env_map = read_env(path)
    for k, v in env_map.items():
        if override or k not in os.environ or not os.environ[k]:
            os.environ[k] = v
    return env_map


def format_caption(template: str, render_result: dict[str, Any], cfg: AppConfig) -> str:
    cal = render_result.get("calendar") or {}
    w = render_result.get("weather") or {}

    def _val(raw: Any, default: Any = "—") -> Any:
        return default if raw is None else raw

    values: dict[str, Any] = {
        "city": render_result.get("city") or cfg.city.name_fa,
        "region": render_result.get("region") or cfg.city.region_fa,
        "date": _val(render_result.get("date"), ""),
        "weekday": _val(cal.get("weekday"), ""),
        "day": _val(cal.get("day"), ""),
        "month": _val(cal.get("month"), ""),
        "year": _val(cal.get("year"), ""),
        "temp_min": _val(w.get("temp_min"), "—"),
        "temp_max": _val(w.get("temp_max"), "—"),
        "temp_avg": _val(w.get("temp_avg"), "—"),
        "condition": _val(w.get("condition"), ""),
        "precipitation": _val(w.get("precipitation_mm"), 0),
        "humidity": _val(w.get("humidity_avg"), "—"),
        "wind_max": _val(w.get("wind_max"), "—"),
        "sunrise": _val(w.get("sunrise"), ""),
        "sunset": _val(w.get("sunset"), ""),
    }
    escape_html = cfg.telegram.parse_mode == "HTML"

    def _replace(match: re.Match[str]) -> str:
        key = match.group(1)
        if key not in values:
            return match.group(0)
        text = str(values[key])
        return html.escape(text) if escape_html else text

    rendered = _CAPTION_PLACEHOLDER_RE.sub(_replace, template or "").strip()
    if len(rendered) > _TELEGRAM_CAPTION_MAX:
        return rendered[:_TELEGRAM_CAPTION_MAX]
    return rendered


def _systemd_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"').replace("$", "$$")


def build_schedule_snippets(cfg: AppConfig, root_dir: pathlib.Path = ROOT_DIR) -> dict[str, str]:
    hour, minute = cfg.schedule.time.split(":")
    tz = validate_timezone(cfg.schedule.timezone or cfg.city.timezone)
    root_str = str(root_dir)
    if any(ch in root_str for ch in ("\r", "\n", "\0")):
        raise ValueError("Project root path must not contain control characters or newlines")
    cron_line = (
        f"{int(minute)} {int(hour)} * * * "
        f"cd {shlex.quote(root_str)} && TZ={shlex.quote(tz)} bash scripts/run-daily.sh >> output/cron.log 2>&1"
    )
    systemd_exec = f'{root_str}/scripts/run-daily.sh'
    systemd_exec_quoted = f'"{_systemd_escape(systemd_exec)}"' if any(c.isspace() for c in systemd_exec) else _systemd_escape(systemd_exec)
    systemd_service = (
        "[Unit]\n"
        "Description=Daily Persian Weather Poster Telegram Sender\n"
        "After=network-online.target\n\n"
        "[Service]\n"
        "Type=oneshot\n"
        f"WorkingDirectory={root_str}\n"
        f"Environment=TZ={tz}\n"
        f"ExecStart=/usr/bin/env bash {systemd_exec_quoted}\n"
    )
    systemd_timer = (
        "[Unit]\n"
        "Description=Run Daily Weather Poster\n\n"
        "[Timer]\n"
        f"OnCalendar=*-*-* {hour}:{minute}:00 {tz}\n"
        "Persistent=true\n\n"
        "[Install]\n"
        "WantedBy=timers.target\n"
    )
    return {
        "cron": cron_line,
        "systemd_service": systemd_service,
        "systemd_timer": systemd_timer,
    }
