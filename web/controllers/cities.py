"""City geocoding search controller."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query

from web.services.city_service import search_cities

router = APIRouter(prefix="/api", tags=["cities"])


@router.get("/cities")
def get_cities(
    q: str = Query(..., min_length=1, max_length=100),
    offset: int = Query(default=0, ge=0, le=100),
    limit: int = Query(default=8, ge=1, le=25),
) -> dict[str, Any]:
    return search_cities(q, offset=offset, limit=limit)
