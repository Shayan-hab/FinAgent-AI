"""Labeled mock threat intelligence for local development."""

from __future__ import annotations

from typing import Any


class MockThreatIntelProvider:
    """
    Deterministic mock. Clearly labeled — not real AbuseIPDB/VirusTotal data.

    Known demo IPs can return elevated scores for scenarios; others are neutral.
    """

    name = "mock"

    # Demo-only synthetic indicators (documentation / seed scenarios)
    _DEMO_MALICIOUS = {
        "198.51.100.66": {
            "abuse_score": 85,
            "is_malicious": True,
            "categories": ["brute_force"],
            "is_vpn_or_proxy": False,
            "is_hosting": False,
        },
        "203.0.113.99": {
            "abuse_score": 40,
            "is_malicious": False,
            "categories": [],
            "is_vpn_or_proxy": True,
            "is_hosting": False,
        },
    }

    def lookup_ip(self, ip_address: str) -> dict[str, Any]:
        demo = self._DEMO_MALICIOUS.get(ip_address)
        if demo:
            return {
                "provider": self.name,
                "labeled_mock": True,
                "ip": ip_address,
                "status": "ok",
                **demo,
                "note": "MOCK threat intelligence for FinAgent-AI demos — not a live TI feed.",
            }
        return {
            "provider": self.name,
            "labeled_mock": True,
            "ip": ip_address,
            "status": "ok",
            "abuse_score": 0,
            "is_malicious": False,
            "categories": [],
            "is_vpn_or_proxy": False,
            "is_hosting": False,
            "note": "MOCK threat intelligence — no malicious indicators for this IP.",
        }
