"""Pakistan investigation demo scenarios for LangGraph walkthroughs."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4


@dataclass(frozen=True)
class DemoScenario:
    scenario_id: str
    name: str
    description: str
    channel: str
    expected_risk_indicators: tuple[str, ...]
    expected_rules: tuple[str, ...]
    notes: str


DEMO_SCENARIOS: dict[str, DemoScenario] = {
    "S1": DemoScenario(
        scenario_id="S1",
        name="sim_swap_ato",
        description="SIM swap / account takeover: OTP failures, new device, sudden transfers",
        channel="raast_p2p",
        expected_risk_indicators=("failed_auth_then_success", "new_device", "velocity_burst_15m"),
        expected_rules=("OTP_FAIL_THEN_TXN", "NEW_DEVICE_HIGH_AMT", "VEL_BURST_15M"),
        notes="High-signal ATO path for HITL review demos.",
    ),
    "S2": DemoScenario(
        scenario_id="S2",
        name="phishing_unauthorized",
        description="Phishing-related unauthorized activity: new beneficiary, odd hour, atypical channel",
        channel="ibft",
        expected_risk_indicators=("new_beneficiary",),
        expected_rules=("NEW_BENEFICIARY_RAAST",),
        notes="IBFT / new beneficiary emphasis.",
    ),
    "S4": DemoScenario(
        scenario_id="S4",
        name="rapid_successive_transfers",
        description="Rapid successive Raast/IBFT transfers in a short window",
        channel="raast_p2p",
        expected_risk_indicators=("velocity_burst_15m", "high_beneficiary_count_24h"),
        expected_rules=("VEL_BURST_15M", "MULE_FAN_OUT"),
        notes="Velocity / fan-out correlation demo.",
    ),
    "S7": DemoScenario(
        scenario_id="S7",
        name="new_device_access",
        description="First-seen device followed by material payment",
        channel="mobile_banking",
        expected_risk_indicators=("new_device",),
        expected_rules=("NEW_DEVICE_HIGH_AMT",),
        notes="Device-first investigation path.",
    ),
    "A0": DemoScenario(
        scenario_id="A0",
        name="ambiguous_insufficient_evidence",
        description="Unusual but weak signals — useful for inconclusive / more-investigation loops",
        channel="raast_p2p",
        expected_risk_indicators=(),
        expected_rules=("CONFLICT_LOW_ML_HIGH_RULE",),
        notes="Forces gap analysis and optional additional_investigation routing.",
    ),
}


def list_demo_scenarios() -> list[dict[str, Any]]:
    return [
        {
            **asdict(s),
            "expected_risk_indicators": list(s.expected_risk_indicators),
            "expected_rules": list(s.expected_rules),
        }
        for s in DEMO_SCENARIOS.values()
    ]


def build_demo_transaction_payload(scenario_id: str) -> dict[str, Any]:
    """Build a synthetic transaction_data dict suitable for InvestigationContext."""
    scenario = DEMO_SCENARIOS.get(scenario_id)
    if scenario is None:
        raise KeyError(f"Unknown demo scenario: {scenario_id}")

    txn_id = str(uuid4())
    cust_id = str(uuid4())
    amount = 185000 if scenario_id != "A0" else 22000
    ml_score = 92 if scenario_id != "A0" else 55

    return {
        "scenario_id": scenario.scenario_id,
        "transaction_id": txn_id,
        "customer_id": cust_id,
        "transaction_data": {
            "transaction_reference": f"DEMO-{scenario.scenario_id}-{txn_id[:8]}",
            "amount_pkr": amount,
            "currency": "PKR",
            "transaction_channel": scenario.channel,
            "payment_rail": "raast" if "raast" in scenario.channel else "1link",
            "transaction_type": "transfer",
            "source_ip": "198.51.100.66" if scenario_id in {"S1", "S2"} else "203.0.113.10",
            "device_fingerprint": "dev_new" if scenario_id in {"S1", "S7"} else "dev_known",
            "beneficiary_account_ref": "PK00NEW" if scenario_id in {"S1", "S2", "S4"} else "PK00KNOWN",
            "beneficiary_first_seen": 1 if scenario_id in {"S1", "S2", "S4"} else 0,
            "timestamp": datetime(2026, 3, 12, 22, 15, tzinfo=UTC).isoformat(),
            "city": "Karachi",
        },
        "ml_prediction": {
            "risk_score": ml_score,
            "fraud_probability": ml_score / 100.0,
            "model_artifact": "demo_stub",
        },
        "expected_risk_indicators": list(scenario.expected_risk_indicators),
        "expected_rules": list(scenario.expected_rules),
    }
