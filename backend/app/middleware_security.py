"""ASGI security headers + simple login rate limit helpers.

Caller: app.main (middleware) and routers/auth.py login (~L90+).
No prior middleware_security — Starlette BaseHTTPMiddleware only.
Reads Settings; writes response security headers + in-memory hit counters.
User: « fais les tet de securité et reparer notre solution au deploiemznt »
"""

from __future__ import annotations

import time
from collections import defaultdict, deque
from typing import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.config import settings


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault(
            "Permissions-Policy",
            "geolocation=(self), camera=(self), microphone=()",
        )
        if (settings.app_env or "").lower() == "prod":
            response.headers.setdefault(
                "Strict-Transport-Security",
                "max-age=31536000; includeSubDomains",
            )
        return response


_login_hits: dict[str, deque[float]] = defaultdict(deque)


def check_login_rate_limit(client_key: str) -> bool:
    """Return True if allowed. Sliding window per settings.login_rate_limit_per_min."""
    now = time.time()
    window = 60.0
    limit = max(1, int(settings.login_rate_limit_per_min))
    q = _login_hits[client_key]
    while q and now - q[0] > window:
        q.popleft()
    if len(q) >= limit:
        return False
    q.append(now)
    return True


def rate_limit_response() -> JSONResponse:
    return JSONResponse(
        status_code=429,
        content={
            "detail": "Trop de tentatives de connexion — réessayez plus tard."
        },
    )
