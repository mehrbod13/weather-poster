#!/usr/bin/env python3
"""Telegram Bot API helper with safe .env loading and structured error handling.

The bot token is read from TELEGRAM_BOT_TOKEN (or local .env).
Never pass the token as a CLI argument or print it to logs.
"""

from __future__ import annotations

import http.client
import json
import mimetypes
import os
import pathlib
import re
import ssl
import sys
import urllib.error
import urllib.request
import uuid
from typing import Any

ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.config_manager import BOT_TOKEN_RE, load_env_into_os  # noqa: E402

_METHOD_RE = re.compile(r"^[A-Za-z][A-Za-z0-9]+$")


def _scrub_token(text: str, token: str) -> str:
    if not text:
        return ""
    if token:
        text = text.replace(token, "[REDACTED]")
    return text


def _escape_multipart_name(name: str) -> str:
    cleaned = name.replace("\r", "").replace("\n", "").replace("\0", "")
    return cleaned.replace("\\", "\\\\").replace('"', '\\"')

CHAT_TYPE_LABELS = {
    "private": "چت شخصی",
    "group": "گروه",
    "supergroup": "سوپرگروه",
    "channel": "کانال",
}


def call(
    method: str,
    *,
    token: str | None = None,
    fields: dict[str, Any] | None = None,
    photo: str | pathlib.Path | None = None,
    document: str | pathlib.Path | None = None,
    file_bytes: bytes | None = None,
    timeout: int = 60,
) -> dict[str, Any]:
    if not _METHOD_RE.fullmatch(method or ""):
        return {"ok": False, "error_code": 400, "description": "Invalid Telegram API method name"}

    if token is None:
        load_env_into_os()
        token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    else:
        token = token.strip()
    if not token:
        return {"ok": False, "error_code": 401, "description": "TELEGRAM_BOT_TOKEN is not configured"}
    if not BOT_TOKEN_RE.fullmatch(token):
        return {"ok": False, "error_code": 400, "description": "Invalid Telegram bot token format"}

    url = f"https://api.telegram.org/bot{token}/{method}"
    data: bytes | None = None
    headers: dict[str, str] = {}
    upload = photo if photo is not None else document
    upload_field = "photo" if photo is not None else "document"

    if upload is not None:
        p = pathlib.Path(upload)
        if file_bytes is None and not p.is_file():
            return {"ok": False, "error_code": 404, "description": f"File not found: {p.name}"}
        payload_bytes = file_bytes if file_bytes is not None else p.read_bytes()
        safe_name = _escape_multipart_name(p.name)
        boundary = uuid.uuid4().hex
        body = bytearray()
        for k, v in (fields or {}).items():
            if v is None or v == "":
                continue
            val = "true" if v is True else "false" if v is False else str(v)
            body.extend(
                f'--{boundary}\r\nContent-Disposition: form-data; name="{_escape_multipart_name(str(k))}"\r\n\r\n{val}\r\n'.encode("utf-8")
            )
        ctype = mimetypes.guess_type(p.name)[0] or "image/png"
        body.extend(
            (
                f'--{boundary}\r\nContent-Disposition: form-data; '
                f'name="{upload_field}"; filename="{safe_name}"\r\n'
                f"Content-Type: {ctype}\r\n\r\n"
            ).encode("utf-8")
        )
        body.extend(payload_bytes)
        body.extend(f"\r\n--{boundary}--\r\n".encode("utf-8"))
        data = bytes(body)
        headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"
    elif fields is not None:
        clean_fields = {k: v for k, v in fields.items() if v is not None and v != ""}
        data = json.dumps(clean_fields).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            res = json.loads(r.read().decode("utf-8"))
            if isinstance(res, dict) and isinstance(res.get("description"), str):
                res["description"] = _scrub_token(res["description"], token)
            return res
    except urllib.error.HTTPError as e:
        try:
            res = json.loads(e.read().decode("utf-8"))
            if isinstance(res, dict) and isinstance(res.get("description"), str):
                res["description"] = _scrub_token(res["description"], token)
            return res
        except Exception:
            return {"ok": False, "error_code": e.code, "description": f"Telegram HTTP error {e.code}"}
    except urllib.error.URLError as e:
        reason = _scrub_token(str(e.reason), token)
        return {"ok": False, "error_code": 503, "description": f"Telegram connection error: {reason}"}
    except TimeoutError:
        return {"ok": False, "error_code": 504, "description": "Telegram request timed out"}
    except (http.client.HTTPException, ssl.SSLError, UnicodeDecodeError, ValueError, OSError):
        return {"ok": False, "error_code": 502, "description": "Network error or invalid response from Telegram"}


def _format_chat_record(c: dict[str, Any], update_id: int = 0) -> dict[str, Any] | None:
    cid = c.get("id")
    if cid is None:
        return None
    ctype = c.get("type") or ("private" if isinstance(cid, int) and cid > 0 else "group")
    full_name = " ".join(part for part in (c.get("first_name"), c.get("last_name")) if part).strip()
    username = (c.get("username") or "").strip()
    title = (c.get("title") or "").strip() or full_name or (f"@{username}" if username else str(cid))
    return {
        "id": cid,
        "type": ctype,
        "type_fa": CHAT_TYPE_LABELS.get(ctype, ctype),
        "title": title,
        "username": username,
        "_last_update_id": update_id,
    }


def chats_from_updates(updates: dict[str, Any] | list[dict[str, Any]]) -> list[dict[str, Any]]:
    raw_list = updates if isinstance(updates, list) else (updates.get("result") or [])
    chats: dict[Any, dict[str, Any]] = {}

    for u in raw_list:
        if not isinstance(u, dict):
            continue
        uid = int(u.get("update_id") or 0)
        candidates: list[dict[str, Any]] = []

        for key in (
            "message",
            "edited_message",
            "channel_post",
            "edited_channel_post",
            "my_chat_member",
            "chat_member",
            "chat_join_request",
            "business_message",
            "edited_business_message",
            "message_reaction",
        ):
            obj = u.get(key)
            if isinstance(obj, dict):
                if isinstance(obj.get("chat"), dict):
                    candidates.append(obj["chat"])
                # Also capture private user chat if present in from + private context
                if key in ("message", "edited_message", "chat_join_request") and isinstance(obj.get("from"), dict):
                    frm = obj["from"]
                    if not frm.get("is_bot") and isinstance(obj.get("chat"), dict) and obj["chat"].get("type") == "private":
                        candidates.append({**frm, "type": "private"})

        cb = u.get("callback_query")
        if isinstance(cb, dict):
            if isinstance(cb.get("message"), dict) and isinstance(cb["message"].get("chat"), dict):
                candidates.append(cb["message"]["chat"])
            elif isinstance(cb.get("from"), dict) and not cb["from"].get("is_bot"):
                candidates.append({**cb["from"], "type": "private"})

        for c in candidates:
            rec = _format_chat_record(c, uid)
            if rec is not None:
                prev = chats.get(rec["id"])
                if prev is None or rec["_last_update_id"] >= prev["_last_update_id"]:
                    chats[rec["id"]] = rec

    ordered = sorted(chats.values(), key=lambda x: x["_last_update_id"], reverse=True)
    for item in ordered:
        item.pop("_last_update_id", None)
    return ordered


def discover_chats(token: str | None = None, timeout: int = 15) -> dict[str, Any]:
    """Fetch recent updates across all chat types.

    Note: when more than 100 updates are queued on Telegram's servers, paging
    with ``offset`` permanently acknowledges earlier updates for this bot.
    """
    allowed = [
        "message",
        "edited_message",
        "channel_post",
        "edited_channel_post",
        "my_chat_member",
        "chat_member",
        "callback_query",
        "chat_join_request",
        "business_message",
        "edited_business_message",
        "message_reaction",
    ]
    all_updates: list[dict[str, Any]] = []
    offset: int | None = None

    for _ in range(5):
        fields: dict[str, Any] = {"limit": 100, "timeout": 0, "allowed_updates": allowed}
        if offset is not None:
            fields["offset"] = offset
        res = call("getUpdates", token=token, fields=fields, timeout=timeout)
        if not res.get("ok"):
            desc = res.get("description") or "Failed to fetch chats from Telegram"
            if res.get("error_code") == 409 or "webhook" in desc.lower():
                desc = "Webhook is active for this bot; disable the webhook before calling getUpdates."
            return {"ok": False, "error_code": res.get("error_code", 400), "description": desc, "chats": []}

        batch = res.get("result") or []
        all_updates.extend(batch)
        if len(batch) < 100:
            break
        last_id = batch[-1].get("update_id")
        if last_id is None:
            break
        offset = int(last_id) + 1

    return {
        "ok": True,
        "update_count": len(all_updates),
        "chats": chats_from_updates(all_updates),
    }


def send_poster(
    chat_id: str,
    png_path: str | pathlib.Path,
    *,
    caption: str = "",
    send_mode: str = "document",
    disable_notification: bool = False,
    parse_mode: str = "",
    token: str | None = None,
) -> dict[str, Any]:
    fields: dict[str, Any] = {
        "chat_id": chat_id,
        "disable_notification": disable_notification,
    }
    if caption:
        fields["caption"] = caption
    if parse_mode:
        fields["parse_mode"] = parse_mode

    if send_mode == "photo":
        return call("sendPhoto", token=token, fields=fields, photo=png_path)
    if send_mode == "both":
        p = pathlib.Path(png_path)
        if not p.is_file():
            return {"ok": False, "error_code": 404, "description": f"File not found: {p.name}"}
        img_bytes = p.read_bytes()
        r_photo = call("sendPhoto", token=token, fields=fields, photo=p, file_bytes=img_bytes)
        doc_fields = {"chat_id": chat_id, "disable_notification": disable_notification}
        r_doc = call("sendDocument", token=token, fields=doc_fields, document=p, file_bytes=img_bytes)
        return {
            "ok": bool(r_photo.get("ok") and r_doc.get("ok")),
            "photo": r_photo,
            "document": r_doc,
            "description": r_photo.get("description") or r_doc.get("description"),
        }
    return call("sendDocument", token=token, fields=fields, document=png_path)


def _extract_flags(args: list[str]) -> tuple[list[str], bool, str]:
    pos: list[str] = []
    silent = False
    parse_mode = ""
    i = 0
    while i < len(args):
        if args[i] == "--silent":
            silent = True
        elif args[i] == "--parse-mode":
            if i + 1 >= len(args):
                raise ValueError("--parse-mode requires a value")
            parse_mode = args[i + 1]
            i += 1
        else:
            pos.append(args[i])
        i += 1
    return pos, silent, parse_mode


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    cmd = argv[0]
    try:
        pos, silent, parse_mode = _extract_flags(argv[1:])
    except ValueError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2

    if cmd == "get-me":
        res = call("getMe")
        print(json.dumps(res, ensure_ascii=False))
        return 0 if res.get("ok") else 1
    if cmd == "get-updates":
        res = discover_chats()
        print(json.dumps(res, ensure_ascii=False))
        return 0 if res.get("ok") else 1
    if cmd == "find-chat" and pos:
        title = pos[0]
        res = discover_chats()
        all_chats = res.get("chats") or []
        found = [
            c
            for c in all_chats
            if title.lower() in (c.get("title") or "").lower()
            or title.lower() in (c.get("username") or "").lower()
        ]
        print(
            json.dumps(
                {
                    "ok": res.get("ok"),
                    "description": res.get("description"),
                    "found": found,
                    "all_chats": all_chats,
                },
                ensure_ascii=False,
            )
        )
        return 0 if res.get("ok") else 1
    if cmd in ("send-photo", "send-document") and len(pos) >= 2:
        mode = "photo" if cmd == "send-photo" else "document"
        caption = pos[2] if len(pos) > 2 else ""
        res = send_poster(
            pos[0],
            pos[1],
            caption=caption,
            send_mode=mode,
            disable_notification=silent,
            parse_mode=parse_mode,
        )
        print(json.dumps(res, ensure_ascii=False))
        return 0 if res.get("ok") else 1
    if cmd == "send-message" and len(pos) >= 2:
        fields: dict[str, Any] = {
            "chat_id": pos[0],
            "text": pos[1],
            "disable_notification": silent,
        }
        if parse_mode:
            fields["parse_mode"] = parse_mode
        res = call("sendMessage", fields=fields)
        print(json.dumps(res, ensure_ascii=False))
        return 0 if res.get("ok") else 1

    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
