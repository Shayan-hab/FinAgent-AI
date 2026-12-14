"""Optional LangSmith tracing for LLM paths (disabled by default)."""

from __future__ import annotations

import logging
import os

from app.core.config import get_settings

logger = logging.getLogger(__name__)


def configure_langsmith() -> dict[str, str | bool]:
    """
    Set LangSmith env vars when enabled. No-op when disabled or key missing.
    Returns the effective status for /system/status.
    """
    settings = get_settings()
    status: dict[str, str | bool] = {
        "enabled": False,
        "project": settings.langsmith_project,
        "tracing": False,
    }
    if not settings.langsmith_tracing:
        os.environ.setdefault("LANGCHAIN_TRACING_V2", "false")
        return status

    if not settings.langsmith_api_key:
        logger.warning("langsmith_tracing_enabled_without_api_key")
        os.environ["LANGCHAIN_TRACING_V2"] = "false"
        return status

    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    os.environ["LANGCHAIN_API_KEY"] = settings.langsmith_api_key
    os.environ["LANGCHAIN_PROJECT"] = settings.langsmith_project
    status["enabled"] = True
    status["tracing"] = True
    logger.info("langsmith_tracing_configured project=%s", settings.langsmith_project)
    return status
