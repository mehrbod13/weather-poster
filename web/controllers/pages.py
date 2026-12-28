"""HTML page routes."""

from __future__ import annotations

import pathlib

from fastapi import APIRouter
from fastapi.responses import FileResponse

router = APIRouter(tags=["pages"])

TEMPLATES_DIR = pathlib.Path(__file__).resolve().parent.parent / "templates"


@router.get("/")
def index():
    return FileResponse(TEMPLATES_DIR / "index.html")
