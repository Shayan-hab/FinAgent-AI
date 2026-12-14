"""Investigation endpoints — list/detail in Phase 2; LangGraph in Phase 6."""

from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, select

from app.core.deps import DbSession, RequireAnalystPlus
from app.models.investigation import Investigation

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
            "ml_explanation": None,
            "agent_findings": None,
            "evidence_support_contradict": None,
            "assessment_rationale": None,
            "analyst_checklist": None,
            "note": "Populated when investigation workflow runs (Phase 6+)",
        },
    }


@router.post("/{investigation_id}/start", status_code=status.HTTP_501_NOT_IMPLEMENTED)
def start_investigation(investigation_id: UUID, _: RequireAnalystPlus) -> dict:
    return {
        "detail": "LangGraph investigation start arrives in Phase 6",
        "investigation_id": str(investigation_id),
        "code": "phase6_pending",
    }
