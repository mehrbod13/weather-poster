"""Configuration, environment, token masking, and diagnostics service."""

from __future__ import annotations

import os
import pathlib
import shutil
import sys
from typing import Any

from src.config_manager import (
    BOT_TOKEN_RE,
    QUALITY_PRESETS,
    AppConfig,
    build_schedule_snippets,
    load_config,
    read_env,
    save_config,
    save_env,
)
from web.middleware import is_loopback_host
from web.services import ServiceError

ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent.parent


def mask_token(token: str) -> str:
    """Return a safely masked representation of a Telegram bot token (never full secret)."""
    t = (token or "").strip()
    if not t:
        return ""
    if ":" in t:
        bot_id, secret = t.split(":", 1)
        tail = secret[-4:] if len(secret) > 6 else ""
        return f"{bot_id}:{'*' * 14}{tail}"
    if len(t) <= 8:
        return "*" * len(t)
    return f"{t[:4]}{'*' * 10}{t[-4:]}"


def get_diagnostics() -> dict[str, Any]:
    return {
        "node_installed": shutil.which("node") is not None,
        "resvg_installed": (ROOT_DIR / "node_modules" / "@resvg" / "resvg-js").exists(),
        "venv_active": sys.prefix != sys.base_prefix,
        "project_dir": str(ROOT_DIR) if is_loopback_host() else ROOT_DIR.name,
    }


def resolve_bot_token(explicit: str = "") -> str:
    candidate = explicit.strip()
    if candidate:
        if not BOT_TOKEN_RE.fullmatch(candidate):
            raise ServiceError(422, "فرمت توکن ربات تلگرام معتبر نیست (مثال: 123456789:AA...)")
        return candidate
    saved = read_env().get("TELEGRAM_BOT_TOKEN", "").strip()
    if saved and not BOT_TOKEN_RE.fullmatch(saved):
        raise ServiceError(422, "توکن ذخیره‌شده در .env فرمت معتبری ندارد")
    return saved


def get_dashboard_config() -> dict[str, Any]:
    cfg = load_config()
    env = read_env()
    raw_token = env.get("TELEGRAM_BOT_TOKEN", "").strip()
    return {
        "config": cfg.model_dump(),
        "chat_id": env.get("TELEGRAM_CHAT_ID", ""),
        "token_set": bool(raw_token),
        "token_masked": mask_token(raw_token),
        "quality_presets": QUALITY_PRESETS,
        "schedule_snippets": build_schedule_snippets(cfg, ROOT_DIR),
        "diagnostics": get_diagnostics(),
    }


def save_dashboard_config(cfg: AppConfig, bot_token: str, chat_id: str) -> dict[str, Any]:
    env = read_env()
    explicit_token = bot_token.strip()
    if explicit_token and not BOT_TOKEN_RE.fullmatch(explicit_token):
        raise ServiceError(422, "فرمت توکن ربات تلگرام معتبر نیست (مثال: 123456789:AA...)")

    token = explicit_token or env.get("TELEGRAM_BOT_TOKEN", "").strip()
    clean_chat_id = chat_id.strip()

    saved = save_config(cfg)
    save_env(
        {
            "TELEGRAM_BOT_TOKEN": token,
            "TELEGRAM_CHAT_ID": clean_chat_id,
        }
    )
    os.environ["TELEGRAM_BOT_TOKEN"] = token
    os.environ["TELEGRAM_CHAT_ID"] = clean_chat_id

    return {
        "ok": True,
        "config": saved.model_dump(),
        "chat_id": clean_chat_id,
        "token_set": bool(token),
        "token_masked": mask_token(token),
        "schedule_snippets": build_schedule_snippets(saved, ROOT_DIR),
    }
