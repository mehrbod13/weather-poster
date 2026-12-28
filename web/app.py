#!/usr/bin/env python3
"""FastAPI application entrypoint for the Weather Poster dashboard."""

from __future__ import annotations

import pathlib
import sys

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from web.controllers import ALL_ROUTERS  # noqa: E402
from web.middleware import configure_security_middleware  # noqa: E402
from web.services import ServiceError  # noqa: E402
from web.services.config_service import mask_token  # noqa: F401, E402
from web.services.poster_service import OUTPUT_DIR, safe_output_file  # noqa: F401, E402


def create_app() -> FastAPI:
    application = FastAPI(title="Weather Poster Dashboard", version="2.2.0")
    configure_security_middleware(application)

    @application.exception_handler(ServiceError)
    async def service_error_handler(_request: Request, exc: ServiceError):
        return JSONResponse({"detail": exc.message}, status_code=exc.status_code)

    fonts_dir = ROOT_DIR / "assets" / "fonts"
    if fonts_dir.exists():
        application.mount("/assets/fonts", StaticFiles(directory=str(fonts_dir)), name="fonts")

    for router in ALL_ROUTERS:
        application.include_router(router)

    return application


app = create_app()
