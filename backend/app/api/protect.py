"""Protection for a public demo: a request limit, a size limit and safe browser headers.

The counts live in memory, which is enough for one small server. They start again when it restarts.
The real guard against a big AI bill is the daily spending cap in `app/agent/spend.py`.
"""

import os
import time
from collections import deque

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse

WINDOW_SECONDS = 60
MAX_BODY_BYTES = 20_000  # the longest complaint is 3,000 characters
MAX_VISITORS_TRACKED = 10_000

HEADERS = {
    "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; object-src 'none'; "
    "base-uri 'none'; form-action 'self'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}


class RateLimit:
    """Remembers the times of each address's requests in the last minute."""

    def __init__(self) -> None:
        self.seen: dict[str, deque[float]] = {}

    def allow(self, key: str, limit: int, now: float) -> bool:
        """Count this request, unless the address has used up its limit."""
        if len(self.seen) > MAX_VISITORS_TRACKED:
            self.seen = {k: t for k, t in self.seen.items() if t and t[-1] > now - WINDOW_SECONDS}
        times = self.seen.setdefault(key, deque())
        while times and times[0] <= now - WINDOW_SECONDS:
            times.popleft()
        if len(times) >= limit:
            return False
        times.append(now)
        return True


def _address(request: Request) -> str:
    """The visitor's address. Behind a hosting service it is the first one in X-Forwarded-For."""
    forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    return forwarded[:60] or (request.client.host if request.client else "unknown")


def _refuse(request: Request, limits: RateLimit) -> JSONResponse | None:
    if not request.url.path.startswith("/api/") or request.url.path == "/api/health":
        return None
    per_minute = int(os.environ.get("RATE_LIMIT_PER_MINUTE") or 240)
    if not limits.allow(_address(request), per_minute, time.monotonic()):
        return JSONResponse(
            {"detail": "Too many requests. Please wait a minute"}, 429, headers={"Retry-After": "60"}
        )
    if request.method == "POST":
        size = request.headers.get("content-length", "")
        if not size.isdigit():
            return JSONResponse({"detail": "The size of the request is missing"}, 411)
        if int(size) > MAX_BODY_BYTES:
            return JSONResponse({"detail": "This is too long. Please shorten the text"}, 413)
    return None


def protect(app: FastAPI) -> None:
    """Add the limits and headers to every answer."""
    limits = RateLimit()

    @app.middleware("http")
    async def guard(request: Request, call_next) -> Response:  # noqa: ANN001
        response = _refuse(request, limits) or await call_next(request)
        response.headers.update(HEADERS)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        if request.headers.get("x-forwarded-proto") == "https":
            response.headers["Strict-Transport-Security"] = "max-age=31536000"
        return response
