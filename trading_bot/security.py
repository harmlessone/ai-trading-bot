import hashlib
import hmac
from collections import defaultdict, deque
from dataclasses import dataclass
from threading import Lock
from time import monotonic

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp, Receive, Scope, Send


@dataclass(frozen=True)
class RateLimitDecision:
    allowed: bool
    remaining: int
    retry_after_seconds: int


class RequestSizeLimitMiddleware:
    def __init__(self, app: ASGIApp, *, max_bytes: int):
        self._app = app
        self._max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return
        headers = dict(scope.get("headers", []))
        raw_length = headers.get(b"content-length")
        if raw_length:
            try:
                too_large = int(raw_length) > self._max_bytes
            except ValueError:
                too_large = True
            if too_large:
                response = Response(
                    '{"detail":"Request body is too large"}',
                    status_code=413,
                    media_type="application/json",
                )
                await response(scope, receive, send)
                return
        await self._app(scope, receive, send)


class InMemoryRateLimiter:
    def __init__(self, *, limit: int, window_seconds: int, hash_key: str):
        self._limit = limit
        self._window = window_seconds
        self._hash_key = hash_key
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, identity: str) -> RateLimitDecision:
        key = hmac.new(
            self._hash_key.encode(), identity.encode(), hashlib.sha256
        ).hexdigest()
        now = monotonic()
        cutoff = now - self._window
        with self._lock:
            events = self._events[key]
            while events and events[0] <= cutoff:
                events.popleft()
            if len(events) >= self._limit:
                retry_after = max(1, int(self._window - (now - events[0])))
                return RateLimitDecision(False, 0, retry_after)
            events.append(now)
            return RateLimitDecision(True, self._limit - len(events), 0)


def valid_api_key(request: Request, expected: str | None) -> bool:
    if expected is None:
        return True
    supplied = request.headers.get("x-api-key", "")
    authorization = request.headers.get("authorization", "")
    if authorization.lower().startswith("bearer "):
        supplied = authorization[7:].strip()
    return hmac.compare_digest(supplied, expected)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)
        response.headers["Content-Security-Policy"] = (
            "default-src 'none'; frame-ancestors 'none'; base-uri 'none'"
        )
        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=(), payment=()"
        )
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        if request.url.scheme == "https":
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains"
            )
        return response
