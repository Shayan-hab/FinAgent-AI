"""Optional OpenTelemetry instrumentation for FastAPI."""

from __future__ import annotations

import logging
from typing import Any

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_provider: Any = None


def otel_enabled() -> bool:
    settings = get_settings()
    return bool(settings.otel_enabled and settings.otel_exporter_otlp_endpoint)


def instrument_app(app: Any) -> bool:
    """
    Instrument FastAPI with OTLP HTTP exporter when configured.
    Returns True if instrumentation was applied.
    """
    global _provider
    settings = get_settings()
    if not otel_enabled():
        logger.info("otel_disabled")
        return False

    try:
        from opentelemetry import trace
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor
    except ImportError as exc:
        logger.warning("otel_packages_missing error=%s", exc)
        return False

    resource = Resource.create(
        {
            "service.name": settings.otel_service_name,
            "service.version": getattr(app, "version", "unknown"),
            "deployment.environment": settings.app_env,
        }
    )
    provider = TracerProvider(resource=resource)
    exporter = OTLPSpanExporter(endpoint=settings.otel_exporter_otlp_endpoint)
    provider.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(provider)
    FastAPIInstrumentor.instrument_app(app, excluded_urls="health,ready")
    _provider = provider
    logger.info(
        "otel_instrumented service=%s endpoint=%s",
        settings.otel_service_name,
        settings.otel_exporter_otlp_endpoint,
    )
    return True


def shutdown_otel() -> None:
    global _provider
    if _provider is not None:
        try:
            _provider.shutdown()
        except Exception as exc:  # noqa: BLE001
            logger.warning("otel_shutdown_failed error=%s", exc)
        _provider = None


def get_tracer(name: str = "finagent"):
    if not otel_enabled():
        return None
    try:
        from opentelemetry import trace

        return trace.get_tracer(name)
    except Exception:  # noqa: BLE001
        return None
