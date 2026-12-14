"""Threat intelligence adapters."""

from __future__ import annotations

from typing import Any

from app.core.config import get_settings
from app.integrations.threat_intelligence.abuseipdb import AbuseIPDBProvider
from app.integrations.threat_intelligence.mock_provider import MockThreatIntelProvider


def get_threat_intel_provider() -> Any:
    settings = get_settings()
    provider = (settings.threat_intel_provider or "mock").lower()
    if provider == "abuseipdb":
        return AbuseIPDBProvider()
    return MockThreatIntelProvider()
