"""Phase 5: hybrid agent unit tests."""

from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import MagicMock
from uuid import uuid4

from app.agents.coordinator import build_investigation_plan, should_request_more_investigation
from app.agents.correlation_agent import run_correlation_agent
from app.agents.customer_agent import run_customer_behavior_agent
from app.agents.device_agent import run_device_investigation_agent
from app.agents.ip_agent import run_ip_intelligence_agent
from app.agents.rules import evaluate_rules
from app.agents.str_agent import run_str_generation_agent
from app.agents.transaction_agent import run_transaction_log_agent
from app.integrations.threat_intelligence.mock_provider import MockThreatIntelProvider
from app.schemas.agents import AgentResult, InvestigationContext


def _ctx(**overrides) -> InvestigationContext:
    base = {
        "transaction_id": uuid4(),
        "customer_id": uuid4(),
        "transaction_data": {
            "transaction_reference": "TXN-TEST-1",
            "amount_pkr": 150000,
            "currency": "PKR",
            "transaction_channel": "raast_p2p",
            "payment_rail": "raast",
            "transaction_type": "transfer",
            "source_ip": "198.51.100.66",
            "device_fingerprint": "dev_new",
            "beneficiary_account_ref": "PK00NEW",
            "beneficiary_first_seen": 1,
            "timestamp": datetime(2026, 3, 12, 22, 0, tzinfo=UTC).isoformat(),
            "city": "Karachi",
        },
        "ml_prediction": {"risk_score": 92, "fraud_probability": 0.92},
    }
    base.update(overrides)
    return InvestigationContext(**base)


def test_mock_threat_intel_labels_malicious_demo_ip() -> None:
    result = MockThreatIntelProvider().lookup_ip("198.51.100.66")
    assert result["labeled_mock"] is True
    assert result["is_malicious"] is True


def test_customer_agent(monkeypatch) -> None:
    ctx = _ctx()
    monkeypatch.setattr(
        "app.agents.customer_agent.customer_tools.get_customer_profile",
        lambda db, cid: {
            "customer_id": str(cid),
            "customer_reference": "PK-CUST-1",
            "full_name": "Test",
            "account_status": "active",
            "customer_risk_category": "low",
            "province": "Sindh",
            "city": "Lahore",
            "district": "Central",
            "is_synthetic": True,
            "account_created_at": "2024-01-01T00:00:00+00:00",
        },
    )
    monkeypatch.setattr(
        "app.agents.customer_agent.customer_tools.get_spending_stats",
        lambda *a, **k: {
            "average_amount_pkr": 10000.0,
            "max_amount_pkr": 20000.0,
            "txn_count_window": 12,
            "window_hours": 720,
            "before": k["before"].isoformat(),
        },
    )
    result = run_customer_behavior_agent(MagicMock(), ctx)
    assert result.status == "completed"
    assert result.implementation == "python_sql"
    assert "unusual_amount_vs_history" in result.risk_indicators
    assert result.evidence


def test_ip_agent_uses_mock_ti(monkeypatch) -> None:
    ctx = _ctx()
    monkeypatch.setattr(
        "app.agents.ip_agent.ip_tools.ip_seen_before",
        lambda *a, **k: {"ip": "198.51.100.66", "seen_before": False, "prior_txn_count": 0, "prior_auth_count": 0},
    )
    monkeypatch.setattr(
        "app.agents.ip_agent.ip_tools.historical_customer_ips",
        lambda *a, **k: ["203.0.113.10"],
    )
    result = run_ip_intelligence_agent(MagicMock(), ctx)
    assert result.status == "completed"
    assert "ti_malicious_ip" in result.risk_indicators
    assert any("MOCK" in lim or "mock" in lim.lower() for lim in result.limitations)


def test_device_and_transaction_agents(monkeypatch) -> None:
    ctx = _ctx()
    monkeypatch.setattr(
        "app.agents.device_agent.device_tools.is_known_device",
        lambda *a, **k: {"device_identifier": "dev_new", "known": False, "first_seen": True, "is_trusted": False},
    )
    monkeypatch.setattr(
        "app.agents.device_agent.device_tools.list_customer_devices",
        lambda *a, **k: [],
    )
    monkeypatch.setattr(
        "app.agents.device_agent.device_tools.shared_device_customer_count",
        lambda *a, **k: 1,
    )
    monkeypatch.setattr(
        "app.tools.transaction_tools.get_auth_events",
        lambda *a, **k: [
            {"event_type": "otp_failure", "event_status": "failure", "source_ip": "x", "device_identifier": "dev_new", "timestamp": "t"},
            {"event_type": "otp_failure", "event_status": "failure", "source_ip": "x", "device_identifier": "dev_new", "timestamp": "t2"},
            {"event_type": "login_success", "event_status": "success", "source_ip": "x", "device_identifier": "dev_new", "timestamp": "t3"},
        ],
    )
    device = run_device_investigation_agent(MagicMock(), ctx)
    assert "new_device" in device.risk_indicators
    assert "otp_failures_before_txn" in device.risk_indicators

    monkeypatch.setattr(
        "app.agents.transaction_agent.transaction_tools.get_transaction",
        lambda *a, **k: None,
    )
    monkeypatch.setattr(
        "app.agents.transaction_agent.transaction_tools.get_recent_transactions",
        lambda *a, **k: [{"channel": "raast_p2p"}],
    )
    monkeypatch.setattr(
        "app.agents.transaction_agent.transaction_tools.count_transfers_in_window",
        lambda *a, **k: 6,
    )
    monkeypatch.setattr(
        "app.agents.transaction_agent.transaction_tools.distinct_beneficiaries_24h",
        lambda *a, **k: 2,
    )
    monkeypatch.setattr(
        "app.agents.transaction_agent.transaction_tools.get_auth_events",
        lambda *a, **k: [],
    )
    txn = run_transaction_log_agent(MagicMock(), ctx)
    assert "velocity_burst_15m" in txn.risk_indicators
    assert any("Raast" in f for f in txn.findings)


def test_rules_and_correlation_and_str() -> None:
    ctx = _ctx()
    customer = AgentResult(
        agent="customer_behavior_agent",
        findings=["high amount"],
        risk_indicators=["unusual_amount_vs_history"],
        evidence=[],
        confidence=0.8,
        implementation="python_sql",
    )
    # attach spending evidence for avg
    from app.schemas.agents import EvidenceItem

    customer.evidence.append(
        EvidenceItem(
            evidence_id="e1",
            evidence_type="spending_stats",
            evidence_source="postgresql",
            summary="avg",
            data={"average_amount_pkr": 10000},
        )
    )
    customer.evidence.append(
        EvidenceItem(
            evidence_id="e2",
            evidence_type="amount_comparison",
            evidence_source="python_stats",
            summary="unusual",
            data={},
            verification_status="suspicious",
        )
    )
    device = AgentResult(
        agent="device_investigation_agent",
        risk_indicators=["new_device", "otp_failures_before_txn"],
        evidence=[],
        confidence=0.7,
        metadata={"otp_failure_count_24h": 3},
        implementation="python_sql",
    )
    txn = AgentResult(
        agent="transaction_log_agent",
        risk_indicators=["velocity_burst_15m"],
        evidence=[],
        confidence=0.7,
        metadata={"transfer_count_15m": 6, "beneficiary_count_24h": 2},
        implementation="python_sql",
    )
    ip = AgentResult(
        agent="ip_intelligence_agent",
        risk_indicators=["ti_malicious_ip", "new_ip_for_customer"],
        evidence=[],
        confidence=0.6,
        limitations=["Threat intelligence result is from labeled MOCK provider"],
        implementation="threat_intel_python",
    )

    rules = evaluate_rules(ctx, customer=customer, ip=ip, device=device, txn=txn)
    fired_ids = {r.rule_id for r in rules if r.fired}
    assert "VEL_BURST_15M" in fired_ids
    assert "NEW_DEVICE_HIGH_AMT" in fired_ids
    assert "OTP_FAIL_THEN_TXN" in fired_ids
    assert "TI_MALICIOUS_IP" in fired_ids

    correlation = run_correlation_agent(
        ctx, customer=customer, ip=ip, device=device, txn=txn
    )
    assert correlation.investigation_risk_level in {"high", "critical"}
    assert correlation.implementation == "rules_llm_assist"

    str_result, draft = run_str_generation_agent(
        ctx, customer=customer, ip=ip, device=device, txn=txn, correlation=correlation
    )
    assert draft.status_label.startswith("DRAFT")
    assert "not submitted" in draft.disclaimer.lower() or "not submitted" in draft.status_label.lower()
    assert str_result.agent == "str_generation_agent"


def test_coordinator_plan() -> None:
    plan = build_investigation_plan(_ctx(transaction_data={"amount_pkr": 1}))
    assert "source_ip" in plan.missing_context
    assert "customer_behavior_agent" in plan.agents_to_run
