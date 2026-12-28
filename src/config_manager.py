#!/usr/bin/env python3
"""Centralized configuration, .env management, caption formatting, and schedule helpers."""

from __future__ import annotations

import json
import os
import pathlib
import re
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

POPULAR_CITIES: list[dict[str, Any]] = [
    {"name_fa": "تهران", "name_en": "Tehran", "slug": "tehran", "region_fa": "تهران", "country_fa": "ایران", "latitude": 35.6892, "longitude": 51.3890, "timezone": "Asia/Tehran"},
    {"name_fa": "رشت", "name_en": "Rasht", "slug": "rasht", "region_fa": "گیلان", "country_fa": "ایران", "latitude": 37.2808, "longitude": 49.5832, "timezone": "Asia/Tehran"},
    {"name_fa": "مشهد", "name_en": "Mashhad", "slug": "mashhad", "region_fa": "خراسان رضوی", "country_fa": "ایران", "latitude": 36.2972, "longitude": 59.6067, "timezone": "Asia/Tehran"},
    {"name_fa": "اصفهان", "name_en": "Isfahan", "slug": "isfahan", "region_fa": "اصفهان", "country_fa": "ایران", "latitude": 32.6546, "longitude": 51.6680, "timezone": "Asia/Tehran"},
    {"name_fa": "شیراز", "name_en": "Shiraz", "slug": "shiraz", "region_fa": "فارس", "country_fa": "ایران", "latitude": 29.5918, "longitude": 52.5837, "timezone": "Asia/Tehran"},
    {"name_fa": "تبریز", "name_en": "Tabriz", "slug": "tabriz", "region_fa": "آذربایجان شرقی", "country_fa": "ایران", "latitude": 38.0962, "longitude": 46.2738, "timezone": "Asia/Tehran"},
    {"name_fa": "اهواز", "name_en": "Ahvaz", "slug": "ahvaz", "region_fa": "خوزستان", "country_fa": "ایران", "latitude": 31.3183, "longitude": 48.6706, "timezone": "Asia/Tehran"},
    {"name_fa": "بندرعباس", "name_en": "Bandar Abbas", "slug": "bandar-abbas", "region_fa": "هرمزگان", "country_fa": "ایران", "latitude": 27.1865, "longitude": 56.2808, "timezone": "Asia/Tehran"},
]

BOT_TOKEN_RE = re.compile(r"^\d{6,}:[A-Za-z0-9_-]{30,}$")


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


class AppConfig(BaseModel):
    city: CityConfig = Field(default_factory=CityConfig)
    output: OutputConfig = Field(default_factory=OutputConfig)
    poster: PosterConfig = Field(default_factory=PosterConfig)
    telegram: TelegramConfig = Field(default_factory=TelegramConfig)
    network: NetworkConfig = Field(default_factory=NetworkConfig)
    schedule: ScheduleConfig = Field(default_factory=ScheduleConfig)

    @field_validator("schedule", mode="before")
    @classmethod
    def migrate_legacy_schedule(cls, value: Any) -> Any:
        # Backward compatibility with v1 config.json where schedule was a string
        if isinstance(value, str):
            m = re.search(r"(\d{2}:\d{2})", value)
            return {"enabled": True, "time": m.group(1) if m else "06:00", "timezone": "Asia/Tehran"}
        return value


def load_config(path: pathlib.Path = CONFIG_PATH) -> AppConfig:
    target = path if path.exists() else CONFIG_EXAMPLE_PATH
    if not target.exists():
        return AppConfig()
    raw = json.loads(target.read_text(encoding="utf-8"))
    # Migrate v1 top-level caption_template if present
    if "caption_template" in raw and "telegram" not in raw:
        raw["telegram"] = {"caption_template": raw["caption_template"]}
    return AppConfig.model_validate(raw)


def save_config(cfg: AppConfig, path: pathlib.Path = CONFIG_PATH) -> AppConfig:
    path.write_text(
        json.dumps(cfg.model_dump(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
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
        out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def save_env(updates: dict[str, str], path: pathlib.Path = ENV_PATH) -> dict[str, str]:
    existing = read_env(path)
    existing.update(updates)
    lines = [f"{k}={v}" for k, v in existing.items()]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return existing


def load_env_into_os(path: pathlib.Path = ENV_PATH) -> dict[str, str]:
    env_map = read_env(path)
    for k, v in env_map.items():
        if k not in os.environ or not os.environ[k]:
            os.environ[k] = v
    return env_map


class _SafeDict(dict):
    def __missing__(self, key: str) -> str:
        return "{" + key + "}"


def format_caption(template: str, render_result: dict[str, Any], cfg: AppConfig) -> str:
    cal = render_result.get("calendar") or {}
    w = render_result.get("weather") or {}
    values = _SafeDict(
        city=render_result.get("city") or cfg.city.name_fa,
        region=render_result.get("region") or cfg.city.region_fa,
        date=render_result.get("date") or "",
        weekday=cal.get("weekday", ""),
        day=cal.get("day", ""),
        month=cal.get("month", ""),
        year=cal.get("year", ""),
        temp_min=w.get("temp_min", "—"),
        temp_max=w.get("temp_max", "—"),
        temp_avg=w.get("temp_avg", "—"),
        condition=w.get("condition", ""),
        precipitation=w.get("precipitation_mm", 0),
        humidity=w.get("humidity_avg", "—"),
        wind_max=w.get("wind_max", "—"),
        sunrise=w.get("sunrise", ""),
        sunset=w.get("sunset", ""),
    )
    return (template or "").format_map(values).strip()


def build_schedule_snippets(cfg: AppConfig, root_dir: pathlib.Path = ROOT_DIR) -> dict[str, str]:
    hour, minute = cfg.schedule.time.split(":")
    tz = cfg.schedule.timezone or cfg.city.timezone
    root_str = str(root_dir)
    cron_line = f"{int(minute)} {int(hour)} * * * cd {root_str} && TZ={tz} bash scripts/run-daily.sh >> output/cron.log 2>&1"
    systemd_service = (
        "[Unit]\n"
        "Description=Daily Persian Weather Poster Telegram Sender\n"
        "After=network-online.target\n\n"
        "[Service]\n"
        "Type=oneshot\n"
        f"WorkingDirectory={root_str}\n"
        f"Environment=TZ={tz}\n"
        f"ExecStart=/usr/bin/env bash {root_str}/scripts/run-daily.sh\n"
    )
    systemd_timer = (
        "[Unit]\n"
        "Description=Run Daily Weather Poster\n\n"
        "[Timer]\n"
        f"OnCalendar=*-*-* {hour}:{minute}:00\n"
        "Persistent=true\n\n"
        "[Install]\n"
        "WantedBy=timers.target\n"
    )
    return {
        "cron": cron_line,
        "systemd_service": systemd_service,
        "systemd_timer": systemd_timer,
    }
