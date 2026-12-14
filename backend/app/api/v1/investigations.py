"""Investigation endpoints — Phase 5 runs agents; LangGraph arrives in Phase 6."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import DbSession, RequireAnalystPlus
from app.core.enums import InvestigationStatus
from app.models.investigation import AgentExecutionLog, EvidenceRecord, Investigation, StrDraft
from app.services.investigation_runner import build_context_from_db, run_investigation_agents

router = APIRouter()


@router.get("")
def list_investigations(
    db: DbSession,
    _: RequireAnalystPlus,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: str | None = Query(default=None, alias="status"),
) -> dict:
    query = select(Investigation)
    count_query = select(func.count()).select_from(Investigation)
    if status_filter:
        query = query.where(Investigation.investigation_status == status_filter)
        count_query = count_query.where(Investigation.investigation_status == status_filter)
    total = db.scalar(count_query) or 0
    rows = db.scalars(
        query.order_by(Investigation.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return {
        "items": [
            {
                "id": str(i.id),
                "investigation_reference": i.investigation_reference,
                "transaction_id": str(i.transaction_id),
                "customer_id": str(i.customer_id),
                "initial_risk_score": i.initial_risk_score,
                "investigation_status": i.investigation_status,
                "investigation_risk_level": i.investigation_risk_level,
                "created_at": i.created_at.isoformat(),
            }
            for i in rows
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/{investigation_id}")
def get_investigation(investigation_id: UUID, db: DbSession, _: RequireAnalystPlus) -> dict:
    inv = db.get(Investigation, investigation_id)
    if inv is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Investigation not found")
    return {
        "id": str(inv.id),
        "investigation_reference": inv.investigation_reference,
        "transaction_id": str(inv.transaction_id),
        "customer_id": str(inv.customer_id),
        "initial_risk_score": inv.initial_risk_score,
        "investigation_status": inv.investigation_status,
        "investigation_risk_level": inv.investigation_risk_level,
        "assigned_analyst_id": str(inv.assigned_analyst_id) if inv.assigned_analyst_id else None,
        "iteration_count": inv.iteration_count,
        "created_at": inv.created_at.isoformat(),
        "updated_at": inv.updated_at.isoformat(),
        "five_questions": {
            "ml_explanation": "See fraud_predictions / ML top_features",
            "agent_findings": "See /agents endpoint after start",
            "evidence_support_contradict": "See /evidence endpoint after start",
            "assessment_rationale": "See correlation rules after start",
            "analyst_checklist": "See STR draft after start",
        },
    }


def _persist_agent_bundle(db: Session, inv: Investigation, bundle: dict) -> None:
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

    draft = bundle.get("str_draft") or {}
    db.add(
        StrDraft(
            id=uuid4(),
            investigation_id=inv.id,
            report_version=1,
            report_content=draft,
            report_markdown=None,
            template_id=draft.get("template_id") or "pk_fmu_str_prep_v1",
            report_status="draft",
            filing_status="not_submitted",
        )
    )
    corr = bundle.get("correlation") or {}
    inv.investigation_risk_level = corr.get("investigation_risk_level")
    inv.investigation_status = InvestigationStatus.AWAITING_REVIEW.value
    inv.updated_at = now


@router.post("/{investigation_id}/start")
def start_investigation(investigation_id: UUID, db: DbSession, _: RequireAnalystPlus) -> dict:
    inv = db.get(Investigation, investigation_id)
    if inv is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Investigation not found")
    inv.investigation_status = InvestigationStatus.RUNNING.value
    db.flush()
    try:
        ctx = build_context_from_db(
            db, transaction_id=inv.transaction_id, investigation_id=inv.id
        )
        bundle = run_investigation_agents(db, ctx)
        _persist_agent_bundle(db, inv, bundle)
        db.commit()
    except Exception as exc:  # noqa: BLE001
        db.rollback()
        inv = db.get(Investigation, investigation_id)
        if inv:
            inv.investigation_status = InvestigationStatus.PENDING.value
            db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Investigation agent run failed: {exc}",
        ) from exc

    return {
        "investigation_id": str(investigation_id),
        "status": InvestigationStatus.AWAITING_REVIEW.value,
        "investigation_risk_level": bundle["correlation"].get("investigation_risk_level"),
        "missing_evidence": bundle.get("missing_evidence"),
        "needs_more_investigation": bundle.get("needs_more_investigation"),
        "orchestration": "phase5_direct_runner",
        "note": "LangGraph checkpointed orchestration arrives in Phase 6",
        "str_draft_status": "draft",
    }


@router.get("/{investigation_id}/agents")
def list_agents(investigation_id: UUID, db: DbSession, _: RequireAnalystPlus) -> dict:
    rows = db.scalars(
        select(AgentExecutionLog)
        .where(AgentExecutionLog.investigation_id == investigation_id)
        .order_by(AgentExecutionLog.started_at.asc())
    ).all()
    return {
        "items": [
            {
                "agent_name": r.agent_name,
                "execution_status": r.execution_status,
                "output_summary": r.output_summary,
                "error_message": r.error_message,
                "started_at": r.started_at.isoformat(),
                "completed_at": r.completed_at.isoformat() if r.completed_at else None,
            }
            for r in rows
        ]
    }


@router.get("/{investigation_id}/evidence")
def list_evidence(investigation_id: UUID, db: DbSession, _: RequireAnalystPlus) -> dict:
    rows = db.scalars(
        select(EvidenceRecord).where(EvidenceRecord.investigation_id == investigation_id)
    ).all()
    return {
        "items": [
            {
                "id": str(r.id),
                "agent_name": r.agent_name,
                "evidence_type": r.evidence_type,
                "evidence_source": r.evidence_source,
                "evidence_data": r.evidence_data,
                "confidence": float(r.confidence) if r.confidence is not None else None,
                "verification_status": r.verification_status,
                "evidence_timestamp": r.evidence_timestamp.isoformat(),
            }
            for r in rows
        ]
    }
