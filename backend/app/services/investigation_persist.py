"""Persist LangGraph / agent investigation outputs to Postgres."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy.orm import Session

from sqlalchemy import func, select

from app.core.enums import FilingStatus, InvestigationStatus, StrReportStatus
from app.models.investigation import (
    AgentExecutionLog,
    EvidenceRecord,
    Investigation,
    InvestigationReport,
    StrDraft,
)
from app.services.str_markdown import render_str_markdown


def _next_str_version(db: Session, investigation_id: UUID) -> int:
    current = db.scalar(
        select(func.max(StrDraft.report_version)).where(StrDraft.investigation_id == investigation_id)
    )
    return int(current or 0) + 1


def persist_agent_bundle(db: Session, inv: Investigation, bundle: dict[str, Any]) -> None:
    now = datetime.now(UTC)
    agent_keys = [
        ("customer_behavior_agent", "customer_findings"),
        ("ip_intelligence_agent", "ip_findings"),
        ("device_investigation_agent", "device_findings"),
        ("transaction_log_agent", "transaction_log_findings"),
        ("fraud_correlation_agent", "correlation"),
        ("str_generation_agent", "str_agent"),
    ]
    for agent_name, key in agent_keys:
        payload = bundle.get(key) or {}
        if not payload:
            continue
        db.add(
            AgentExecutionLog(
                id=uuid4(),
                investigation_id=inv.id,
                agent_name=agent_name,
                execution_status=payload.get("status", "completed"),
                input_summary={"investigation_id": str(inv.id)},
                output_summary={
                    "findings": payload.get("findings"),
                    "risk_indicators": payload.get("risk_indicators"),
                    "confidence": payload.get("confidence"),
                },
                error_message="; ".join(payload.get("errors") or []) or None,
                started_at=now,
                completed_at=now,
            )
        )
        for ev in payload.get("evidence") or []:
            db.add(
                EvidenceRecord(
                    id=uuid4(),
                    investigation_id=inv.id,
                    agent_name=agent_name,
                    evidence_type=ev.get("evidence_type", "unknown"),
                    evidence_source=ev.get("evidence_source", "agent"),
                    evidence_data=ev,
                    evidence_timestamp=now,
                    confidence=ev.get("confidence"),
                    verification_status=ev.get("verification_status", "confirmed"),
                )
            )

    version = _next_str_version(db, inv.id)
    draft = bundle.get("str_draft") or {}
    if draft:
        db.add(
            StrDraft(
                id=uuid4(),
                investigation_id=inv.id,
                report_version=version,
                report_content=draft,
                report_markdown=render_str_markdown(draft),
                template_id=draft.get("template_id") or "pk_fmu_str_prep_v1",
                report_status=StrReportStatus.DRAFT.value,
                filing_status=FilingStatus.NOT_SUBMITTED.value,
            )
        )

    internal = bundle.get("internal_report")
    if internal:
        db.add(
            InvestigationReport(
                id=uuid4(),
                investigation_id=inv.id,
                report_version=version,
                report_content=internal,
            )
        )

    corr = bundle.get("correlation") or {}
    if corr.get("investigation_risk_level"):
        inv.investigation_risk_level = corr.get("investigation_risk_level")
    inv.iteration_count = int(bundle.get("iteration_count") or inv.iteration_count or 0)
    inv.investigation_status = bundle.get("investigation_status") or InvestigationStatus.AWAITING_REVIEW.value
    inv.updated_at = now


def bundle_from_graph_state(state: dict[str, Any]) -> dict[str, Any]:
    return {
        "plan": state.get("plan"),
        "customer_findings": state.get("customer_findings"),
        "ip_findings": state.get("ip_findings"),
        "device_findings": state.get("device_findings"),
        "transaction_log_findings": state.get("transaction_log_findings"),
        "correlation": state.get("correlation"),
        "str_agent": state.get("str_agent"),
        "str_draft": state.get("str_draft"),
        "internal_report": state.get("internal_report"),
        "missing_evidence": state.get("missing_evidence"),
        "needs_more_investigation": state.get("needs_more_investigation"),
        "iteration_count": state.get("iteration_count"),
        "investigation_status": state.get("investigation_status"),
        "analyst_decision": state.get("analyst_decision"),
        "execution_metadata": state.get("execution_metadata"),
        "errors": state.get("errors"),
    }


def thread_id_for_investigation(investigation_id: UUID | str) -> str:
    return f"inv-{investigation_id}"
