"""Investigation endpoints — LangGraph orchestration (Phase 6)."""

from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select

from app.core.deps import DbSession, RequireAnalystPlus
from app.core.enums import AnalystDecisionType, InvestigationStatus, UserRole
from app.models.investigation import AgentExecutionLog, EvidenceRecord, Investigation
from app.services.investigation_persist import thread_id_for_investigation
from app.services.str_hitl_service import DISPOSITION_ACTIONS, StrHitlError, apply_investigation_hitl
from app.workflows.demo_scenarios import list_demo_scenarios
from app.workflows.graph import get_compiled_graph
from app.workflows.runner import (
    get_job_status,
    get_workflow_snapshot,
    run_investigation_graph_sync,
    start_investigation_background,
)

router = APIRouter()


class StartInvestigationBody(BaseModel):
    mode: str = Field(default="sync", description="sync | background")
    demo_scenario_id: str | None = None


class ResumeInvestigationBody(BaseModel):
    action: str = Field(description="approve|reject|edit|reinvestigate|escalate|inconclusive")
    comments: str | None = None
    edits: dict | None = None


@router.get("/demo-scenarios")
def demo_scenarios(_: RequireAnalystPlus) -> dict:
    return {"items": list_demo_scenarios()}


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
                "langgraph_thread_id": i.langgraph_thread_id,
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
        "langgraph_thread_id": inv.langgraph_thread_id,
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


@router.post("/{investigation_id}/start")
def start_investigation(
    investigation_id: UUID,
    db: DbSession,
    _: RequireAnalystPlus,
    body: StartInvestigationBody | None = None,
) -> dict:
    inv = db.get(Investigation, investigation_id)
    if inv is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Investigation not found")

    payload = body or StartInvestigationBody()
    mode = (payload.mode or "sync").lower()

    if mode == "background":
        inv.langgraph_thread_id = thread_id_for_investigation(inv.id)
        inv.investigation_status = InvestigationStatus.RUNNING.value
        inv.updated_at = datetime.now(UTC)
        db.commit()
        return start_investigation_background(
            investigation_id, demo_scenario_id=payload.demo_scenario_id
        )

    try:
        return run_investigation_graph_sync(
            db, inv, demo_scenario_id=payload.demo_scenario_id
        )
    except Exception as exc:  # noqa: BLE001
        db.rollback()
        inv = db.get(Investigation, investigation_id)
        if inv:
            inv.investigation_status = InvestigationStatus.PENDING.value
            db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Investigation LangGraph run failed: {exc}",
        ) from exc


@router.get("/{investigation_id}/workflow")
def get_investigation_workflow(
    investigation_id: UUID, db: DbSession, _: RequireAnalystPlus
) -> dict:
    inv = db.get(Investigation, investigation_id)
    if inv is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Investigation not found")
    thread_id = inv.langgraph_thread_id or thread_id_for_investigation(inv.id)
    job = get_job_status(thread_id)
    try:
        snapshot = get_workflow_snapshot(thread_id, graph=get_compiled_graph())
    except Exception as exc:  # noqa: BLE001
        snapshot = {"error": str(exc), "thread_id": thread_id, "values": {}, "next": [], "interrupts": []}
    return {
        "investigation_id": str(investigation_id),
        "investigation_status": inv.investigation_status,
        "thread_id": thread_id,
        "job": job,
        "snapshot": snapshot,
    }


@router.post("/{investigation_id}/resume")
def resume_investigation_endpoint(
    investigation_id: UUID,
    body: ResumeInvestigationBody,
    db: DbSession,
    analyst: RequireAnalystPlus,
) -> dict:
    """Apply STR HITL decision and resume LangGraph checkpoint when available."""
    inv = db.get(Investigation, investigation_id)
    if inv is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Investigation not found")

    action = (body.action or "").lower().strip()
    if action in DISPOSITION_ACTIONS and analyst.role not in {
        UserRole.ADMIN.value,
        UserRole.FRAUD_ANALYST.value,
    }:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Approve/reject/escalate/inconclusive require fraud_analyst or admin",
        )
    if action == AnalystDecisionType.EDIT.value and analyst.role not in {
        UserRole.ADMIN.value,
        UserRole.FRAUD_ANALYST.value,
    }:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Edit STR draft requires fraud_analyst or admin",
        )

    try:
        result = apply_investigation_hitl(
            db,
            inv,
            analyst,
            action=action,
            comments=body.comments,
            edits=body.edits,
        )
    except StrHitlError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"message": exc.message, "code": exc.code},
        ) from exc

    return {
        "investigation_id": str(investigation_id),
        "thread_id": inv.langgraph_thread_id or thread_id_for_investigation(inv.id),
        **result,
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
