"""HTTP middleware: correlation IDs, security headers, rate limits, request logging."""

from __future__ import annotations

import logging
import time
import uuid
from collections.abc import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.core.config import get_settings
from app.core.masking import mask_mapping
from app.core.rate_limit import RateLimitExceeded, check_rate_limit

logger = logging.getLogger("finagent.request")


def _client_key(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client:
        return request.client.host
    return "unknown"


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        correlation_id = request.headers.get("X-Correlation-ID") or str(uuid.uuid4())
        request.state.correlation_id = correlation_id
        started = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
        response.headers["X-Correlation-ID"] = correlation_id
        logger.info(
            "request_completed",
            extra={
                "correlation_id": correlation_id,
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": elapsed_ms,
                "client": _client_key(request),
            },
        )
        return response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
        response.headers.setdefault("Cache-Control", "no-store")
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Apply tighter limits to auth and ingest paths."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        settings = get_settings()
        if not settings.rate_limit_enabled:
            return await call_next(request)

        path = request.url.path
        method = request.method.upper()
        client = _client_key(request)
        try:
            if method == "POST" and path.endswith("/auth/login"):
                check_rate_limit(
                    f"auth:login:{client}",
                    limit=settings.rate_limit_auth_per_minute,
                    window_seconds=60,
                )
            elif method == "POST" and path.endswith("/auth/refresh"):
                check_rate_limit(
                    f"auth:refresh:{client}",
                    limit=settings.rate_limit_auth_per_minute,
                    window_seconds=60,
                )
            elif method == "POST" and (
                path.endswith("/transactions") or path.endswith("/transactions/batch")
            ):
                check_rate_limit(
                    f"ingest:{client}",
                    limit=settings.rate_limit_ingest_per_minute,
                    window_seconds=60,
                )
            else:
                check_rate_limit(
                    f"api:{client}",
                    limit=settings.rate_limit_api_per_minute,
                    window_seconds=60,
                )
        except RateLimitExceeded as exc:
            logger.warning(
                "rate_limit_exceeded",
                extra=mask_mapping(
                    {
                        "path": path,
                        "client": client,
                        "limit": exc.limit,
                        "window_seconds": exc.window_seconds,
                    }
                ),
            )
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Rate limit exceeded. Please retry later.",
                    "retry_after": exc.retry_after,
                    "limit": exc.limit,
                    "window_seconds": exc.window_seconds,
                },
                headers={"Retry-After": str(exc.retry_after)},
            )
        return await call_next(request)
