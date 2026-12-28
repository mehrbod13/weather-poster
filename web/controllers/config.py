"""Configuration API controller."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from web.schemas import SaveConfigPayload
from web.services.config_service import get_dashboard_config, save_dashboard_config

router = APIRouter(prefix="/api", tags=["config"])


@router.get("/config")
def get_config() -> dict[str, Any]:
    return get_dashboard_config()


@router.post("/config")
def update_config(payload: SaveConfigPayload) -> dict[str, Any]:
    return save_dashboard_config(payload.config, payload.bot_token, payload.chat_id)
