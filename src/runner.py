#!/usr/bin/env python3
"""Unified runner to render a weather poster and optionally send it to Telegram."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import subprocess
import sys
from typing import Any

ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.config_manager import (  # noqa: E402
    AppConfig,
    format_caption,
    load_config,
    load_env_into_os,
)
from src.telegram import send_poster  # noqa: E402


def render_poster(
    *,
    date: str | None = None,
    width: int | None = None,
    quality: str | None = None,
    theme: str | None = None,
    save_svg: bool | None = None,
    out_path: str | None = None,
    phrase: int = 0,
    timeout: int = 120,
) -> dict[str, Any]:
    cmd = ["node", str(ROOT_DIR / "src" / "render-poster.mjs")]
    if date:
        cmd.extend(["--date", date])
    if width is not None:
        cmd.extend(["--width", str(width)])
    if quality:
        cmd.extend(["--quality", quality])
    if theme:
        cmd.extend(["--theme", theme])
    if save_svg is True:
        cmd.append("--save-svg")
    elif save_svg is False:
        cmd.append("--no-svg")
    if out_path:
        cmd.extend(["--out", out_path])
    if phrase:
        cmd.extend(["--phrase", str(phrase)])

    child_env = {k: v for k, v in os.environ.items() if not k.startswith("TELEGRAM_")}
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(ROOT_DIR),
            env=child_env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"Poster render timed out after {timeout}s") from exc
    stdout = proc.stdout.strip()
    stderr = proc.stderr.strip()

    if proc.returncode != 0:
        err_msg = stderr or stdout or f"Poster render failed with exit code {proc.returncode}"
        try:
            parsed_err = json.loads(stderr or stdout)
            if isinstance(parsed_err, dict):
                err_msg = parsed_err.get("error", err_msg)
        except (json.JSONDecodeError, TypeError):
            pass
        raise RuntimeError(err_msg)

    try:
        return json.loads(stdout.splitlines()[-1])
    except Exception as exc:
        raise RuntimeError(f"Failed to parse render output: {stdout[:200]}") from exc


def render_and_send(
    *,
    date: str | None = None,
    width: int | None = None,
    quality: str | None = None,
    theme: str | None = None,
    save_svg: bool | None = None,
    send: bool = True,
    caption_override: str | None = None,
    cfg: AppConfig | None = None,
    override_env: bool = False,
) -> dict[str, Any]:
    load_env_into_os(override=override_env)
    cfg = cfg or load_config()
    render_timeout = max(
        120,
        cfg.network.timeout_seconds * cfg.network.retries
        + cfg.network.retry_delay_seconds * max(0, cfg.network.retries - 1)
        + 60,
    )
    render_res = render_poster(
        date=date,
        width=width,
        quality=quality,
        theme=theme,
        save_svg=save_svg,
        timeout=render_timeout,
    )
    caption = (
        caption_override
        if caption_override is not None
        else format_caption(cfg.telegram.caption_template, render_res, cfg)
    )
    result: dict[str, Any] = {
        "ok": True,
        "render": render_res,
        "caption": caption,
    }
    if send:
        token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
        chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
        if not token or not chat_id:
            raise RuntimeError("TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID is not configured in .env")
        tg_res = send_poster(
            chat_id,
            render_res["png"],
            caption=caption,
            send_mode=cfg.telegram.send_mode,
            disable_notification=cfg.telegram.disable_notification,
            parse_mode=cfg.telegram.parse_mode,
            token=token,
        )
        result["telegram"] = tg_res
        if not tg_res.get("ok"):
            raise RuntimeError(tg_res.get("description") or "Failed to send poster to Telegram")
    return result


def _parse_width(value: str) -> int:
    width = int(value)
    if width < 600 or width > 6000:
        raise argparse.ArgumentTypeError("Output width must be between 600 and 6000 pixels")
    return width


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render Persian weather poster and optionally send via Telegram.")
    parser.add_argument("--date", default=os.environ.get("POSTER_DATE") or None, help="Target date (YYYY-MM-DD)")
    parser.add_argument("--width", type=_parse_width, default=None, help="Override output width in pixels (600-6000)")
    parser.add_argument("--quality", choices=["low", "medium", "high", "ultra"], default=None, help="Quality preset")
    parser.add_argument(
        "--theme",
        choices=["auto", "clear", "partly", "cloud", "fog", "rain", "snow", "storm"],
        default=None,
        help="Override poster theme",
    )
    svg_group = parser.add_mutually_exclusive_group()
    svg_group.add_argument("--save-svg", dest="save_svg", action="store_true", default=None, help="Save SVG alongside PNG")
    svg_group.add_argument("--no-svg", dest="save_svg", action="store_false", help="Disable SVG output")
    parser.add_argument("--send", action="store_true", help="Send rendered poster to Telegram")
    parser.add_argument("--caption", default=os.environ.get("POSTER_CAPTION") or None, help="Override Telegram caption")
    args = parser.parse_args(argv)

    try:
        res = render_and_send(
            date=args.date,
            width=args.width,
            quality=args.quality,
            theme=args.theme,
            save_svg=args.save_svg,
            send=args.send,
            caption_override=args.caption,
        )
        print(json.dumps(res, ensure_ascii=False))
        return 0
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
