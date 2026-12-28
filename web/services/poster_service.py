"""Poster rendering, Telegram dispatch, and output archive management service."""

from __future__ import annotations

import logging
import pathlib
import urllib.parse
from datetime import datetime, timezone
from typing import Any

from src.config_manager import OUTPUT_DIR as DEFAULT_OUTPUT_DIR
from src.config_manager import format_caption, load_config
from src.runner import render_and_send, render_poster
from web.services import ServiceError

logger = logging.getLogger(__name__)

OUTPUT_DIR = DEFAULT_OUTPUT_DIR
ALLOWED_OUTPUT_EXTS = {".png", ".svg"}


def safe_output_file(filename: str, output_dir: pathlib.Path | None = None) -> pathlib.Path:
    base_dir = OUTPUT_DIR if output_dir is None else output_dir
    if (
        not filename
        or filename.startswith(".")
        or "/" in filename
        or "\\" in filename
        or ".." in filename
        or "\x00" in filename
    ):
        raise ServiceError(400, "نام فایل نامعتبر است")
    candidate = base_dir / filename
    if candidate.suffix.lower() not in ALLOWED_OUTPUT_EXTS:
        raise ServiceError(400, "پسوند فایل مجاز نیست")
    if candidate.is_symlink():
        raise ServiceError(400, "دسترسی به symlink مجاز نیست")
    target = candidate.resolve()
    if target.parent != base_dir.resolve():
        raise ServiceError(400, "مسیر فایل مجاز نیست")
    return target


def render_poster_response(date: str | None, preview: bool, phrase: int) -> dict[str, Any]:
    cfg = load_config()
    width = 1200 if preview else None
    try:
        res = render_poster(
            date=date or None,
            width=width,
            phrase=phrase,
        )
    except Exception as exc:
        logger.exception("Poster render failed")
        raise ServiceError(500, "رندر پوستر ناموفق بود. تنظیمات و دسترسی به سرویس Open-Meteo را بررسی کنید.") from exc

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


def render_and_dispatch(date: str | None) -> dict[str, Any]:
    try:
        res = render_and_send(date=date or None, send=True, override_env=True)
    except Exception as exc:
        logger.exception("Poster render and Telegram send failed")
        raise ServiceError(500, "تولید یا ارسال پوستر به تلگرام ناموفق بود. تنظیمات ربات و شبکه را بررسی کنید.") from exc

    filename = res["render"]["filename"]
    return {
        "ok": True,
        "render": res["render"],
        "caption": res["caption"],
        "image_url": f"/api/output/{urllib.parse.quote(filename)}",
    }


def list_output_files(output_dir: pathlib.Path | None = None, limit: int = 40) -> dict[str, Any]:
    base_dir = OUTPUT_DIR if output_dir is None else output_dir
    base_dir.mkdir(parents=True, exist_ok=True)
    items = []
    for p in base_dir.iterdir():
        if not p.is_symlink() and p.is_file() and p.suffix.lower() in ALLOWED_OUTPUT_EXTS:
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
    return {"files": items[:limit]}


def resolve_existing_output(filename: str, output_dir: pathlib.Path | None = None) -> pathlib.Path:
    target = safe_output_file(filename, output_dir=output_dir)
    if not target.exists() or not target.is_file():
        raise ServiceError(404, "فایل مورد نظر یافت نشد")
    return target


def remove_output_file(filename: str, output_dir: pathlib.Path | None = None) -> dict[str, Any]:
    target = resolve_existing_output(filename, output_dir=output_dir)
    target.unlink()
    return {"ok": True, "deleted": filename}
