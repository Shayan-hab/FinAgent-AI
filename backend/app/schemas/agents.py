"""Structured agent input/output schemas."""

from __future__ import annotations

from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field


class EvidenceItem(BaseModel):
    evidence_id: str
    evidence_type: str
    evidence_source: str
    summary: str
    data: dict[str, Any] = Field(default_factory=dict)
    confidence: float = Field(ge=0.0, le=1.0, default=0.7)
    verification_status: Literal[
        "confirmed", "suspicious", "inconclusive", "unavailable"
    ] = "confirmed"


class AgentResult(BaseModel):
    agent: str
    status: Literal["completed", "failed", "skipped", "partial"] = "completed"
    findings: list[str] = Field(default_factory=list)
    evidence: list[EvidenceItem] = Field(default_factory=list)
    risk_indicators: list[str] = Field(default_factory=list)
    confidence: float = Field(
        ge=0.0,
        le=1.0,
        default=0.5,
        description="Confidence in analysis completeness — not P(guilt)",
    )
    limitations: list[str] = Field(default_factory=list)
    implementation: str = "python_sql"
    errors: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class InvestigationContext(BaseModel):
    investigation_id: UUID | None = None
    transaction_id: UUID
    customer_id: UUID
    transaction_data: dict[str, Any] = Field(default_factory=dict)
    ml_prediction: dict[str, Any] = Field(default_factory=dict)
    analyst_instructions: str | None = None


class RuleResult(BaseModel):
    rule_id: str
    fired: bool
    severity: Literal["low", "medium", "high", "critical"] = "medium"
    summary: str
    inputs: dict[str, Any] = Field(default_factory=dict)
    evidence_refs: list[str] = Field(default_factory=list)


class CorrelationResult(AgentResult):
    investigation_risk_level: Literal["low", "medium", "high", "critical", "inconclusive"] = (
        "inconclusive"
    )
    rules: list[RuleResult] = Field(default_factory=list)
    supporting_indicators: list[str] = Field(default_factory=list)
    contradicting_indicators: list[str] = Field(default_factory=list)
    unresolved_questions: list[str] = Field(default_factory=list)
    recommended_next_steps: list[str] = Field(default_factory=list)


class StrDraftContent(BaseModel):
    template_id: str = "pk_fmu_str_prep_v1"
    status_label: str = "DRAFT — not submitted to FMU"
    case_reference: str | None = None
    transaction_summary: dict[str, Any] = Field(default_factory=dict)
    customer_summary: dict[str, Any] = Field(default_factory=dict)
    reason_for_suspicion: list[str] = Field(default_factory=list)
    ml_prediction: dict[str, Any] = Field(default_factory=dict)
    agent_summaries: dict[str, Any] = Field(default_factory=dict)
    supporting_evidence_ids: list[str] = Field(default_factory=list)
    contradicting_evidence_ids: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    chronology: list[str] = Field(default_factory=list)
    risk_assessment: str = ""
    analyst_checklist: list[str] = Field(default_factory=list)
    disclaimer: str = (
        "Synthetic/demo investigation draft. Not an SBP/FMU-approved filing. "
        "Must not be auto-submitted."
    )


class CoordinatorPlan(BaseModel):
    agents_to_run: list[str]
    missing_context: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
    use_llm_assist: bool = False
