"""STR report generation agent — LLM + Pydantic, evidence-grounded only."""

from __future__ import annotations

from typing import Any

from app.core.config import get_settings
from app.integrations.llm import get_llm_provider
from app.schemas.agents import (
    AgentResult,
    CorrelationResult,
    InvestigationContext,
    StrDraftContent,
)

AGENT_NAME = "str_generation_agent"


def run_str_generation_agent(
    ctx: InvestigationContext,
    *,
    customer: AgentResult | None = None,
    ip: AgentResult | None = None,
    device: AgentResult | None = None,
    txn: AgentResult | None = None,
    correlation: CorrelationResult | None = None,
) -> tuple[AgentResult, StrDraftContent]:
    settings = get_settings()
    agent_summaries: dict[str, Any] = {}
    supporting_ids: list[str] = []
    contradicting_ids: list[str] = []
    missing: list[str] = []
    reasons: list[str] = []

    for result in (customer, ip, device, txn, correlation):
        if result is None:
            continue
        agent_summaries[result.agent] = {
            "status": result.status,
            "findings": result.findings,
            "risk_indicators": result.risk_indicators,
            "limitations": result.limitations,
            "confidence": result.confidence,
        }
        for ev in result.evidence:
            if ev.verification_status == "suspicious":
                supporting_ids.append(ev.evidence_id)
                reasons.append(ev.summary)
            elif ev.verification_status == "confirmed":
                # confirmed can still support chronology
                pass
            elif ev.verification_status == "unavailable":
                missing.append(ev.summary)
        missing.extend(result.limitations)

    if correlation:
        for item in correlation.contradicting_indicators:
            contradicting_ids.append(item)
        reasons.extend(correlation.supporting_indicators[:10])

    llm = get_llm_provider()
    narrative = llm.complete_json(
        system="Draft STR text using only supplied evidence IDs. Do not invent facts.",
        user="Prepare STR narrative.",
        context={
            "task": "str_draft",
            "supporting_evidence_ids": supporting_ids,
        },
    )

    draft = StrDraftContent(
        template_id=settings.str_template_id,
        case_reference=str(ctx.investigation_id) if ctx.investigation_id else None,
        transaction_summary={
            k: ctx.transaction_data.get(k)
            for k in (
                "transaction_reference",
                "amount_pkr",
                "amount",
                "currency",
                "transaction_channel",
                "payment_rail",
                "beneficiary_account_ref",
                "source_ip",
                "device_fingerprint",
                "timestamp",
                "city",
                "province",
            )
            if k in ctx.transaction_data
        },
        customer_summary={"customer_id": str(ctx.customer_id)},
        reason_for_suspicion=list(dict.fromkeys(reasons))[:20],
        ml_prediction=ctx.ml_prediction or {},
        agent_summaries=agent_summaries,
        supporting_evidence_ids=list(dict.fromkeys(supporting_ids)),
        contradicting_evidence_ids=[str(x) for x in contradicting_ids],
        missing_information=list(dict.fromkeys(missing))[:20],
        chronology=[
            f"Transaction timestamp: {ctx.transaction_data.get('timestamp')}",
            f"ML risk_score: {(ctx.ml_prediction or {}).get('risk_score')}",
            f"Correlation level: {correlation.investigation_risk_level if correlation else 'n/a'}",
        ],
        risk_assessment=(
            correlation.investigation_risk_level if correlation else "inconclusive"
        ),
        analyst_checklist=[
            "Verify evidence IDs cited in reason_for_suspicion",
            "Confirm no auto-filing — compliance department decides FMU submission",
            "Review contradicting indicators and missing information",
            "Confirm Pakistan channel context (Raast/IBFT/ATM/etc.) is correct",
            narrative.get("narrative", ""),
        ],
    )

    agent_result = AgentResult(
        agent=AGENT_NAME,
        status="completed",
        findings=[
            "STR preparation draft generated as DRAFT",
            "Draft is evidence-grounded and not submitted to FMU",
        ],
        evidence=[],
        risk_indicators=[],
        confidence=0.7 if supporting_ids else 0.4,
        limitations=[
            "LLM/mock narrative must not be treated as verified fact",
            "Actual FMU filing remains a human compliance process",
        ],
        implementation="llm_pydantic",
        metadata={"str_draft": draft.model_dump(), "llm_assist": narrative},
    )
    return agent_result, draft
