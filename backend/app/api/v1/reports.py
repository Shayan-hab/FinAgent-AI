"""STR draft report endpoints — list in Phase 2; HITL actions in Phase 7."""

from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, select

from app.core.deps import DbSession, RequireAnalystPlus, RequireFraudAnalyst
from app.models.investigation import StrDraft

router = APIRouter()


@router.get("")
def list_reports(
    db: DbSession,
    _: RequireAnalystPlus,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> dict:
    total = db.scalar(select(func.count()).select_from(StrDraft)) or 0
    rows = db.scalars(
        select(StrDraft).order_by(StrDraft.generated_at.desc()).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return {
        "items": [
            {
                "id": str(r.id),
                "investigation_id": str(r.investigation_id),
                "report_version": r.report_version,
                "template_id": r.template_id,
                "report_status": r.report_status,
                "filing_status": r.filing_status,
                "generated_at": r.generated_at.isoformat(),
            }
            for r in rows
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
        "disclaimer": "STR drafts are preparation only and are never auto-submitted to FMU.",
    }


@router.get("/{report_id}")
def get_report(report_id: UUID, db: DbSession, _: RequireAnalystPlus) -> dict:
    report = db.get(StrDraft, report_id)
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="STR draft not found")
    return {
        "id": str(report.id),
        "investigation_id": str(report.investigation_id),
        "report_version": report.report_version,
        "template_id": report.template_id,
        "report_status": report.report_status,
        "filing_status": report.filing_status,
        "report_content": report.report_content,
        "report_markdown": report.report_markdown,
        "generated_at": report.generated_at.isoformat(),
        "disclaimer": "DRAFT — not submitted to FMU. Not an SBP/FMU-approved filing.",
    }


@router.post("/{report_id}/approve", status_code=status.HTTP_501_NOT_IMPLEMENTED)
def approve_report(report_id: UUID, _: RequireFraudAnalyst) -> dict:
    return {
        "detail": "STR approve HITL arrives in Phase 7",
        "report_id": str(report_id),
        "code": "phase7_pending",
        "note": "Even after approval, filing_status remains not_submitted unless bank compliance files externally.",
    }
