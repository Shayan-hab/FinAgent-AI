"""Fraud correlation agent — rules first, optional LLM narrative assist."""

from __future__ import annotations

from app.agents.rules import evaluate_rules
from app.integrations.llm import get_llm_provider
from app.schemas.agents import (
    AgentResult,
    CorrelationResult,
    InvestigationContext,
)


AGENT_NAME = "fraud_correlation_agent"


def _risk_level(fired_high: int, fired_critical: int, ml_score: int) -> str:
    if fired_critical >= 1 or fired_high >= 3 or ml_score >= 85:
        return "critical"
    if fired_high >= 2 or ml_score >= 70:
        return "high"
    if fired_high >= 1 or ml_score >= 40:
        return "medium"
    if fired_high == 0 and ml_score < 40:
        return "low"
    return "inconclusive"


def run_correlation_agent(
    ctx: InvestigationContext,
    *,
    customer: AgentResult | None = None,
    ip: AgentResult | None = None,
    device: AgentResult | None = None,
    txn: AgentResult | None = None,
) -> CorrelationResult:
    rules = evaluate_rules(ctx, customer=customer, ip=ip, device=device, txn=txn)
    fired = [r for r in rules if r.fired]
    supporting = [f"{r.rule_id}: {r.summary}" for r in fired]
    contradicting: list[str] = []
    unresolved: list[str] = []

    # Conflicting weak vs strong signals
    ml_score = int((ctx.ml_prediction or {}).get("risk_score") or 0)
    conflict_rule = next((r for r in rules if r.rule_id == "CONFLICT_LOW_ML_HIGH_RULE" and r.fired), None)
    if conflict_rule:
        contradicting.append(conflict_rule.summary)

    for agent_result in (customer, ip, device, txn):
        if agent_result:
            unresolved.extend(agent_result.limitations)

    # Independent multi-source support
    indicator_sources: dict[str, set[str]] = {}
    for agent_result in (customer, ip, device, txn):
        if not agent_result:
            continue
        for ind in agent_result.risk_indicators:
            indicator_sources.setdefault(ind, set()).add(agent_result.agent)
    multi = [f"{ind} (sources: {', '.join(sorted(srcs))})" for ind, srcs in indicator_sources.items() if len(srcs) > 1]
    if multi:
        supporting.extend([f"multi_source:{m}" for m in multi])

    fired_high = sum(1 for r in fired if r.severity in {"high", "critical"})
    fired_critical = sum(1 for r in fired if r.severity == "critical")
    level = _risk_level(fired_high, fired_critical, ml_score)

    findings = [
        f"{len(fired)} of {len(rules)} correlation rules fired",
        f"Investigation risk level assessed as {level}",
    ]
    if not fired:
        findings.append("No strong rule-based indicators fired — may be inconclusive")
        unresolved.append("Insufficient corroborating evidence across agents")

    llm = get_llm_provider()
    narrative = llm.complete_json(
        system="You narrate conflicts without inventing facts.",
        user="Summarize correlation conflicts.",
        context={
            "task": "correlation_narrative",
            "rules_fired": [r.rule_id for r in fired],
            "conflicts": contradicting,
        },
    )

    next_steps = [
        "Analyst reviews supporting vs contradicting indicators",
        "Do not file STR automatically — prepare draft only if warranted",
    ]
    if unresolved:
        next_steps.append("Resolve missing/unavailable evidence listed in limitations")
    if level in {"high", "critical"}:
        next_steps.append("Prioritize human review of OTP/device/IP evidence chain")

    evidence = []
    for r in fired:
        from app.agents.base import make_evidence

        evidence.append(
            make_evidence(
                agent=AGENT_NAME,
                evidence_type="rule_fired",
                source="rules_engine",
                summary=f"{r.rule_id} fired: {r.summary}",
                data=r.model_dump(),
                confidence=0.8,
                verification_status="suspicious",
                id_parts=(r.rule_id,),
            )
        )

    return CorrelationResult(
        agent=AGENT_NAME,
        status="completed",
        findings=findings,
        evidence=evidence,
        risk_indicators=[r.rule_id for r in fired],
        confidence=0.75 if fired else 0.5,
        limitations=list(dict.fromkeys(unresolved)),
        implementation="rules_llm_assist",
        investigation_risk_level=level,  # type: ignore[arg-type]
        rules=rules,
        supporting_indicators=supporting,
        contradicting_indicators=contradicting,
        unresolved_questions=list(dict.fromkeys(unresolved)),
        recommended_next_steps=next_steps,
        metadata={"llm_assist": narrative},
    )
