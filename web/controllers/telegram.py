"""Telegram bot verification and chat discovery controller."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from web.schemas import TokenPayload
from web.services.telegram_service import list_bot_chats, verify_bot_token

router = APIRouter(prefix="/api/telegram", tags=["telegram"])


@router.post("/test")
def test_telegram_bot(payload: TokenPayload) -> dict[str, Any]:
    return verify_bot_token(payload.bot_token)


@router.post("/chats")
def discover_telegram_chats(payload: TokenPayload) -> dict[str, Any]:
    return list_bot_chats(payload.bot_token)
