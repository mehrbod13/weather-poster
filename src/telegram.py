#!/usr/bin/env python3
"""Telegram Bot API helper with safe .env loading and structured error handling.

The bot token is read from TELEGRAM_BOT_TOKEN (or local .env).
Never pass the token as a CLI argument or print it to logs.
"""

from __future__ import annotations

import json
import mimetypes
import os
import pathlib
import sys
import urllib.error
import urllib.request
import uuid
from typing import Any

ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent

CHAT_TYPE_LABELS = {
    "private": "چت شخصی",
    "group": "گروه",
    "supergroup": "سوپرگروه",
    "channel": "کانال",
}


def _load_dotenv_fallback() -> None:
    env_file = ROOT_DIR / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and not os.environ.get(k):
            os.environ[k] = v


def call(
    method: str,
    *,
    token: str | None = None,
    fields: dict[str, Any] | None = None,
    photo: str | pathlib.Path | None = None,
    document: str | pathlib.Path | None = None,
    timeout: int = 60,
) -> dict[str, Any]:
    if token is None:
        _load_dotenv_fallback()
        token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        return {"ok": False, "error_code": 401, "description": "TELEGRAM_BOT_TOKEN تنظیم نشده است"}

    url = f"https://api.telegram.org/bot{token}/{method}"
    data: bytes | None = None
    headers: dict[str, str] = {}
    upload = photo if photo is not None else document
    upload_field = "photo" if photo is not None else "document"

    if upload is not None:
        p = pathlib.Path(upload)
        if not p.exists():
            return {"ok": False, "error_code": 404, "description": f"فایل پیدا نشد: {p}"}
        boundary = uuid.uuid4().hex
        body = bytearray()
        for k, v in (fields or {}).items():
            if v is None or v == "":
                continue
            val = "true" if v is True else "false" if v is False else str(v)
            body.extend(
                f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{val}\r\n'.encode("utf-8")
            )
        ctype = mimetypes.guess_type(p.name)[0] or "image/png"
        body.extend(
            (
                f'--{boundary}\r\nContent-Disposition: form-data; '
                f'name="{upload_field}"; filename="{p.name}"\r\n'
                f"Content-Type: {ctype}\r\n\r\n"
            ).encode("utf-8")
        )
        body.extend(p.read_bytes())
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
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read().decode("utf-8"))
        except Exception:
            return {"ok": False, "error_code": e.code, "description": f"خطای HTTP {e.code}"}
    except urllib.error.URLError as e:
        return {"ok": False, "error_code": 503, "description": f"خطای اتصال به تلگرام: {e.reason}"}
    except TimeoutError:
        return {"ok": False, "error_code": 504, "description": "مهلت اتصال به تلگرام به پایان رسید"}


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
    """Fetch recent updates across all chat types (including private chats) without missing newer pages."""
    allowed = [
        "message",
        "edited_message",
        "channel_post",
        "edited_channel_post",
        "my_chat_member",
        "chat_member",
        "callback_query",
        "chat_join_request",
    ]
    all_updates: list[dict[str, Any]] = []
    offset: int | None = None

    for _ in range(5):
        fields: dict[str, Any] = {"limit": 100, "timeout": 0, "allowed_updates": allowed}
        if offset is not None:
            fields["offset"] = offset
        res = call("getUpdates", token=token, fields=fields, timeout=timeout)
        if not res.get("ok"):
            desc = res.get("description") or "دریافت لیست چت‌ها ناموفق بود"
            if res.get("error_code") == 409 or "webhook" in desc.lower():
                desc = "برای این ربات Webhook فعال است و getUpdates کار نمی‌کند. ابتدا Webhook را غیرفعال کنید."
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
        r_photo = call("sendPhoto", token=token, fields=fields, photo=png_path)
        doc_fields = {"chat_id": chat_id, "disable_notification": disable_notification}
        r_doc = call("sendDocument", token=token, fields=doc_fields, document=png_path)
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
        elif args[i] == "--parse-mode" and i + 1 < len(args):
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
    pos, silent, parse_mode = _extract_flags(argv[1:])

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
