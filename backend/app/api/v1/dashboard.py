"""Dashboard aggregates — always from DB, never hardcoded fake KPIs."""

from fastapi import APIRouter
from sqlalchemy import func, select

from app.core.deps import DbSession, RequireAnalystPlus
from app.core.enums import InvestigationStatus, StrReportStatus
from app.models.investigation import Investigation, StrDraft
from app.models.transaction import Transaction

router = APIRouter()


@router.get("/summary")
def dashboard_summary(db: DbSession, _: RequireAnalystPlus) -> dict:
    total_txns = db.scalar(select(func.count()).select_from(Transaction)) or 0
    suspicious = (
        db.scalar(
            select(func.count()).select_from(Transaction).where(Transaction.risk_category.in_(["high", "critical"]))
        )
        or 0
    )
    open_inv = (
        db.scalar(
            select(func.count())
            .select_from(Investigation)
            .where(
                Investigation.investigation_status.in_(
                    [
                        InvestigationStatus.PENDING,
                        InvestigationStatus.RUNNING,
                        InvestigationStatus.AWAITING_REVIEW,
                        InvestigationStatus.REINVESTIGATION,
                    ]
                )
            )
        )
        or 0
    )
    high_risk_inv = (
        db.scalar(
            select(func.count())
            .select_from(Investigation)
            .where(Investigation.investigation_risk_level.in_(["high", "critical"]))
        )
        or 0
    )
    pending_approvals = (
        db.scalar(
            select(func.count())
            .select_from(StrDraft)
            .where(StrDraft.report_status == StrReportStatus.DRAFT)
        )
        or 0
    )
    completed = (
        db.scalar(
            select(func.count())
            .select_from(Investigation)
            .where(Investigation.investigation_status == InvestigationStatus.COMPLETED)
        )
        or 0
    )
    return {
        "total_transactions": total_txns,
        "suspicious_transactions": suspicious,
        "open_investigations": open_inv,
        "high_risk_investigations": high_risk_inv,
        "pending_analyst_approvals": pending_approvals,
        "completed_investigations": completed,
        "average_investigation_duration_seconds": None,
        "currency": "PKR",
        "note": "Aggregates from PostgreSQL. Null duration until investigations exist.",
    }


@router.get("/risk-distribution")
def risk_distribution(db: DbSession, _: RequireAnalystPlus) -> dict:
    rows = db.execute(
        select(Transaction.risk_category, func.count())
        .group_by(Transaction.risk_category)
        .order_by(Transaction.risk_category)
    ).all()
    return {"items": [{"risk_category": r[0] or "unscored", "count": r[1]} for r in rows]}


@router.get("/recent-investigations")
def recent_investigations(db: DbSession, _: RequireAnalystPlus) -> dict:
    rows = db.scalars(
        select(Investigation).order_by(Investigation.created_at.desc()).limit(10)
    ).all()
    return {
        "items": [
            {
                "id": str(i.id),
                "investigation_reference": i.investigation_reference,
                "status": i.investigation_status,
                "initial_risk_score": i.initial_risk_score,
                "created_at": i.created_at.isoformat(),
            }
            for i in rows
        ]
    }


@router.get("/model-performance")
def model_performance(_: RequireAnalystPlus) -> dict:
    from app.core.config import get_settings
    from app.ml.model_registry import load_evaluation

    settings = get_settings()
    evaluation = load_evaluation(settings.ml_default_artifact)
    if evaluation is None:
        return {
            "available": False,
            "reason": f"No evaluation.json for {settings.ml_default_artifact}",
            "dataset_id": None,
            "data_tier": None,
        }
    return {
        "available": True,
        "artifact_id": settings.ml_default_artifact,
        "dataset_id": evaluation.get("dataset_id"),
        "data_tier": evaluation.get("data_tier"),
        "metrics": evaluation,
    }
