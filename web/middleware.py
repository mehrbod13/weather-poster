"""Host allowlist, CSRF origin checks, and optional bearer authentication."""

from __future__ import annotations

import hmac
import os
import urllib.parse

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}


def get_configured_host() -> str:
    return os.environ.get("WEB_HOST", "127.0.0.1").strip()


def is_loopback_host(host: str | None = None) -> bool:
    target = get_configured_host() if host is None else host
    return target in LOOPBACK_HOSTS


def configure_security_middleware(app: FastAPI) -> None:
    configured_host = get_configured_host()
    allowed_hosts = ["127.0.0.1", "localhost", "::1", "testserver"]
    if configured_host and configured_host not in ("0.0.0.0", "::") and configured_host not in allowed_hosts:
        allowed_hosts.append(configured_host)
    elif configured_host in ("0.0.0.0", "::"):
        allowed_hosts = ["*"]

    if allowed_hosts != ["*"]:
        app.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed_hosts)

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
                allowed_origins = LOOPBACK_HOSTS | ({req_host} if req_host else set())
                if origin_host not in allowed_origins:
                    return JSONResponse({"detail": "مبدأ درخواست (Origin) مجاز نیست"}, status_code=403)

        return await call_next(request)
