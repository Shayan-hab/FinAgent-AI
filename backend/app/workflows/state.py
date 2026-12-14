"""LangGraph investigation state schema (Pakistan hybrid workflow)."""

from __future__ import annotations

from typing import Any, TypedDict


class InvestigationState(TypedDict, total=False):
    investigation_id: str
    transaction_id: str
    customer_id: str
    transaction_data: dict[str, Any]
    ml_prediction: dict[str, Any]
    plan: dict[str, Any]
    customer_findings: dict[str, Any]
    ip_findings: dict[str, Any]
    device_findings: dict[str, Any]
    transaction_log_findings: dict[str, Any]
    correlation: dict[str, Any]
    evidence_records: list[dict[str, Any]]
    missing_evidence: list[str]
    investigation_status: str
    internal_report: dict[str, Any]
    str_draft: dict[str, Any]
    str_agent: dict[str, Any]
    analyst_decision: dict[str, Any]
    analyst_instructions: str
    errors: list[str]
    execution_metadata: dict[str, Any]
    iteration_count: int
    needs_more_investigation: bool
    demo_scenario_id: str
