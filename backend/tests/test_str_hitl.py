"""Phase 7: STR draft HITL unit tests."""

from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from app.core.enums import (
    FilingStatus,
    InvestigationStatus,
    StrReportStatus,
    UserRole,
)
from app.services.str_hitl_service import (
    StrHitlError,
    approve_str_draft,
    edit_str_draft,
    reject_str_draft,
    request_reinvestigation,
)
from app.services.str_markdown import render_str_markdown


def _user(role: str = UserRole.FRAUD_ANALYST.value):
    u = MagicMock()
    u.id = uuid4()
    u.role = role
    return u


def _draft(*, status: str = StrReportStatus.DRAFT.value, version: int = 1):
    d = MagicMock()
    d.id = uuid4()
    d.investigation_id = uuid4()
    d.report_version = version
    d.report_status = status
    d.filing_status = FilingStatus.NOT_SUBMITTED.value
    d.template_id = "pk_fmu_str_prep_v1"
    d.report_content = {
        "template_id": "pk_fmu_str_prep_v1",
        "status_label": "DRAFT — not submitted to FMU",
        "reason_for_suspicion": ["velocity burst"],
        "analyst_checklist": ["Verify evidence"],
        "risk_assessment": "high",
    }
    d.report_markdown = None
    d.generated_at = datetime.now(UTC)
    d.approved_at = None
    d.approved_by = None
    return d


def _inv(draft):
    inv = MagicMock()
    inv.id = draft.investigation_id
    inv.investigation_status = InvestigationStatus.AWAITING_REVIEW.value
    inv.iteration_count = 0
    inv.assigned_analyst_id = None
    inv.langgraph_thread_id = f"inv-{draft.investigation_id}"
    inv.updated_at = datetime.now(UTC)
    return inv


@pytest.fixture
def db_approve(monkeypatch):
    draft = _draft()
    inv = _inv(draft)
    db = MagicMock()
    db.get.return_value = inv
    monkeypatch.setattr(
        "app.services.str_hitl_service._try_resume_graph",
        lambda *a, **k: {"ok": False, "error": "no checkpoint", "interrupted": False},
    )
    monkeypatch.setattr("app.services.str_hitl_service.write_audit", MagicMock())
    return db, draft, inv


def test_render_str_markdown_contains_disclaimer():
    md = render_str_markdown(
        {
            "status_label": "DRAFT — not submitted to FMU",
            "reason_for_suspicion": ["new device"],
            "analyst_checklist": ["Confirm channel"],
        }
    )
    assert "STR Preparation Draft" in md
    assert "never auto-submitted" in md.lower() or "Not an SBP/FMU" in md
    assert "new device" in md


def test_approve_keeps_filing_not_submitted(db_approve):
    db, draft, inv = db_approve
    analyst = _user()
    result = approve_str_draft(db, draft, analyst, comments="looks solid")
    assert draft.report_status == StrReportStatus.APPROVED.value
    assert draft.filing_status == FilingStatus.NOT_SUBMITTED.value
    assert inv.investigation_status == InvestigationStatus.COMPLETED.value
    assert result["filing_status"] == FilingStatus.NOT_SUBMITTED.value
    assert "APPROVED DRAFT" in draft.report_content["status_label"]
    db.commit.assert_called()


def test_reject_updates_investigation(db_approve):
    db, draft, inv = db_approve
    result = reject_str_draft(db, draft, _user(), comments="false positive")
    assert draft.report_status == StrReportStatus.REJECTED.value
    assert inv.investigation_status == InvestigationStatus.REJECTED.value
    assert result["action"] == "reject"
    assert draft.filing_status == FilingStatus.NOT_SUBMITTED.value


def test_edit_creates_new_version(monkeypatch):
    draft = _draft(version=1)
    inv = _inv(draft)
    db = MagicMock()
    db.get.return_value = inv
    db.scalar.return_value = 1  # max version
    monkeypatch.setattr(
        "app.services.str_hitl_service._try_resume_graph",
        lambda *a, **k: {"ok": False, "error": "no checkpoint"},
    )
    monkeypatch.setattr("app.services.str_hitl_service.write_audit", MagicMock())

    result = edit_str_draft(
        db,
        draft,
        _user(),
        edits={"reason_for_suspicion": ["edited reason"], "risk_assessment": "medium"},
        comments="tighten narrative",
    )
    assert draft.report_status == StrReportStatus.SUPERSEDED.value
    assert result["previous_report_version"] == 1
    assert result["str_draft"]["report_version"] == 2
    assert result["str_draft"]["report_status"] == StrReportStatus.DRAFT.value
    assert result["filing_status"] == FilingStatus.NOT_SUBMITTED.value
    db.add.assert_called()  # new draft + decision


def test_cannot_act_on_superseded(monkeypatch):
    draft = _draft(status=StrReportStatus.SUPERSEDED.value)
    db = MagicMock()
    monkeypatch.setattr(
        "app.services.str_hitl_service._try_resume_graph",
        lambda *a, **k: {"ok": False},
    )
    with pytest.raises(StrHitlError) as exc:
        approve_str_draft(db, draft, _user())
    assert exc.value.code == "superseded"


def test_reinvestigate_increments_iteration(monkeypatch):
    draft = _draft()
    inv = _inv(draft)
    db = MagicMock()
    db.get.return_value = inv
    db.scalar.return_value = draft  # latest_str_draft path unused after commit refresh
    monkeypatch.setattr(
        "app.services.str_hitl_service._try_resume_graph",
        lambda *a, **k: {"ok": False, "error": "no checkpoint", "bundle": {}},
    )
    monkeypatch.setattr("app.services.str_hitl_service.write_audit", MagicMock())
    monkeypatch.setattr(
        "app.services.str_hitl_service.latest_str_draft",
        lambda *_a, **_k: draft,
    )

    result = request_reinvestigation(db, draft, _user(), comments="need device forensics")
    assert inv.investigation_status == InvestigationStatus.REINVESTIGATION.value
    assert inv.iteration_count == 1
    assert result["action"] == "reinvestigate"
    assert draft.filing_status == FilingStatus.NOT_SUBMITTED.value
