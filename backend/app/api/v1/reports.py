"""STR draft report endpoints — HITL actions (Phase 7). Never submits to FMU."""

from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, select

from app.core.deps import DbSession, RequireAnalystPlus, RequireFraudAnalyst
from app.models.investigation import AnalystDecision, StrDraft
from app.schemas.reports import EditStrDraftBody, HitlDecisionBody, ReinvestigateBody
from app.services.str_hitl_service import (
    StrHitlError,
    approve_str_draft,
    edit_str_draft,
    escalate_str_draft,
    get_str_draft,
    inconclusive_str_draft,
    reject_str_draft,
    request_reinvestigation,
)
from app.services.str_markdown import render_str_markdown

router = APIRouter()


def _http_from_hitl(exc: StrHitlError) -> HTTPException:
    return HTTPException(
        status_code=exc.status_code,
        detail={"message": exc.message, "code": exc.code},
    )


@router.get("")
def list_reports(
    db: DbSession,
    _: RequireAnalystPlus,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    investigation_id: UUID | None = None,
    report_status: str | None = None,
) -> dict:
    query = select(StrDraft)
    count_query = select(func.count()).select_from(StrDraft)
    if investigation_id is not None:
        query = query.where(StrDraft.investigation_id == investigation_id)
        count_query = count_query.where(StrDraft.investigation_id == investigation_id)
    if report_status:
        query = query.where(StrDraft.report_status == report_status)
        count_query = count_query.where(StrDraft.report_status == report_status)
    total = db.scalar(count_query) or 0
    rows = db.scalars(
        query.order_by(StrDraft.generated_at.desc()).offset((page - 1) * page_size).limit(page_size)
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
                "approved_at": r.approved_at.isoformat() if r.approved_at else None,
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
        "approved_at": report.approved_at.isoformat() if report.approved_at else None,
        "approved_by": str(report.approved_by) if report.approved_by else None,
        "disclaimer": "DRAFT — not submitted to FMU. Not an SBP/FMU-approved filing.",
    }


@router.get("/{report_id}/export/str-template")
def export_str_template(report_id: UUID, db: DbSession, _: RequireAnalystPlus) -> dict:
    """Offline template export only — never transmits to FMU."""
    report = db.get(StrDraft, report_id)
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="STR draft not found")
    markdown = report.report_markdown or render_str_markdown(report.report_content)
    return {
        "id": str(report.id),
        "investigation_id": str(report.investigation_id),
        "report_version": report.report_version,
        "template_id": report.template_id,
        "format": "markdown",
        "content": markdown,
        "filing_status": report.filing_status,
        "disclaimer": "Export is for offline compliance preparation only. Not submitted to FMU.",
    }


@router.get("/{report_id}/decisions")
def list_report_decisions(report_id: UUID, db: DbSession, _: RequireAnalystPlus) -> dict:
    report = db.get(StrDraft, report_id)
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="STR draft not found")
    rows = db.scalars(
        select(AnalystDecision)
        .where(AnalystDecision.investigation_id == report.investigation_id)
        .order_by(AnalystDecision.created_at.desc())
    ).all()
    return {
        "investigation_id": str(report.investigation_id),
        "items": [
            {
                "id": str(r.id),
                "analyst_id": str(r.analyst_id),
                "decision": r.decision,
                "comments": r.comments,
                "previous_report_version": r.previous_report_version,
                "updated_report_version": r.updated_report_version,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ],
    }


@router.post("/{report_id}/approve")
def approve_report(
    report_id: UUID,
    db: DbSession,
    analyst: RequireFraudAnalyst,
    body: HitlDecisionBody | None = None,
) -> dict:
    try:
        draft = get_str_draft(db, report_id)
        return approve_str_draft(db, draft, analyst, comments=(body.comments if body else None))
    except StrHitlError as exc:
        raise _http_from_hitl(exc) from exc


@router.post("/{report_id}/reject")
def reject_report(
    report_id: UUID,
    db: DbSession,
    analyst: RequireFraudAnalyst,
    body: HitlDecisionBody | None = None,
) -> dict:
    try:
        draft = get_str_draft(db, report_id)
        return reject_str_draft(db, draft, analyst, comments=(body.comments if body else None))
    except StrHitlError as exc:
        raise _http_from_hitl(exc) from exc


@router.post("/{report_id}/edit")
def edit_report(
    report_id: UUID,
    body: EditStrDraftBody,
    db: DbSession,
    analyst: RequireFraudAnalyst,
) -> dict:
    try:
        draft = get_str_draft(db, report_id)
        return edit_str_draft(
            db, draft, analyst, edits=body.edits, comments=body.comments
        )
    except StrHitlError as exc:
        raise _http_from_hitl(exc) from exc


@router.post("/{report_id}/request-reinvestigation")
def reinvestigate_report(
    report_id: UUID,
    db: DbSession,
    analyst: RequireAnalystPlus,
    body: ReinvestigateBody | None = None,
) -> dict:
    try:
        draft = get_str_draft(db, report_id)
        payload = body or ReinvestigateBody()
        return request_reinvestigation(
            db,
            draft,
            analyst,
            comments=payload.comments,
            instructions=payload.instructions,
        )
    except StrHitlError as exc:
        raise _http_from_hitl(exc) from exc


@router.post("/{report_id}/escalate")
def escalate_report(
    report_id: UUID,
    db: DbSession,
    analyst: RequireFraudAnalyst,
    body: HitlDecisionBody | None = None,
) -> dict:
    try:
        draft = get_str_draft(db, report_id)
        return escalate_str_draft(db, draft, analyst, comments=(body.comments if body else None))
    except StrHitlError as exc:
        raise _http_from_hitl(exc) from exc


@router.post("/{report_id}/inconclusive")
def inconclusive_report(
    report_id: UUID,
    db: DbSession,
    analyst: RequireFraudAnalyst,
    body: HitlDecisionBody | None = None,
) -> dict:
    try:
        draft = get_str_draft(db, report_id)
        return inconclusive_str_draft(
            db, draft, analyst, comments=(body.comments if body else None)
        )
    except StrHitlError as exc:
        raise _http_from_hitl(exc) from exc
