"""Investigation coordinator — planning and gap analysis (LangGraph wiring in Phase 6)."""

from __future__ import annotations

from app.integrations.llm import get_llm_provider
from app.schemas.agents import (
    AgentResult,
    CoordinatorPlan,
    CorrelationResult,
    InvestigationContext,
)

DEFAULT_AGENTS = [
    "customer_behavior_agent",
    "ip_intelligence_agent",
    "device_investigation_agent",
    "transaction_log_agent",
]


def build_investigation_plan(ctx: InvestigationContext) -> CoordinatorPlan:
    missing: list[str] = []
    notes: list[str] = []
    agents = list(DEFAULT_AGENTS)

    data = ctx.transaction_data or {}
    if not data.get("source_ip"):
        missing.append("source_ip")
        notes.append("IP agent will be partial without source_ip")
    if not data.get("device_fingerprint"):
        missing.append("device_fingerprint")
        notes.append("Device agent will be limited without device_fingerprint")
    if not data.get("transaction_channel"):
        missing.append("transaction_channel")
    if not ctx.ml_prediction:
        missing.append("ml_prediction")
        notes.append("ML prediction missing — correlation will rely more on rules")

    channel = data.get("transaction_channel")
    if channel in {"raast_p2p", "raast_p2m", "ibft", "branchless_banking", "atm"}:
        notes.append(f"Pakistan channel context: {channel}")

    llm = get_llm_provider()
    assist = llm.complete_json(
        system="Coordinator assist only; do not invent missing fields.",
        user="List investigation gaps.",
        context={"task": "coordinator_gaps", "missing_context": missing},
    )
    notes.append(assist.get("narrative", ""))

    return CoordinatorPlan(
        agents_to_run=agents,
        missing_context=missing,
        notes=[n for n in notes if n],
        use_llm_assist=True,
    )


def identify_missing_evidence(
    *,
    customer: AgentResult | None,
    ip: AgentResult | None,
    device: AgentResult | None,
    txn: AgentResult | None,
    correlation: CorrelationResult | None,
) -> list[str]:
    missing: list[str] = []
    for result in (customer, ip, device, txn):
        if result is None:
            continue
        if result.status in {"failed", "partial"}:
            missing.append(f"{result.agent}:{result.status}")
        missing.extend(result.limitations)
    if correlation:
        missing.extend(correlation.unresolved_questions)
    # Deduplicate preserving order
    return list(dict.fromkeys(missing))


def should_request_more_investigation(
    correlation: CorrelationResult,
    *,
    iteration_count: int,
    max_iterations: int = 2,
) -> bool:
    if iteration_count >= max_iterations:
        return False
    if correlation.investigation_risk_level in {"high", "critical"} and correlation.unresolved_questions:
        return True
    if any(r.rule_id == "CONFLICT_LOW_ML_HIGH_RULE" and r.fired for r in correlation.rules):
        return True
    return False
