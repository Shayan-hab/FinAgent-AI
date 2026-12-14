"""Transaction and authentication log analysis agent — SQL + Python."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from app.agents.base import make_evidence, parse_txn_timestamp
from app.core.enums import TransactionChannel
from app.schemas.agents import AgentResult, InvestigationContext
from app.tools import transaction_tools

AGENT_NAME = "transaction_log_agent"

PAKISTAN_CHANNELS = {c.value for c in TransactionChannel}


def run_transaction_log_agent(db: Session, ctx: InvestigationContext) -> AgentResult:
    before = parse_txn_timestamp(ctx)
    findings: list[str] = []
    indicators: list[str] = []
    limitations: list[str] = []
    evidence = []

    txn = transaction_tools.get_transaction(db, ctx.transaction_id)
    if txn is None:
        # Allow context-only investigation when txn row not yet flushed / unit tests
        txn = {
            "transaction_id": str(ctx.transaction_id),
            **ctx.transaction_data,
        }
        limitations.append("Transaction loaded from investigation context, not DB row")

    channel = txn.get("transaction_channel") or txn.get("channel")
    rail = txn.get("payment_rail") or txn.get("rail")
    evidence.append(
        make_evidence(
            agent=AGENT_NAME,
            evidence_type="transaction_channel",
            source="postgresql",
            summary=f"Channel={channel}, rail={rail}, type={txn.get('transaction_type')}",
            data={
                "transaction_channel": channel,
                "payment_rail": rail,
                "transaction_type": txn.get("transaction_type"),
                "amount_pkr": txn.get("amount_pkr") or txn.get("amount"),
            },
            confidence=0.95,
            id_parts=(ctx.transaction_id,),
        )
    )
    if channel in PAKISTAN_CHANNELS:
        findings.append(f"Recognized Pakistan payment channel: {channel}")
    else:
        findings.append(f"Channel value '{channel}' not in standard Pakistan enum set")
        limitations.append("Unrecognized channel vocabulary")

    if channel in {"raast_p2p", "raast_p2m"}:
        findings.append("Raast instant payment path involved")
    elif channel == "ibft":
        findings.append("IBFT / 1LINK interbank transfer path involved")
    elif channel == "atm":
        findings.append("ATM channel involved")
    elif channel == "branchless_banking":
        findings.append("Branchless banking channel involved")
    elif channel == "pos":
        findings.append("POS channel involved")

    recent = transaction_tools.get_recent_transactions(db, ctx.customer_id, before=before, limit=30)
    breakdown = transaction_tools.channel_breakdown(recent)
    evidence.append(
        make_evidence(
            agent=AGENT_NAME,
            evidence_type="recent_channel_mix",
            source="postgresql",
            summary=f"Recent channel mix across {len(recent)} prior transactions",
            data={"breakdown": breakdown, "count": len(recent)},
            confidence=0.85,
            id_parts=(ctx.customer_id,),
        )
    )

    burst = transaction_tools.count_transfers_in_window(
        db, ctx.customer_id, before=before, minutes=15
    )
    evidence.append(
        make_evidence(
            agent=AGENT_NAME,
            evidence_type="velocity_15m",
            source="postgresql",
            summary=f"{burst} transfers in 15 minutes ending at transaction time",
            data={"transfer_count_15m": burst},
            confidence=0.9,
            verification_status="suspicious" if burst >= 5 else "confirmed",
            id_parts=(ctx.customer_id, before.isoformat()),
        )
    )
    if burst >= 5:
        findings.append("Rapid successive transfers detected in 15-minute window")
        indicators.append("velocity_burst_15m")

    ben24 = transaction_tools.distinct_beneficiaries_24h(db, ctx.customer_id, before=before)
    if ben24 >= 5:
        findings.append(f"High distinct beneficiary count in 24h: {ben24}")
        indicators.append("high_beneficiary_count_24h")

    auth_events = transaction_tools.get_auth_events(db, ctx.customer_id, before=before, hours=24)
    failures = [e for e in auth_events if e["event_status"] == "failure" or "fail" in e["event_type"]]
    otp_fails = [e for e in auth_events if e["event_type"] == "otp_failure"]
    evidence.append(
        make_evidence(
            agent=AGENT_NAME,
            evidence_type="auth_events_24h",
            source="postgresql",
            summary=f"{len(auth_events)} auth events; {len(otp_fails)} OTP failures",
            data={"events": auth_events[-20:], "otp_failures": len(otp_fails)},
            confidence=0.85,
            verification_status="suspicious" if otp_fails else "confirmed",
            id_parts=(ctx.customer_id,),
        )
    )
    if otp_fails and any(e["event_type"] in {"login_success", "otp_success"} for e in auth_events):
        findings.append("OTP/login failures followed by successful auth before transaction window")
        indicators.append("failed_auth_then_success")

    if not recent:
        limitations.append("Limited prior transaction history for sequence analysis")

    return AgentResult(
        agent=AGENT_NAME,
        status="completed",
        findings=findings,
        evidence=evidence,
        risk_indicators=indicators,
        confidence=0.8 if not limitations else 0.6,
        limitations=limitations,
        implementation="python_sql",
        metadata={
            "transfer_count_15m": burst,
            "beneficiary_count_24h": ben24,
            "channel": channel,
        },
    )
