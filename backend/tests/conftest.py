"""Shared pytest fixtures."""

from __future__ import annotations

import os

import pytest
from sqlalchemy import text

from app.core.config import get_settings
from app.core.rate_limit import reset_memory_rate_limits
from app.database.session import SessionLocal


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "e2e: end-to-end flow requiring Postgres + Redis + ML artifact")


@pytest.fixture(autouse=True)
def _clear_settings_cache():
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
    reset_memory_rate_limits()


def postgres_ready() -> bool:
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


def ml_artifact_ready() -> bool:
    from app.ml.model_registry import artifact_exists

    settings = get_settings()
    return artifact_exists(settings.ml_default_artifact)


@pytest.fixture
def e2e_env(monkeypatch: pytest.MonkeyPatch):
    """Relax rate limits and investigation threshold for deterministic E2E."""
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "false")
    monkeypatch.setenv("INVESTIGATION_RISK_THRESHOLD", "1")
    monkeypatch.setenv("PROMPT_INJECTION_HARDENING", "true")
    get_settings.cache_clear()
    reset_memory_rate_limits()
    yield
    get_settings.cache_clear()


requires_e2e_stack = pytest.mark.skipif(
    not postgres_ready() or not ml_artifact_ready(),
    reason="E2E requires reachable Postgres and ML artifact (pk_ops_xgb_v1)",
)
