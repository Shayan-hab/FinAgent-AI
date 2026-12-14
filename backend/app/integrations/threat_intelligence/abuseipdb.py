"""AbuseIPDB adapter — requires API key; otherwise reports unavailable."""

from __future__ import annotations

import os
from typing import Any

import httpx


class AbuseIPDBProvider:
    name = "abuseipdb"

    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key or os.getenv("ABUSEIPDB_API_KEY") or ""

    def lookup_ip(self, ip_address: str) -> dict[str, Any]:
        if not self.api_key:
            return {
                "provider": self.name,
                "labeled_mock": False,
                "ip": ip_address,
                "status": "unavailable",
                "reason": "ABUSEIPDB_API_KEY not configured",
                "note": "No live lookup performed. Configure key or use THREAT_INTEL_PROVIDER=mock.",
            }
        try:
            response = httpx.get(
                "https://api.abuseipdb.com/api/v2/check",
                headers={"Key": self.api_key, "Accept": "application/json"},
                params={"ipAddress": ip_address, "maxAgeInDays": 90},
                timeout=10.0,
            )
            response.raise_for_status()
            data = response.json().get("data", {})
            score = int(data.get("abuseConfidenceScore") or 0)
            return {
                "provider": self.name,
                "labeled_mock": False,
                "ip": ip_address,
                "status": "ok",
                "abuse_score": score,
                "is_malicious": score >= 75,
                "is_vpn_or_proxy": bool(data.get("usageType") == "Data Center/Web Hosting/Transit"),
                "is_hosting": "Data Center" in str(data.get("usageType") or ""),
                "country_code": data.get("countryCode"),
                "raw_summary": {
                    "usageType": data.get("usageType"),
                    "totalReports": data.get("totalReports"),
                },
            }
        except Exception as exc:  # noqa: BLE001 — surface as unavailable, do not invent
            return {
                "provider": self.name,
                "labeled_mock": False,
                "ip": ip_address,
                "status": "unavailable",
                "reason": str(exc),
                "note": "Live AbuseIPDB lookup failed; no fabricated reputation returned.",
            }
