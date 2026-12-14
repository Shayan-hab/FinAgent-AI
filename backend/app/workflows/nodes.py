"""LangGraph node implementations for the Pakistan investigation workflow."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.agents.coordinator import (
    build_investigation_plan,
    identify_missing_evidence,
    should_request_more_investigation,
)
from app.agents.correlation_agent import run_correlation_agent
from app.agents.customer_agent import run_customer_behavior_agent
from app.agents.device_agent import run_device_investigation_agent
from app.agents.ip_agent import run_ip_intelligence_agent
from app.agents.str_agent import run_str_generation_agent
from app.agents.transaction_agent import run_transaction_log_agent
from app.core.config import get_settings
from app.core.enums import AnalystDecisionType, InvestigationStatus
from app.schemas.agents import (
    AgentResult,
    CorrelationResult,
    InvestigationContext,
    StrDraftContent,
)
from app.workflows.state import InvestigationState


def _ctx_from_state(state: InvestigationState) -> InvestigationContext:
    return InvestigationContext(
        investigation_id=UUID(state["investigation_id"]) if state.get("investigation_id") else None,
        transaction_id=UUID(state["transaction_id"]),
        customer_id=UUID(state["customer_id"]),
        transaction_data=state.get("transaction_data") or {},
        ml_prediction=state.get("ml_prediction") or {},
        analyst_instructions=state.get("analyst_instructions"),
    )


def _agent_from_state(payload: dict[str, Any] | None) -> AgentResult | None:
    if not payload:
        return None
    return AgentResult.model_validate(payload)


def _correlation_from_state(payload: dict[str, Any] | None) -> CorrelationResult | None:
    if not payload:
        return None
    return CorrelationResult.model_validate(payload)


def _collect_evidence(*results: AgentResult | CorrelationResult | None) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for result in results:
        if result is None:
            continue
        for ev in result.evidence:
            records.append(ev.model_dump())
    return records


def initialize_investigation(state: InvestigationState) -> dict[str, Any]:
    meta = dict(state.get("execution_metadata") or {})
    meta.update(
        {
            "orchestration": "langgraph",
            "phase": 6,
            "initialized": True,
        }
    )
    return {
        "investigation_status": InvestigationStatus.RUNNING.value,
        "iteration_count": int(state.get("iteration_count") or 0),
        "errors": list(state.get("errors") or []),
        "evidence_records": list(state.get("evidence_records") or []),
        "missing_evidence": list(state.get("missing_evidence") or []),
        "execution_metadata": meta,
    }


def validate_transaction_context(state: InvestigationState) -> dict[str, Any]:
    errors = list(state.get("errors") or [])
    data = state.get("transaction_data") or {}
    if not state.get("transaction_id"):
        errors.append("missing_transaction_id")
    if not state.get("customer_id"):
        errors.append("missing_customer_id")
    if not data.get("transaction_channel"):
        errors.append("missing_transaction_channel")
    if data.get("currency") and data.get("currency") != "PKR":
        errors.append(f"unexpected_currency:{data.get('currency')}")

    ctx = _ctx_from_state(state)
    plan = build_investigation_plan(ctx)
    return {
        "plan": plan.model_dump(),
        "errors": errors,
        "execution_metadata": {
            **(state.get("execution_metadata") or {}),
            "validated": True,
            "agents_planned": plan.agents_to_run,
        },
    }


def customer_behavior_node(state: InvestigationState, *, db: Session) -> dict[str, Any]:
    result = run_customer_behavior_agent(db, _ctx_from_state(state))
    return {"customer_findings": result.model_dump()}


def ip_intel_node(state: InvestigationState, *, db: Session) -> dict[str, Any]:
    result = run_ip_intelligence_agent(db, _ctx_from_state(state))
    return {"ip_findings": result.model_dump()}


def device_investigation_node(state: InvestigationState, *, db: Session) -> dict[str, Any]:
    result = run_device_investigation_agent(db, _ctx_from_state(state))
    return {"device_findings": result.model_dump()}


def transaction_auth_node(state: InvestigationState, *, db: Session) -> dict[str, Any]:
    result = run_transaction_log_agent(db, _ctx_from_state(state))
    return {"transaction_log_findings": result.model_dump()}


def collect_agent_results(state: InvestigationState) -> dict[str, Any]:
    customer = _agent_from_state(state.get("customer_findings"))
    ip = _agent_from_state(state.get("ip_findings"))
    device = _agent_from_state(state.get("device_findings"))
    txn = _agent_from_state(state.get("transaction_log_findings"))
    evidence = _collect_evidence(customer, ip, device, txn)
    return {
        "evidence_records": evidence,
        "execution_metadata": {
            **(state.get("execution_metadata") or {}),
            "agents_collected": [
                r.agent
                for r in (customer, ip, device, txn)
                if r is not None
            ],
        },
    }


def evidence_validation(state: InvestigationState) -> dict[str, Any]:
    customer = _agent_from_state(state.get("customer_findings"))
    ip = _agent_from_state(state.get("ip_findings"))
    device = _agent_from_state(state.get("device_findings"))
    txn = _agent_from_state(state.get("transaction_log_findings"))
    missing = identify_missing_evidence(
        customer=customer, ip=ip, device=device, txn=txn, correlation=None
    )
    gaps: list[str] = list(missing)
    for result in (customer, ip, device, txn):
        if result is None:
            continue
        if result.status == "failed":
            gaps.append(f"{result.agent}:failed")
    return {"missing_evidence": list(dict.fromkeys(gaps))}


def fraud_correlation_node(state: InvestigationState) -> dict[str, Any]:
    customer = _agent_from_state(state.get("customer_findings"))
    ip = _agent_from_state(state.get("ip_findings"))
    device = _agent_from_state(state.get("device_findings"))
    txn = _agent_from_state(state.get("transaction_log_findings"))
    correlation = run_correlation_agent(
        _ctx_from_state(state),
        customer=customer,
        ip=ip,
        device=device,
        txn=txn,
    )
    iteration = int(state.get("iteration_count") or 0)
    needs_more = should_request_more_investigation(
        correlation,
        iteration_count=iteration,
        max_iterations=get_settings().max_investigation_iterations,
    )
    missing = identify_missing_evidence(
        customer=customer,
        ip=ip,
        device=device,
        txn=txn,
        correlation=correlation,
    )
    evidence = list(state.get("evidence_records") or [])
    evidence.extend(ev.model_dump() for ev in correlation.evidence)
    return {
        "correlation": correlation.model_dump(),
        "needs_more_investigation": needs_more,
        "missing_evidence": missing,
        "evidence_records": evidence,
    }


def additional_investigation(state: InvestigationState) -> dict[str, Any]:
    iteration = int(state.get("iteration_count") or 0) + 1
    instructions = state.get("analyst_instructions") or ""
    note = (
        f"[iteration={iteration}] Coordinator requested additional investigation "
        f"due to gaps/conflicts: {', '.join((state.get('missing_evidence') or [])[:5])}"
    )
    return {
        "iteration_count": iteration,
        "needs_more_investigation": False,  # bounded: one extra pass then proceed
        "analyst_instructions": f"{instructions}\n{note}".strip(),
        "execution_metadata": {
            **(state.get("execution_metadata") or {}),
            "additional_investigation_pass": iteration,
        },
    }


def generate_internal_report_and_str_draft(state: InvestigationState) -> dict[str, Any]:
    customer = _agent_from_state(state.get("customer_findings"))
    ip = _agent_from_state(state.get("ip_findings"))
    device = _agent_from_state(state.get("device_findings"))
    txn = _agent_from_state(state.get("transaction_log_findings"))
    correlation = _correlation_from_state(state.get("correlation"))
    str_result, str_draft = run_str_generation_agent(
        _ctx_from_state(state),
        customer=customer,
        ip=ip,
        device=device,
        txn=txn,
        correlation=correlation,
    )
    internal_report = {
        "summary": str_draft.reason_for_suspicion,
        "risk_assessment": str_draft.risk_assessment,
        "missing_information": str_draft.missing_information,
        "agent_summaries": str_draft.agent_summaries,
        "iteration_count": int(state.get("iteration_count") or 0),
    }
    return {
        "str_agent": str_result.model_dump(),
        "str_draft": str_draft.model_dump(),
        "internal_report": internal_report,
        "investigation_status": InvestigationStatus.AWAITING_REVIEW.value,
    }


def human_review_node(state: InvestigationState) -> dict[str, Any]:
    """Pause for analyst HITL. Approve/edit persistence is handled by STR HITL services."""
    from langgraph.types import interrupt

    decision = interrupt(
        {
            "prompt": "Review STR preparation draft before deciding",
            "actions": [a.value for a in AnalystDecisionType],
            "investigation_id": state.get("investigation_id"),
            "investigation_risk_level": (state.get("correlation") or {}).get(
                "investigation_risk_level"
            ),
            "str_draft_status": (state.get("str_draft") or {}).get("status_label"),
            "missing_evidence": state.get("missing_evidence") or [],
            "note": "DRAFT only — never auto-submit to FMU",
        }
    )

    if isinstance(decision, str):
        action = decision
        comments = None
        payload: dict[str, Any] = {"action": action}
    elif isinstance(decision, dict):
        action = str(decision.get("action") or decision.get("decision") or "inconclusive")
        comments = decision.get("comments")
        payload = dict(decision)
        payload["action"] = action
    else:
        action = "inconclusive"
        comments = None
        payload = {"action": action}

    status_map = {
        AnalystDecisionType.APPROVE.value: InvestigationStatus.COMPLETED.value,
        AnalystDecisionType.REJECT.value: InvestigationStatus.REJECTED.value,
        AnalystDecisionType.ESCALATE.value: InvestigationStatus.ESCALATED.value,
        AnalystDecisionType.INCONCLUSIVE.value: InvestigationStatus.INCONCLUSIVE.value,
        AnalystDecisionType.REINVESTIGATE.value: InvestigationStatus.REINVESTIGATION.value,
        AnalystDecisionType.EDIT.value: InvestigationStatus.AWAITING_REVIEW.value,
    }
    return {
        "analyst_decision": {
            **payload,
            "comments": comments,
        },
        "investigation_status": status_map.get(action, InvestigationStatus.INCONCLUSIVE.value),
    }


def route_after_correlation(state: InvestigationState) -> str:
    settings = get_settings()
    iteration = int(state.get("iteration_count") or 0)
    if state.get("needs_more_investigation") and iteration < settings.max_investigation_iterations:
        return "additional_investigation"
    return "generate_str"


def route_after_human_review(state: InvestigationState) -> str:
    decision = (state.get("analyst_decision") or {}).get("action")
    if decision == AnalystDecisionType.REINVESTIGATE.value:
        return "additional_investigation"
    return "finalize"


def finalize_investigation(state: InvestigationState) -> dict[str, Any]:
    return {
        "execution_metadata": {
            **(state.get("execution_metadata") or {}),
            "finalized": True,
            "final_status": state.get("investigation_status"),
        }
    }


# Re-export for typing convenience in tests
__all__ = [
    "InvestigationState",
    "StrDraftContent",
    "initialize_investigation",
    "validate_transaction_context",
    "customer_behavior_node",
    "ip_intel_node",
    "device_investigation_node",
    "transaction_auth_node",
    "collect_agent_results",
    "evidence_validation",
    "fraud_correlation_node",
    "additional_investigation",
    "generate_internal_report_and_str_draft",
    "human_review_node",
    "route_after_correlation",
    "route_after_human_review",
    "finalize_investigation",
]
