"""Poster render, Telegram send, and output archive controller."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from fastapi.responses import FileResponse

from web.schemas import RenderPayload, SendPayload
from web.services.poster_service import (
    list_output_files,
    remove_output_file,
    render_and_dispatch,
    render_poster_response,
    resolve_existing_output,
)

router = APIRouter(prefix="/api", tags=["posters"])


@router.post("/render")
def render_poster_endpoint(payload: RenderPayload) -> dict[str, Any]:
    return render_poster_response(payload.date, payload.preview, payload.phrase)


@router.post("/send")
def send_poster_endpoint(payload: SendPayload) -> dict[str, Any]:
    return render_and_dispatch(payload.date)


@router.get("/outputs")
def list_outputs() -> dict[str, Any]:
    return list_output_files()


@router.get("/output/{filename}")
def get_output_file(filename: str):
    target = resolve_existing_output(filename)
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


@router.delete("/output/{filename}")
def delete_output_file(filename: str) -> dict[str, Any]:
    return remove_output_file(filename)
