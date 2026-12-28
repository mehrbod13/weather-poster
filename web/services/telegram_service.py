"""Telegram bot verification and chat discovery service."""

from __future__ import annotations

from typing import Any

from src.telegram import call as tg_call
from src.telegram import discover_chats
from web.services import ServiceError
from web.services.config_service import resolve_bot_token


def verify_bot_token(explicit_token: str = "") -> dict[str, Any]:
    token = resolve_bot_token(explicit_token)
    if not token:
        raise ServiceError(400, "ابتدا توکن ربات تلگرام را وارد کنید")
    res = tg_call("getMe", token=token, timeout=15)
    if not res.get("ok"):
        raise ServiceError(400, res.get("description") or "توکن ربات نامعتبر است")
    bot = res.get("result") or {}
    return {
        "ok": True,
        "bot": {
            "id": bot.get("id"),
            "first_name": bot.get("first_name", ""),
            "username": bot.get("username", ""),
        },
    }


def list_bot_chats(explicit_token: str = "") -> dict[str, Any]:
    token = resolve_bot_token(explicit_token)
    if not token:
        raise ServiceError(400, "ابتدا توکن ربات تلگرام را وارد کنید")
    res = discover_chats(token=token, timeout=15)
    if not res.get("ok"):
        raise ServiceError(400, res.get("description") or "دریافت لیست چت‌ها ناموفق بود")
    return {"ok": True, "chats": res["chats"], "update_count": res.get("update_count", 0)}
