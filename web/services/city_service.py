"""Open-Meteo geocoding lookup service with thread-safe TTL cache."""

from __future__ import annotations

import json
import threading
import time
import urllib.parse
import urllib.request
from typing import Any

from src.config_manager import slugify
from web.services import ServiceError

_CITY_CACHE: dict[str, tuple[float, list[dict[str, Any]]]] = {}
_CITY_CACHE_LOCK = threading.Lock()
_CITY_CACHE_TTL = 300.0
_CITY_CACHE_MAX_SIZE = 64


def search_cities(query: str, offset: int = 0, limit: int = 8) -> dict[str, Any]:
    clean_query = query.strip()
    if len(clean_query) < 2:
        return {"results": [], "total": 0, "has_more": False, "next_offset": 0}

    cache_key = clean_query.lower()
    now = time.monotonic()
    with _CITY_CACHE_LOCK:
        cached = _CITY_CACHE.get(cache_key)
        all_results = cached[1] if (cached and (now - cached[0]) < _CITY_CACHE_TTL) else None

    if all_results is None:
        url = (
            "https://geocoding-api.open-meteo.com/v1/search?count=40&language=fa&format=json&name="
            + urllib.parse.quote(clean_query)
        )
        try:
            with urllib.request.urlopen(url, timeout=15) as r:
                data = json.loads(r.read().decode("utf-8"))
        except Exception as exc:
            raise ServiceError(502, "سرویس جستجوی شهر (Open-Meteo) در دسترس نیست") from exc

        all_results = []
        for item in data.get("results") or []:
            try:
                lat = round(float(item["latitude"]), 4)
                lon = round(float(item["longitude"]), 4)
            except (KeyError, TypeError, ValueError):
                continue
            name_fa = item.get("name", "")
            country_code = (item.get("country_code") or "").lower()
            raw_slug = slugify(f"{name_fa}-{country_code}" if country_code else name_fa)
            if raw_slug == "city" and item.get("id"):
                raw_slug = f"city-{item['id']}"
            all_results.append(
                {
                    "name_fa": name_fa,
                    "name_en": name_fa,
                    "slug": raw_slug,
                    "region_fa": item.get("admin1", ""),
                    "country_fa": item.get("country", ""),
                    "latitude": lat,
                    "longitude": lon,
                    "timezone": item.get("timezone", "Asia/Tehran"),
                }
            )
        with _CITY_CACHE_LOCK:
            if len(_CITY_CACHE) > _CITY_CACHE_MAX_SIZE:
                _CITY_CACHE.clear()
            _CITY_CACHE[cache_key] = (now, all_results)

    page = all_results[offset : offset + limit]
    next_offset = offset + len(page)
    return {
        "results": page,
        "total": len(all_results),
        "has_more": next_offset < len(all_results),
        "next_offset": next_offset,
    }
