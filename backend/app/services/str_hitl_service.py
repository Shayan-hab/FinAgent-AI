"""STR preparation HITL — approve / reject / edit / reinvestigate / escalate / inconclusive.

Hard rule: filing_status remains not_submitted. No FMU auto-submit path exists.
"""

from __future__ import annotations

import copy
import logging
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.enums import (
    AnalystDecisionType,
    FilingStatus,
    InvestigationStatus,
    StrReportStatus,
)
from app.models.investigation import AnalystDecision, Investigation, InvestigationReport, StrDraft
from app.models.user import User
from app.services.audit_service import write_audit
from app.services.investigation_persist import (
    persist_agent_bundle,
    thread_id_for_investigation,
)
from app.services.str_markdown import render_str_markdown
from app.workflows.graph import get_compiled_graph
from app.workflows.runner import resume_investigation

logger = logging.getLogger(__name__)

DISPOSITION_ACTIONS = {
    AnalystDecisionType.APPROVE.value,
    AnalystDecisionType.REJECT.value,
    AnalystDecisionType.ESCALATE.value,
    AnalystDecisionType.INCONCLUSIVE.value,
}


class StrHitlError(Exception):
    def __init__(self, message: str, *, code: str = "hitl_error", status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code


def next_report_version(db: Session, investigation_id: UUID) -> int:
    current = db.scalar(
        select(func.max(StrDraft.report_version)).where(StrDraft.investigation_id == investigation_id)
    )
    return int(current or 0) + 1


def get_str_draft(db: Session, report_id: UUID) -> StrDraft:
    draft = db.get(StrDraft, report_id)
    if draft is None:
        raise StrHitlError("STR draft not found", code="not_found", status_code=404)
    return draft


def latest_str_draft(db: Session, investigation_id: UUID) -> StrDraft | None:
    return db.scalar(
        select(StrDraft)
        .where(StrDraft.investigation_id == investigation_id)
        .order_by(StrDraft.report_version.desc())
        .limit(1)
    )


def _ensure_draft_actionable(draft: StrDraft) -> None:
    if draft.report_status == StrReportStatus.SUPERSEDED.value:
        raise StrHitlError(
            "Cannot act on a superseded STR draft; use the latest version",
            code="superseded",
            status_code=409,
        )
    if draft.filing_status != FilingStatus.NOT_SUBMITTED.value:
        # Defense in depth — app must never allow a submitted filing status.
        raise StrHitlError(
            "Invalid filing_status — FinAgent-AI never submits to FMU",
            code="filing_guard",
            status_code=409,
        )


def _deep_merge(base: dict[str, Any], overrides: dict[str, Any]) -> dict[str, Any]:
    merged = copy.deepcopy(base)
    for key, value in overrides.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = copy.deepcopy(value)
    return merged


def _record_decision(
    db: Session,
    *,
    inv: Investigation,
    analyst: User,
    decision: str,
    comments: str | None,
    previous_version: int | None,
    updated_version: int | None,
) -> AnalystDecision:
    row = AnalystDecision(
        id=uuid4(),
        investigation_id=inv.id,
        analyst_id=analyst.id,
        decision=decision,
        comments=comments,
        previous_report_version=previous_version,
        updated_report_version=updated_version,
    )
    db.add(row)
    return row


def _audit_decision(
    db: Session,
    *,
    analyst: User,
    action: str,
    draft: StrDraft,
    inv: Investigation,
    details: dict[str, Any] | None = None,
) -> None:
    write_audit(
        db,
        actor_id=analyst.id,
        action=f"str.{action}",
        resource_type="str_draft",
        resource_id=str(draft.id),
        details={
            "investigation_id": str(inv.id),
            "report_version": draft.report_version,
            "report_status": draft.report_status,
            "filing_status": draft.filing_status,
            **(details or {}),
        },
        correlation_id=str(inv.id),
    )


def _force_not_submitted(draft: StrDraft) -> None:
    draft.filing_status = FilingStatus.NOT_SUBMITTED.value


def _try_resume_graph(
    inv: Investigation,
    *,
    action: str,
    comments: str | None = None,
    edits: dict[str, Any] | None = None,
    instructions: str | None = None,
) -> dict[str, Any]:
    thread_id = inv.langgraph_thread_id or thread_id_for_investigation(inv.id)
    decision = {
        "action": action,
        "comments": comments,
        "edits": edits,
        "instructions": instructions,
    }
    try:
        outcome = resume_investigation(thread_id, decision, graph=get_compiled_graph())
        return {"ok": True, "thread_id": thread_id, **outcome}
    except Exception as exc:  # noqa: BLE001 — HITL DB path must succeed even without live checkpoint
        logger.info(
            "langgraph_resume_skipped investigation_id=%s reason=%s",
            inv.id,
            exc,
        )
        return {
            "ok": False,
            "thread_id": thread_id,
            "error": str(exc),
            "interrupted": False,
            "interrupts": [],
            "bundle": {},
        }


def _serialize_draft(draft: StrDraft) -> dict[str, Any]:
    return {
        "id": str(draft.id),
        "investigation_id": str(draft.investigation_id),
        "report_version": draft.report_version,
        "template_id": draft.template_id,
        "report_status": draft.report_status,
        "filing_status": draft.filing_status,
        "report_content": draft.report_content,
        "report_markdown": draft.report_markdown,
        "generated_at": draft.generated_at.isoformat() if draft.generated_at else None,
        "approved_at": draft.approved_at.isoformat() if draft.approved_at else None,
        "approved_by": str(draft.approved_by) if draft.approved_by else None,
        "disclaimer": "DRAFT preparation only — never auto-submitted to FMU. Not SBP/FMU approved.",
    }


def approve_str_draft(
    db: Session, draft: StrDraft, analyst: User, *, comments: str | None = None
) -> dict[str, Any]:
    _ensure_draft_actionable(draft)
    if draft.report_status not in {StrReportStatus.DRAFT.value, StrReportStatus.APPROVED.value}:
        raise StrHitlError(
            f"Cannot approve STR draft in status={draft.report_status}",
            code="invalid_status",
            status_code=409,
        )
    inv = db.get(Investigation, draft.investigation_id)
    if inv is None:
        raise StrHitlError("Investigation not found", code="not_found", status_code=404)

    now = datetime.now(UTC)
    draft.report_status = StrReportStatus.APPROVED.value
    draft.approved_at = now
    draft.approved_by = analyst.id
    _force_not_submitted(draft)

    content = dict(draft.report_content or {})
    content["status_label"] = "APPROVED DRAFT — not submitted to FMU"
    draft.report_content = content
    draft.report_markdown = render_str_markdown(content)

    inv.investigation_status = InvestigationStatus.COMPLETED.value
    inv.assigned_analyst_id = analyst.id
    inv.updated_at = now

    _record_decision(
        db,
        inv=inv,
        analyst=analyst,
        decision=AnalystDecisionType.APPROVE.value,
        comments=comments,
        previous_version=draft.report_version,
        updated_version=draft.report_version,
    )
    _audit_decision(db, analyst=analyst, action="approve", draft=draft, inv=inv, details={"comments": comments})
    graph = _try_resume_graph(inv, action=AnalystDecisionType.APPROVE.value, comments=comments)
    db.commit()
    db.refresh(draft)
    return {
        "action": "approve",
        "investigation_status": inv.investigation_status,
        "str_draft": _serialize_draft(draft),
        "filing_status": FilingStatus.NOT_SUBMITTED.value,
        "graph_resume": {"ok": graph.get("ok"), "error": graph.get("error")},
        "note": "Approved for internal disposition only — filing_status remains not_submitted.",
    }


def reject_str_draft(
    db: Session, draft: StrDraft, analyst: User, *, comments: str | None = None
) -> dict[str, Any]:
    _ensure_draft_actionable(draft)
    inv = db.get(Investigation, draft.investigation_id)
    if inv is None:
        raise StrHitlError("Investigation not found", code="not_found", status_code=404)

    now = datetime.now(UTC)
    draft.report_status = StrReportStatus.REJECTED.value
    _force_not_submitted(draft)
    inv.investigation_status = InvestigationStatus.REJECTED.value
    inv.assigned_analyst_id = analyst.id
    inv.updated_at = now

    _record_decision(
        db,
        inv=inv,
        analyst=analyst,
        decision=AnalystDecisionType.REJECT.value,
        comments=comments,
        previous_version=draft.report_version,
        updated_version=draft.report_version,
    )
    _audit_decision(db, analyst=analyst, action="reject", draft=draft, inv=inv, details={"comments": comments})
    graph = _try_resume_graph(inv, action=AnalystDecisionType.REJECT.value, comments=comments)
    db.commit()
    db.refresh(draft)
    return {
        "action": "reject",
        "investigation_status": inv.investigation_status,
        "str_draft": _serialize_draft(draft),
        "filing_status": FilingStatus.NOT_SUBMITTED.value,
        "graph_resume": {"ok": graph.get("ok"), "error": graph.get("error")},
    }


def escalate_str_draft(
    db: Session, draft: StrDraft, analyst: User, *, comments: str | None = None
) -> dict[str, Any]:
    _ensure_draft_actionable(draft)
    inv = db.get(Investigation, draft.investigation_id)
    if inv is None:
        raise StrHitlError("Investigation not found", code="not_found", status_code=404)

    now = datetime.now(UTC)
    _force_not_submitted(draft)
    inv.investigation_status = InvestigationStatus.ESCALATED.value
    inv.assigned_analyst_id = analyst.id
    inv.updated_at = now

    _record_decision(
        db,
        inv=inv,
        analyst=analyst,
        decision=AnalystDecisionType.ESCALATE.value,
        comments=comments,
        previous_version=draft.report_version,
        updated_version=draft.report_version,
    )
    _audit_decision(db, analyst=analyst, action="escalate", draft=draft, inv=inv, details={"comments": comments})
    graph = _try_resume_graph(inv, action=AnalystDecisionType.ESCALATE.value, comments=comments)
    db.commit()
    db.refresh(draft)
    return {
        "action": "escalate",
        "investigation_status": inv.investigation_status,
        "str_draft": _serialize_draft(draft),
        "filing_status": FilingStatus.NOT_SUBMITTED.value,
        "graph_resume": {"ok": graph.get("ok"), "error": graph.get("error")},
    }


def inconclusive_str_draft(
    db: Session, draft: StrDraft, analyst: User, *, comments: str | None = None
) -> dict[str, Any]:
    _ensure_draft_actionable(draft)
    inv = db.get(Investigation, draft.investigation_id)
    if inv is None:
        raise StrHitlError("Investigation not found", code="not_found", status_code=404)

    now = datetime.now(UTC)
    _force_not_submitted(draft)
    inv.investigation_status = InvestigationStatus.INCONCLUSIVE.value
    inv.assigned_analyst_id = analyst.id
    inv.updated_at = now

    _record_decision(
        db,
        inv=inv,
        analyst=analyst,
        decision=AnalystDecisionType.INCONCLUSIVE.value,
        comments=comments,
        previous_version=draft.report_version,
        updated_version=draft.report_version,
    )
    _audit_decision(
        db, analyst=analyst, action="inconclusive", draft=draft, inv=inv, details={"comments": comments}
    )
    graph = _try_resume_graph(inv, action=AnalystDecisionType.INCONCLUSIVE.value, comments=comments)
    db.commit()
    db.refresh(draft)
    return {
        "action": "inconclusive",
        "investigation_status": inv.investigation_status,
        "str_draft": _serialize_draft(draft),
        "filing_status": FilingStatus.NOT_SUBMITTED.value,
        "graph_resume": {"ok": graph.get("ok"), "error": graph.get("error")},
    }


def edit_str_draft(
    db: Session,
    draft: StrDraft,
    analyst: User,
    *,
    edits: dict[str, Any],
    comments: str | None = None,
) -> dict[str, Any]:
    _ensure_draft_actionable(draft)
    if draft.report_status == StrReportStatus.APPROVED.value:
        raise StrHitlError(
            "Approved STR drafts cannot be edited; request reinvestigation or a new draft",
            code="approved_immutable",
            status_code=409,
        )
    inv = db.get(Investigation, draft.investigation_id)
    if inv is None:
        raise StrHitlError("Investigation not found", code="not_found", status_code=404)

    now = datetime.now(UTC)
    previous_version = draft.report_version
    draft.report_status = StrReportStatus.SUPERSEDED.value
    _force_not_submitted(draft)

    new_content = _deep_merge(dict(draft.report_content or {}), edits or {})
    new_content["status_label"] = "DRAFT — not submitted to FMU"
    new_content["edit_meta"] = {
        "edited_by": str(analyst.id),
        "edited_at": now.isoformat(),
        "previous_version": previous_version,
        "comments": comments,
    }
    new_version = next_report_version(db, inv.id)
    new_draft = StrDraft(
        id=uuid4(),
        investigation_id=inv.id,
        report_version=new_version,
        report_content=new_content,
        report_markdown=render_str_markdown(new_content),
        template_id=new_content.get("template_id") or draft.template_id,
        report_status=StrReportStatus.DRAFT.value,
        filing_status=FilingStatus.NOT_SUBMITTED.value,
        generated_at=now,
    )
    db.add(new_draft)

    inv.investigation_status = InvestigationStatus.AWAITING_REVIEW.value
    inv.assigned_analyst_id = analyst.id
    inv.updated_at = now

    _record_decision(
        db,
        inv=inv,
        analyst=analyst,
        decision=AnalystDecisionType.EDIT.value,
        comments=comments,
        previous_version=previous_version,
        updated_version=new_version,
    )
    _audit_decision(
        db,
        analyst=analyst,
        action="edit",
        draft=new_draft,
        inv=inv,
        details={
            "comments": comments,
            "previous_version": previous_version,
            "new_version": new_version,
            "edit_keys": sorted((edits or {}).keys()),
        },
    )
    graph = _try_resume_graph(
        inv, action=AnalystDecisionType.EDIT.value, comments=comments, edits=edits
    )
    db.commit()
    db.refresh(new_draft)
    return {
        "action": "edit",
        "investigation_status": inv.investigation_status,
        "previous_report_version": previous_version,
        "str_draft": _serialize_draft(new_draft),
        "filing_status": FilingStatus.NOT_SUBMITTED.value,
        "graph_resume": {"ok": graph.get("ok"), "error": graph.get("error")},
    }


def request_reinvestigation(
    db: Session,
    draft: StrDraft,
    analyst: User,
    *,
    comments: str | None = None,
    instructions: str | None = None,
) -> dict[str, Any]:
    _ensure_draft_actionable(draft)
    inv = db.get(Investigation, draft.investigation_id)
    if inv is None:
        raise StrHitlError("Investigation not found", code="not_found", status_code=404)

    now = datetime.now(UTC)
    _force_not_submitted(draft)
    inv.investigation_status = InvestigationStatus.REINVESTIGATION.value
    inv.assigned_analyst_id = analyst.id
    inv.iteration_count = int(inv.iteration_count or 0) + 1
    inv.updated_at = now

    _record_decision(
        db,
        inv=inv,
        analyst=analyst,
        decision=AnalystDecisionType.REINVESTIGATE.value,
        comments=comments or instructions,
        previous_version=draft.report_version,
        updated_version=draft.report_version,
    )
    _audit_decision(
        db,
        analyst=analyst,
        action="reinvestigate",
        draft=draft,
        inv=inv,
        details={"comments": comments, "instructions": instructions},
    )

    graph = _try_resume_graph(
        inv,
        action=AnalystDecisionType.REINVESTIGATE.value,
        comments=comments,
        instructions=instructions,
    )

    # If the graph completed another STR pass and interrupted again, persist new outputs.
    if graph.get("ok") and graph.get("bundle"):
        bundle = graph["bundle"]
        if bundle.get("str_draft") or bundle.get("correlation"):
            # Avoid double-counting agent logs from the first pass by only persisting
            # when a new STR draft is present after reinvestigate.
            persist_agent_bundle(db, inv, bundle)
            inv.investigation_status = (
                bundle.get("investigation_status")
                or InvestigationStatus.AWAITING_REVIEW.value
            )

    db.commit()
    latest = latest_str_draft(db, inv.id)
    return {
        "action": "reinvestigate",
        "investigation_status": inv.investigation_status,
        "iteration_count": inv.iteration_count,
        "str_draft": _serialize_draft(latest) if latest else _serialize_draft(draft),
        "filing_status": FilingStatus.NOT_SUBMITTED.value,
        "graph_resume": {
            "ok": graph.get("ok"),
            "error": graph.get("error"),
            "interrupted": graph.get("interrupted"),
        },
        "note": (
            "Reinvestigation requested. If LangGraph checkpoint was unavailable, "
            "re-run POST /investigations/{id}/start to continue."
        ),
    }


def apply_investigation_hitl(
    db: Session,
    inv: Investigation,
    analyst: User,
    *,
    action: str,
    comments: str | None = None,
    edits: dict[str, Any] | None = None,
    instructions: str | None = None,
) -> dict[str, Any]:
    """Investigation-scoped HITL used by /investigations/{id}/resume."""
    draft = latest_str_draft(db, inv.id)
    if draft is None:
        raise StrHitlError(
            "No STR draft exists for this investigation",
            code="no_draft",
            status_code=409,
        )
    action = action.lower().strip()
    if action == AnalystDecisionType.APPROVE.value:
        return approve_str_draft(db, draft, analyst, comments=comments)
    if action == AnalystDecisionType.REJECT.value:
        return reject_str_draft(db, draft, analyst, comments=comments)
    if action == AnalystDecisionType.ESCALATE.value:
        return escalate_str_draft(db, draft, analyst, comments=comments)
    if action == AnalystDecisionType.INCONCLUSIVE.value:
        return inconclusive_str_draft(db, draft, analyst, comments=comments)
    if action == AnalystDecisionType.EDIT.value:
        return edit_str_draft(db, draft, analyst, edits=edits or {}, comments=comments)
    if action == AnalystDecisionType.REINVESTIGATE.value:
        return request_reinvestigation(
            db, draft, analyst, comments=comments, instructions=instructions
        )
    raise StrHitlError(f"Unsupported HITL action: {action}", code="bad_action", status_code=400)


def create_internal_report(
    db: Session,
    inv: Investigation,
    content: dict[str, Any],
    *,
    version: int | None = None,
) -> InvestigationReport:
    report = InvestigationReport(
        id=uuid4(),
        investigation_id=inv.id,
        report_version=version or next_report_version(db, inv.id),
        report_content=content,
    )
    db.add(report)
    return report


__all__ = [
    "StrHitlError",
    "approve_str_draft",
    "reject_str_draft",
    "edit_str_draft",
    "escalate_str_draft",
    "inconclusive_str_draft",
    "request_reinvestigation",
    "apply_investigation_hitl",
    "create_internal_report",
    "get_str_draft",
    "latest_str_draft",
    "next_report_version",
    "DISPOSITION_ACTIONS",
]
