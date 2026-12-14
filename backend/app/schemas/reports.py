"""STR draft / HITL request schemas."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


HitlAction = Literal[
    "approve",
    "reject",
    "edit",
    "reinvestigate",
    "escalate",
    "inconclusive",
]


class HitlDecisionBody(BaseModel):
    comments: str | None = None


class EditStrDraftBody(BaseModel):
    comments: str | None = None
    edits: dict[str, Any] = Field(
        default_factory=dict,
        description="Partial report_content overrides merged into a new draft version",
    )


class ReinvestigateBody(BaseModel):
    comments: str | None = None
    instructions: str | None = Field(
        default=None,
        description="Optional analyst instructions appended for the extra investigation pass",
    )
