"""System status endpoints."""

from fastapi import APIRouter
from sqlalchemy import text

from app.core.config import get_settings
from app.core.deps import DbSession, RequireAdmin
from app.database.redis_client import ping_redis
from app.observability.otel import otel_enabled
from app.schemas.common import SystemStatusOut

router = APIRouter()


@router.get("/status", response_model=SystemStatusOut)
def system_status(db: DbSession, _: RequireAdmin) -> SystemStatusOut:
    settings = get_settings()
    database_ok = False
    try:
        db.execute(text("SELECT 1"))
        database_ok = True
    except Exception:
        database_ok = False
    return SystemStatusOut(
        app_env=settings.app_env,
        default_currency=settings.default_currency,
        str_auto_submit=settings.str_auto_submit,
        ml_default_artifact=settings.ml_default_artifact,
        llm_provider=settings.llm_provider,
        threat_intel_provider=settings.threat_intel_provider,
        investigation_risk_threshold=settings.investigation_risk_threshold,
        database_ok=database_ok,
        redis_ok=ping_redis(),
        otel_enabled=otel_enabled(),
        langsmith_tracing=bool(settings.langsmith_tracing and settings.langsmith_api_key),
        rate_limit_enabled=settings.rate_limit_enabled,
        prompt_injection_hardening=settings.prompt_injection_hardening,
    )
