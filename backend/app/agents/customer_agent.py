"""Customer behavior investigation agent — Python + SQL + stats."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.agents.base import amount_pkr, make_evidence, parse_txn_timestamp
from app.schemas.agents import AgentResult, InvestigationContext
from app.tools import customer_tools


AGENT_NAME = "customer_behavior_agent"


def run_customer_behavior_agent(db: Session, ctx: InvestigationContext) -> AgentResult:
    before = parse_txn_timestamp(ctx)
    findings: list[str] = []
    indicators: list[str] = []
    limitations: list[str] = []
    evidence = []

    profile = customer_tools.get_customer_profile(db, ctx.customer_id)
    if profile is None:
        return AgentResult(
            agent=AGENT_NAME,
            status="failed",
            findings=["Customer profile not found"],
            confidence=0.0,
            limitations=["Missing customer record"],
            errors=["customer_not_found"],
            implementation="python_sql",
        )

    evidence.append(
        make_evidence(
            agent=AGENT_NAME,
            evidence_type="customer_profile",
            source="postgresql",
            summary=f"Customer {profile['customer_reference']} status={profile['account_status']}",
            data=profile,
            confidence=0.95,
            id_parts=(profile["customer_id"],),
        )
    )

    stats = customer_tools.get_spending_stats(db, ctx.customer_id, before=before)
    evidence.append(
        make_evidence(
            agent=AGENT_NAME,
            evidence_type="spending_stats",
            source="postgresql",
            summary=(
                f"Historical avg PKR {stats['average_amount_pkr']:.2f}; "
                f"{stats['txn_count_window']} txns in window"
            ),
            data=stats,
            confidence=0.9,
            id_parts=(ctx.customer_id, before.isoformat()),
        )
    )

    comparison = customer_tools.compare_amount_to_history(amount_pkr(ctx), stats)
    evidence.append(
        make_evidence(
            agent=AGENT_NAME,
            evidence_type="amount_comparison",
            source="python_stats",
            summary=(
                f"Amount PKR {comparison['amount_pkr']:.2f} vs avg "
                f"{comparison['historical_average_pkr']:.2f}"
            ),
            data=comparison,
            confidence=0.85,
            verification_status="suspicious" if comparison["is_unusual_amount"] else "confirmed",
            id_parts=(ctx.transaction_id,),
        )
    )

    if comparison["is_unusual_amount"]:
        findings.append("Transaction amount is unusually high vs customer historical average (PKR)")
        indicators.append("unusual_amount_vs_history")
    else:
        findings.append("Transaction amount is within typical historical range (or insufficient history)")

    if stats["txn_count_window"] >= 10:
        findings.append("Elevated transaction frequency in recent window")
        indicators.append("elevated_velocity")

    city = ctx.transaction_data.get("city")
    if city and profile.get("city") and city != profile.get("city"):
        findings.append(f"Transaction city {city} differs from customer profile city {profile['city']}")
        indicators.append("location_mismatch")
        limitations.append("Profile city may be outdated; treat as weak signal")

    if stats["average_amount_pkr"] <= 0:
        limitations.append("No prior transactions for average — amount comparison limited")

    confidence = 0.85 if not limitations else 0.65
    return AgentResult(
        agent=AGENT_NAME,
        status="completed",
        findings=findings,
        evidence=evidence,
        risk_indicators=indicators,
        confidence=confidence,
        limitations=limitations,
        implementation="python_sql",
        metadata={"currency": "PKR"},
    )
