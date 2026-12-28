"""FastAPI route controllers for the Weather Poster dashboard."""

from __future__ import annotations

from web.controllers.cities import router as cities_router
from web.controllers.config import router as config_router
from web.controllers.pages import router as pages_router
from web.controllers.posters import router as posters_router
from web.controllers.telegram import router as telegram_router

ALL_ROUTERS = (
    pages_router,
    config_router,
    cities_router,
    telegram_router,
    posters_router,
)
