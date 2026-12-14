"""Shared API schemas."""

from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class MessageOut(BaseModel):
    detail: str
    code: str | None = None
    correlation_id: str | None = None


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int = Field(ge=1)
    page_size: int = Field(ge=1, le=200)


class HealthOut(BaseModel):
    status: str
    app: str
    version: str


class ReadyOut(BaseModel):
    status: str
    database: bool
    redis: bool
    details: dict[str, Any] = Field(default_factory=dict)


class SystemStatusOut(BaseModel):
    app_env: str
    default_currency: str
    str_auto_submit: bool
    ml_default_artifact: str
    llm_provider: str
    threat_intel_provider: str
    investigation_risk_threshold: int
    database_ok: bool
    redis_ok: bool
    otel_enabled: bool = False
    langsmith_tracing: bool = False
    rate_limit_enabled: bool = True
    prompt_injection_hardening: bool = True
