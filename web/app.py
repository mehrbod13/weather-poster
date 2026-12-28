#!/usr/bin/env python3
"""FastAPI web dashboard backend for Weather Poster Telegram."""

from __future__ import annotations

import hmac
import json
import logging
import os
import pathlib
import shutil
import sys
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator
from starlette.middleware.trustedhost import TrustedHostMiddleware

ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.config_manager import (  # noqa: E402
    BOT_TOKEN_RE,
    OUTPUT_DIR,
    QUALITY_PRESETS,
    AppConfig,
    build_schedule_snippets,
    format_caption,
    load_config,
    read_env,
    save_config,
    save_env,
    slugify,
)
from src.runner import render_and_send, render_poster  # noqa: E402
from src.telegram import call as tg_call  # noqa: E402
from src.telegram import discover_chats  # noqa: E402

logger = logging.getLogger(__name__)

_LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}
_configured_host = os.environ.get("WEB_HOST", "127.0.0.1").strip()
_allowed_hosts = ["127.0.0.1", "localhost", "::1", "testserver"]
if _configured_host and _configured_host not in ("0.0.0.0", "::") and _configured_host not in _allowed_hosts:
    _allowed_hosts.append(_configured_host)
elif _configured_host in ("0.0.0.0", "::"):
    _allowed_hosts = ["*"]

app = FastAPI(title="Weather Poster Dashboard", version="2.2.0")
if _allowed_hosts != ["*"]:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=_allowed_hosts)


@app.middleware("http")
async def security_and_csrf_middleware(request: Request, call_next):
    dashboard_token = os.environ.get("DASHBOARD_TOKEN", "").strip()
    if dashboard_token and request.url.path.startswith("/api/"):
        auth_header = request.headers.get("authorization", "")
        expected = f"Bearer {dashboard_token}"
        if not hmac.compare_digest(auth_header, expected):
            return JSONResponse({"detail": "احراز هویت لازم است"}, status_code=401)

    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        sec_fetch = request.headers.get("sec-fetch-site", "").lower()
        if sec_fetch == "cross-site":
            return JSONResponse({"detail": "درخواست cross-site مجاز نیست"}, status_code=403)
        origin = request.headers.get("origin")
        if origin:
            origin_host = (urllib.parse.urlparse(origin).hostname or "").lower()
            raw_host = request.headers.get("host", "")
            req_host = (urllib.parse.urlparse(f"http://{raw_host}").hostname or "").lower()
            allowed_origins = _LOOPBACK_HOSTS | ({req_host} if req_host else set())
            if origin_host not in allowed_origins:
                return JSONResponse({"detail": "مبدأ درخواست (Origin) مجاز نیست"}, status_code=403)

    return await call_next(request)


FONTS_DIR = ROOT_DIR / "assets" / "fonts"
if FONTS_DIR.exists():
    app.mount("/assets/fonts", StaticFiles(directory=str(FONTS_DIR)), name="fonts")

_CITY_CACHE: dict[str, tuple[float, list[dict[str, Any]]]] = {}
_CITY_CACHE_LOCK = threading.Lock()
_CITY_CACHE_TTL = 300.0
_ALLOWED_OUTPUT_EXTS = {".png", ".svg"}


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


class SaveConfigPayload(BaseModel):
    config: AppConfig
    bot_token: str = ""  # empty = preserve existing saved token
    chat_id: str = Field(default="", pattern=r"^$|^-?\d+$")


class TokenPayload(BaseModel):
    bot_token: str = ""


def _validate_calendar_date(value: str | None) -> str | None:
    if value is None or value == "":
        return value
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError as exc:
        raise ValueError("Invalid calendar date (expected YYYY-MM-DD)") from exc
    return value


class RenderPayload(BaseModel):
    date: str | None = Field(default=None, pattern=r"^$|^\d{4}-\d{2}-\d{2}$")
    preview: bool = True
    phrase: int = Field(default=0, ge=0, le=50)

    @field_validator("date")
    @classmethod
    def check_date(cls, v: str | None) -> str | None:
        return _validate_calendar_date(v)


class SendPayload(BaseModel):
    date: str | None = Field(default=None, pattern=r"^$|^\d{4}-\d{2}-\d{2}$")

    @field_validator("date")
    @classmethod
    def check_date(cls, v: str | None) -> str | None:
        return _validate_calendar_date(v)


def _safe_output_file(filename: str) -> pathlib.Path:
    if (
        not filename
        or filename.startswith(".")
        or "/" in filename
        or "\\" in filename
        or ".." in filename
        or "\x00" in filename
    ):
        raise HTTPException(400, "نام فایل نامعتبر است")
    candidate = OUTPUT_DIR / filename
    if candidate.suffix.lower() not in _ALLOWED_OUTPUT_EXTS:
        raise HTTPException(400, "پسوند فایل مجاز نیست")
    if candidate.is_symlink():
        raise HTTPException(400, "دسترسی به symlink مجاز نیست")
    target = candidate.resolve()
    if target.parent != OUTPUT_DIR.resolve():
        raise HTTPException(400, "مسیر فایل مجاز نیست")
    return target


def _resolve_token(explicit: str = "") -> str:
    candidate = explicit.strip()
    if candidate:
        if not BOT_TOKEN_RE.fullmatch(candidate):
            raise HTTPException(422, "فرمت توکن ربات تلگرام معتبر نیست (مثال: 123456789:AA...)")
        return candidate
    saved = read_env().get("TELEGRAM_BOT_TOKEN", "").strip()
    if saved and not BOT_TOKEN_RE.fullmatch(saved):
        raise HTTPException(422, "توکن ذخیره‌شده در .env فرمت معتبری ندارد")
    return saved


def _diagnostics() -> dict[str, Any]:
    is_loopback = _configured_host in _LOOPBACK_HOSTS
    return {
        "node_installed": shutil.which("node") is not None,
        "resvg_installed": (ROOT_DIR / "node_modules" / "@resvg" / "resvg-js").exists(),
        "venv_active": sys.prefix != sys.base_prefix,
        "project_dir": str(ROOT_DIR) if is_loopback else ROOT_DIR.name,
    }


@app.get("/")
def index():
    return FileResponse(pathlib.Path(__file__).parent / "templates" / "index.html")


@app.get("/api/config")
def get_config() -> dict[str, Any]:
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
        "diagnostics": _diagnostics(),
    }


@app.post("/api/config")
def update_config(payload: SaveConfigPayload) -> dict[str, Any]:
    env = read_env()
    token = payload.bot_token.strip() or env.get("TELEGRAM_BOT_TOKEN", "").strip()
    if payload.bot_token.strip() and not BOT_TOKEN_RE.fullmatch(payload.bot_token.strip()):
        raise HTTPException(422, "فرمت توکن ربات تلگرام معتبر نیست (مثال: 123456789:AA...)")

    saved = save_config(payload.config)
    save_env(
        {
            "TELEGRAM_BOT_TOKEN": token,
            "TELEGRAM_CHAT_ID": payload.chat_id.strip(),
        }
    )
    os.environ["TELEGRAM_BOT_TOKEN"] = token
    os.environ["TELEGRAM_CHAT_ID"] = payload.chat_id.strip()
    return {
        "ok": True,
        "config": saved.model_dump(),
        "chat_id": payload.chat_id.strip(),
        "token_set": bool(token),
        "token_masked": mask_token(token),
        "schedule_snippets": build_schedule_snippets(saved, ROOT_DIR),
    }


@app.get("/api/cities")
def search_cities(
    q: str = Query(..., min_length=1, max_length=100),
    offset: int = Query(default=0, ge=0, le=100),
    limit: int = Query(default=8, ge=1, le=25),
) -> dict[str, Any]:
    query = q.strip()
    if len(query) < 2:
        return {"results": [], "total": 0, "has_more": False, "next_offset": 0}

    cache_key = query.lower()
    now = time.monotonic()
    with _CITY_CACHE_LOCK:
        cached = _CITY_CACHE.get(cache_key)
        all_results = cached[1] if (cached and (now - cached[0]) < _CITY_CACHE_TTL) else None

    if all_results is None:
        url_fa = (
            "https://geocoding-api.open-meteo.com/v1/search?count=40&language=fa&format=json&name="
            + urllib.parse.quote(query)
        )
        try:
            with urllib.request.urlopen(url_fa, timeout=15) as r:
                data = json.loads(r.read().decode("utf-8"))
        except Exception:
            raise HTTPException(502, "سرویس جستجوی شهر (Open-Meteo) در دسترس نیست")

        all_results = []
        for c in data.get("results") or []:
            try:
                lat = round(float(c["latitude"]), 4)
                lon = round(float(c["longitude"]), 4)
            except (KeyError, TypeError, ValueError):
                continue
            name_fa = c.get("name", "")
            country_code = (c.get("country_code") or "").lower()
            raw_slug = slugify(f"{c.get('name', '')}-{country_code}" if country_code else c.get("name", ""))
            if raw_slug == "city" and c.get("id"):
                raw_slug = f"city-{c['id']}"
            all_results.append(
                {
                    "name_fa": name_fa,
                    "name_en": name_fa,
                    "slug": raw_slug,
                    "region_fa": c.get("admin1", ""),
                    "country_fa": c.get("country", ""),
                    "latitude": lat,
                    "longitude": lon,
                    "timezone": c.get("timezone", "Asia/Tehran"),
                }
            )
        with _CITY_CACHE_LOCK:
            if len(_CITY_CACHE) > 64:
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


@app.post("/api/telegram/test")
def test_telegram_bot(payload: TokenPayload) -> dict[str, Any]:
    token = _resolve_token(payload.bot_token)
    if not token:
        raise HTTPException(400, "ابتدا توکن ربات تلگرام را وارد کنید")
    res = tg_call("getMe", token=token, timeout=15)
    if not res.get("ok"):
        raise HTTPException(400, res.get("description") or "توکن ربات نامعتبر است")
    bot = res.get("result") or {}
    return {
        "ok": True,
        "bot": {
            "id": bot.get("id"),
            "first_name": bot.get("first_name", ""),
            "username": bot.get("username", ""),
        },
    }


@app.post("/api/telegram/chats")
def discover_telegram_chats(payload: TokenPayload) -> dict[str, Any]:
    token = _resolve_token(payload.bot_token)
    if not token:
        raise HTTPException(400, "ابتدا توکن ربات تلگرام را وارد کنید")
    res = discover_chats(token=token, timeout=15)
    if not res.get("ok"):
        raise HTTPException(400, res.get("description") or "دریافت لیست چت‌ها ناموفق بود")
    return {"ok": True, "chats": res["chats"], "update_count": res.get("update_count", 0)}


@app.post("/api/render")
def api_render(payload: RenderPayload) -> dict[str, Any]:
    cfg = load_config()
    width = 1200 if payload.preview else None
    try:
        res = render_poster(
            date=payload.date or None,
            width=width,
            phrase=payload.phrase,
        )
    except Exception:
        logger.exception("Render failed")
        raise HTTPException(500, "رندر پوستر ناموفق بود. تنظیمات و دسترسی به سرویس Open-Meteo را بررسی کنید.")

    caption_preview = format_caption(cfg.telegram.caption_template, res, cfg)
    filename = res["filename"]
    svg_name = pathlib.Path(res["svg"]).name if res.get("svg") else None
    return {
        "ok": True,
        "render": res,
        "image_url": f"/api/output/{urllib.parse.quote(filename)}",
        "svg_url": f"/api/output/{urllib.parse.quote(svg_name)}" if svg_name else None,
        "caption_preview": caption_preview,
    }


@app.post("/api/send")
def api_send(payload: SendPayload) -> dict[str, Any]:
    try:
        res = render_and_send(date=payload.date or None, send=True, override_env=True)
    except Exception:
        logger.exception("Render and send failed")
        raise HTTPException(500, "تولید یا ارسال پوستر به تلگرام ناموفق بود. تنظیمات ربات و شبکه را بررسی کنید.")
    filename = res["render"]["filename"]
    return {
        "ok": True,
        "render": res["render"],
        "caption": res["caption"],
        "image_url": f"/api/output/{urllib.parse.quote(filename)}",
    }


@app.get("/api/outputs")
def list_outputs() -> dict[str, Any]:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    items = []
    for p in OUTPUT_DIR.iterdir():
        if not p.is_symlink() and p.is_file() and p.suffix.lower() in _ALLOWED_OUTPUT_EXTS:
            st = p.stat()
            items.append(
                {
                    "filename": p.name,
                    "ext": p.suffix.lower().lstrip("."),
                    "bytes": st.st_size,
                    "modified": datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).isoformat(),
                    "url": f"/api/output/{urllib.parse.quote(p.name)}",
                }
            )
    items.sort(key=lambda x: x["modified"], reverse=True)
    return {"files": items[:40]}


@app.get("/api/output/{filename}")
def get_output_file(filename: str):
    target = _safe_output_file(filename)
    if not target.exists() or not target.is_file():
        raise HTTPException(404, "فایل مورد نظر یافت نشد")
    if target.suffix.lower() == ".svg":
        safe_name = target.name.replace('"', "").replace("\r", "").replace("\n", "")
        return FileResponse(
            target,
            media_type="image/svg+xml",
            headers={
                "Content-Security-Policy": "sandbox",
                "X-Content-Type-Options": "nosniff",
                "Content-Disposition": f'attachment; filename="{safe_name}"',
            },
        )
    return FileResponse(target, headers={"X-Content-Type-Options": "nosniff"})


@app.delete("/api/output/{filename}")
def delete_output_file(filename: str) -> dict[str, Any]:
    target = _safe_output_file(filename)
    if not target.exists() or not target.is_file():
        raise HTTPException(404, "فایل مورد نظر یافت نشد")
    target.unlink()
    return {"ok": True, "deleted": filename}
