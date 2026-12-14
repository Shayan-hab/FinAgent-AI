"""Direct agent runner (Phase 5) + context helpers used by LangGraph (Phase 6)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.agents import (
    build_investigation_plan,
    identify_missing_evidence,
    run_correlation_agent,
    run_customer_behavior_agent,
    run_device_investigation_agent,
    run_ip_intelligence_agent,
    run_str_generation_agent,
    run_transaction_log_agent,
)
from app.agents.coordinator import should_request_more_investigation
from app.schemas.agents import InvestigationContext
from app.tools import transaction_tools


def build_context_from_db(
    db: Session,
    *,
    transaction_id: UUID,
    investigation_id: UUID | None = None,
) -> InvestigationContext:
    txn = transaction_tools.get_transaction(db, transaction_id)
    if txn is None:
        raise ValueError(f"Transaction not found: {transaction_id}")
    prediction = transaction_tools.get_prediction_for_transaction(db, transaction_id) or {}
    return InvestigationContext(
        investigation_id=investigation_id,
        transaction_id=transaction_id,
        customer_id=UUID(txn["customer_id"]),
        transaction_data=txn,
        ml_prediction=prediction,
    )


def run_investigation_agents(db: Session, ctx: InvestigationContext) -> dict[str, Any]:
    plan = build_investigation_plan(ctx)
    customer = run_customer_behavior_agent(db, ctx)
    ip = run_ip_intelligence_agent(db, ctx)
    device = run_device_investigation_agent(db, ctx)
    txn = run_transaction_log_agent(db, ctx)
    correlation = run_correlation_agent(
        ctx, customer=customer, ip=ip, device=device, txn=txn
    )
    str_result, str_draft = run_str_generation_agent(
        ctx,
        customer=customer,
        ip=ip,
        device=device,
        txn=txn,
        correlation=correlation,
    )
    missing = identify_missing_evidence(
        customer=customer,
        ip=ip,
        device=device,
        txn=txn,
        correlation=correlation,
    )
    return {
        "plan": plan.model_dump(),
        "customer_findings": customer.model_dump(),
        "ip_findings": ip.model_dump(),
        "device_findings": device.model_dump(),
        "transaction_log_findings": txn.model_dump(),
        "correlation": correlation.model_dump(),
        "str_agent": str_result.model_dump(),
        "str_draft": str_draft.model_dump(),
        "missing_evidence": missing,
        "needs_more_investigation": should_request_more_investigation(
            correlation, iteration_count=0
        ),
    }
