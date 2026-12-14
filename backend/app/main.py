"""FastAPI application entrypoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app import __version__
from app.api.v1 import api_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.core.middleware import (
    CorrelationIdMiddleware,
    RateLimitMiddleware,
    SecurityHeadersMiddleware,
)
from app.database.redis_client import ping_redis
from app.database.session import SessionLocal
from app.observability import configure_langsmith, instrument_app, shutdown_otel
from app.schemas.common import HealthOut, ReadyOut


@asynccontextmanager
async def lifespan(application: FastAPI):
    configure_logging()
    configure_langsmith()
    instrument_app(application)
    yield
    shutdown_otel()


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title=settings.app_name,
        version=__version__,
        description=(
            "Pakistan-calibrated fraud investigation platform. "
            "STR drafts are preparation-only and never auto-submitted to FMU. "
            "Not an SBP/FMU-approved product."
        ),
        lifespan=lifespan,
    )
    # Starlette applies middleware in reverse add order (last added = outermost).
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.add_middleware(SecurityHeadersMiddleware)
    application.add_middleware(RateLimitMiddleware)
    application.add_middleware(CorrelationIdMiddleware)

    application.include_router(api_router, prefix=settings.api_v1_prefix)

    @application.get("/health", response_model=HealthOut, tags=["system"])
    def health() -> HealthOut:
        return HealthOut(status="ok", app=settings.app_name, version=__version__)

    @application.get("/ready", response_model=ReadyOut, tags=["system"])
    def ready() -> ReadyOut:
        db_ok = False
        db_error = None
        try:
            with SessionLocal() as db:
                db.execute(text("SELECT 1"))
                db_ok = True
        except Exception as exc:  # noqa: BLE001 — readiness must not crash
            db_error = str(exc)
        redis_ok = ping_redis()
        status = "ready" if db_ok and redis_ok else "not_ready"
        return ReadyOut(
            status=status,
            database=db_ok,
            redis=redis_ok,
            details={"database_error": db_error} if db_error else {},
        )

    return application


app = create_app()
