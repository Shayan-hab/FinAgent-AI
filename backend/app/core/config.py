"""Application settings loaded from environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # Prefer repo-root .env when running from backend/
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "FinAgent-AI"
    app_env: Literal["development", "staging", "production", "test"] = "development"
    log_level: str = "INFO"
    cors_origins: str = "http://localhost:5173"
    default_currency: str = "PKR"
    default_timezone: str = "Asia/Karachi"
    api_v1_prefix: str = "/api/v1"

    jwt_secret_key: str = Field(default="change-me-to-a-long-random-string")
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 30
    jwt_refresh_token_expire_days: int = 7
    password_hash_scheme: str = "argon2"

    postgres_host: str = "localhost"
    postgres_port: int = 5433
    postgres_db: str = "finagent"
    postgres_user: str = "finagent"
    postgres_password: str = "finagent_dev_password"
    database_url: str | None = None

    redis_url: str = "redis://localhost:6379/0"

    investigation_risk_threshold: int = 70
    risk_low_max: int = 39
    risk_medium_max: int = 69
    risk_high_max: int = 84
    max_investigation_iterations: int = 2

    synthetic_seed: int = 42
    synthetic_generator_version: str = "pk_v1"

    ml_model_dir: str = "ml/artifacts"
    ml_primary_model: str = "xgboost"
    ml_default_artifact: str = "pk_ops_xgb_v1"
    ml_bank_id: str | None = None
    allow_dev_ml_fallback: bool = False

    llm_provider: str = "mock"
    threat_intel_provider: str = "mock"

    str_template_id: str = "pk_fmu_str_prep_v1"
    str_auto_submit: bool = False

    # Observability / security (Phase 9)
    otel_enabled: bool = False
    otel_service_name: str = "finagent-backend"
    otel_exporter_otlp_endpoint: str | None = None

    langsmith_tracing: bool = False
    langsmith_api_key: str | None = None
    langsmith_project: str = "finagent-ai"

    rate_limit_enabled: bool = True
    rate_limit_auth_per_minute: int = 20
    rate_limit_ingest_per_minute: int = 60
    rate_limit_api_per_minute: int = 300

    prompt_injection_hardening: bool = True

    @field_validator("str_auto_submit")
    @classmethod
    def never_auto_submit_str(cls, value: bool) -> bool:
        # Hard safety: application automation must not file with FMU.
        return False if value else False

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def sqlalchemy_database_url(self) -> str:
        if self.database_url:
            return self.database_url
        return (
            f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
