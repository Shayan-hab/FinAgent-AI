"""Non-secret settings view for admins."""

from fastapi import APIRouter

from app.core.config import get_settings
from app.core.deps import RequireAdmin

router = APIRouter()


@router.get("")
def get_settings_view(_: RequireAdmin) -> dict:
    settings = get_settings()
    return {
        "app_name": settings.app_name,
        "app_env": settings.app_env,
        "default_currency": settings.default_currency,
        "default_timezone": settings.default_timezone,
        "investigation_risk_threshold": settings.investigation_risk_threshold,
        "risk_bands": {
            "low_max": settings.risk_low_max,
            "medium_max": settings.risk_medium_max,
            "high_max": settings.risk_high_max,
        },
        "max_investigation_iterations": settings.max_investigation_iterations,
        "ml_default_artifact": settings.ml_default_artifact,
        "ml_primary_model": settings.ml_primary_model,
        "ml_bank_id": settings.ml_bank_id,
        "llm_provider": settings.llm_provider,
        "threat_intel_provider": settings.threat_intel_provider,
        "str_template_id": settings.str_template_id,
        "str_auto_submit": settings.str_auto_submit,
        "secrets_exposed": False,
        "note": "API keys and JWT secret are never returned.",
    }
