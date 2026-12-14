"""Threat intelligence provider protocol."""

from __future__ import annotations

from typing import Any, Protocol


class ThreatIntelProvider(Protocol):
    name: str

    def lookup_ip(self, ip_address: str) -> dict[str, Any]:
        """Return reputation payload. Never invent live intel when unavailable."""
        ...
