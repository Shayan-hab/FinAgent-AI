"""Phase 6: LangGraph orchestration unit tests."""

from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from langgraph.checkpoint.memory import InMemorySaver

from app.schemas.agents import AgentResult, CorrelationResult, EvidenceItem, RuleResult
from app.workflows.checkpointer import reset_checkpointer_for_tests
from app.workflows.demo_scenarios import build_demo_transaction_payload, list_demo_scenarios
from app.workflows.graph import compile_investigation_graph, reset_compiled_graph_for_tests
from app.workflows.nodes import route_after_correlation, route_after_human_review
from app.workflows.runner import (
    get_workflow_snapshot,
    initial_state_from_context,
    invoke_until_interrupt,
    resume_investigation,
)


@pytest.fixture(autouse=True)
def _reset_graph_singletons():
    reset_checkpointer_for_tests()
    reset_compiled_graph_for_tests()
    yield
    reset_checkpointer_for_tests()
    reset_compiled_graph_for_tests()


def _stub_agent(name: str, indicators: list[str] | None = None) -> AgentResult:
    return AgentResult(
        agent=name,
        status="completed",
        findings=[f"{name} finding"],
        evidence=[
            EvidenceItem(
                evidence_id=f"{name}-ev-1",
                evidence_type="stub",
                evidence_source="test",
                summary=f"{name} evidence",
                confidence=0.8,
                verification_status="suspicious",
            )
        ],
        risk_indicators=indicators or [],
        confidence=0.8,
        implementation="python_sql",
    )


@pytest.fixture
def mocked_agents(monkeypatch):
    customer = _stub_agent("customer_behavior_agent", ["unusual_spend"])
    ip = _stub_agent("ip_intelligence_agent", ["ti_malicious_ip"])
    device = _stub_agent("device_investigation_agent", ["new_device"])
    txn = _stub_agent("transaction_log_agent", ["velocity_burst_15m"])
    correlation = CorrelationResult(
        agent="fraud_correlation_agent",
        status="completed",
        findings=["rules fired"],
        evidence=[],
        risk_indicators=["velocity_burst_15m", "new_device"],
        confidence=0.7,
        implementation="rules_engine",
        investigation_risk_level="high",
        rules=[
            RuleResult(
                rule_id="VEL_BURST_15M",
                fired=True,
                severity="high",
                summary="velocity burst",
            )
        ],
        supporting_indicators=["velocity_burst_15m"],
        contradicting_indicators=[],
        unresolved_questions=[],
        recommended_next_steps=["Analyst review"],
    )

    monkeypatch.setattr(
        "app.workflows.nodes.run_customer_behavior_agent",
        lambda db, ctx: customer,
    )
    monkeypatch.setattr(
        "app.workflows.nodes.run_ip_intelligence_agent",
        lambda db, ctx: ip,
    )
    monkeypatch.setattr(
        "app.workflows.nodes.run_device_investigation_agent",
        lambda db, ctx: device,
    )
    monkeypatch.setattr(
        "app.workflows.nodes.run_transaction_log_agent",
        lambda db, ctx: txn,
    )
    monkeypatch.setattr(
        "app.workflows.nodes.run_correlation_agent",
        lambda ctx, **kwargs: correlation,
    )
    monkeypatch.setattr(
        "app.workflows.nodes.build_investigation_plan",
        lambda ctx: __import__("app.schemas.agents", fromlist=["CoordinatorPlan"]).CoordinatorPlan(
            agents_to_run=[
                "customer_behavior_agent",
                "ip_intelligence_agent",
                "device_investigation_agent",
                "transaction_log_agent",
            ],
            notes=["test plan"],
        ),
    )

    from app.schemas.agents import StrDraftContent

    draft = StrDraftContent(
        case_reference="DEMO-1",
        reason_for_suspicion=["velocity"],
        risk_assessment="high",
        analyst_checklist=["Confirm beneficiary"],
    )
    str_agent = AgentResult(
        agent="str_generation_agent",
        status="completed",
        findings=["STR draft prepared"],
        confidence=0.7,
        implementation="llm_pydantic",
    )
    monkeypatch.setattr(
        "app.workflows.nodes.run_str_generation_agent",
        lambda ctx, **kwargs: (str_agent, draft),
    )
    monkeypatch.setattr(
        "app.workflows.nodes.should_request_more_investigation",
        lambda *a, **k: False,
    )
    return {
        "customer": customer,
        "ip": ip,
        "device": device,
        "txn": txn,
        "correlation": correlation,
        "draft": draft,
    }


def test_demo_scenarios_catalog():
    items = list_demo_scenarios()
    assert any(i["scenario_id"] == "S1" for i in items)
    payload = build_demo_transaction_payload("S1")
    assert payload["transaction_data"]["currency"] == "PKR"
    assert payload["transaction_data"]["transaction_channel"] == "raast_p2p"


def test_route_helpers():
    assert (
        route_after_correlation(
            {"needs_more_investigation": True, "iteration_count": 0}
        )
        == "additional_investigation"
    )
    assert (
        route_after_correlation(
            {"needs_more_investigation": True, "iteration_count": 99}
        )
        == "generate_str"
    )
    assert (
        route_after_human_review({"analyst_decision": {"action": "reinvestigate"}})
        == "additional_investigation"
    )
    assert (
        route_after_human_review({"analyst_decision": {"action": "approve"}})
        == "finalize"
    )


def test_graph_runs_to_hitl_interrupt(mocked_agents):
    inv_id = uuid4()
    txn_id = uuid4()
    cust_id = uuid4()
    demo = build_demo_transaction_payload("S1")
    state = initial_state_from_context(
        investigation_id=inv_id,
        transaction_id=txn_id,
        customer_id=cust_id,
        transaction_data=demo["transaction_data"],
        ml_prediction=demo["ml_prediction"],
        demo_scenario_id="S1",
    )
    checkpointer = InMemorySaver()
    graph = compile_investigation_graph(db=MagicMock(), checkpointer=checkpointer)
    thread_id = f"test-{inv_id}"
    outcome = invoke_until_interrupt(state, thread_id=thread_id, graph=graph)

    assert outcome["interrupted"] is True
    assert outcome["interrupts"]
    assert outcome["bundle"]["str_draft"]["status_label"].startswith("DRAFT")
    assert outcome["bundle"]["customer_findings"]["agent"] == "customer_behavior_agent"
    assert outcome["bundle"]["correlation"]["investigation_risk_level"] == "high"
    assert outcome["state"]["investigation_status"] == "awaiting_review"

    snap = get_workflow_snapshot(thread_id, graph=graph)
    assert "human_review" in snap["next"] or snap["interrupts"]

    resumed = resume_investigation(
        thread_id, {"action": "approve", "comments": "ok"}, graph=graph
    )
    assert resumed["interrupted"] is False
    assert resumed["bundle"]["analyst_decision"]["action"] == "approve"
    assert resumed["bundle"]["investigation_status"] == "completed"


def test_reinvestigate_routes_back(mocked_agents, monkeypatch):
    calls = {"n": 0}

    def counting_customer(db, ctx):
        calls["n"] += 1
        return _stub_agent("customer_behavior_agent")

    monkeypatch.setattr(
        "app.workflows.nodes.run_customer_behavior_agent", counting_customer
    )
    monkeypatch.setattr(
        "app.workflows.nodes.should_request_more_investigation",
        lambda *a, **k: False,
    )

    inv_id = uuid4()
    state = initial_state_from_context(
        investigation_id=inv_id,
        transaction_id=uuid4(),
        customer_id=uuid4(),
        transaction_data={
            "transaction_channel": "raast_p2p",
            "amount_pkr": 100000,
            "currency": "PKR",
            "timestamp": datetime.now(UTC).isoformat(),
        },
        ml_prediction={"risk_score": 80},
    )
    checkpointer = InMemorySaver()
    graph = compile_investigation_graph(db=MagicMock(), checkpointer=checkpointer)
    thread_id = f"reinv-{inv_id}"
    invoke_until_interrupt(state, thread_id=thread_id, graph=graph)
    first_pass = calls["n"]
    assert first_pass >= 1

    resume_investigation(
        thread_id, {"action": "reinvestigate", "comments": "dig deeper"}, graph=graph
    )
    # Reinvestigate returns to additional → parallel agents → eventually HITL again
    assert calls["n"] > first_pass
