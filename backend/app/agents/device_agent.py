"""Device fingerprint investigation agent — Python + SQL."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.agents.base import make_evidence, parse_txn_timestamp
from app.schemas.agents import AgentResult, InvestigationContext
from app.tools import device_tools

AGENT_NAME = "device_investigation_agent"


def run_device_investigation_agent(db: Session, ctx: InvestigationContext) -> AgentResult:
    before = parse_txn_timestamp(ctx)
    device_id = ctx.transaction_data.get("device_fingerprint")
    findings: list[str] = []
    indicators: list[str] = []
    limitations: list[str] = []
    evidence = []

    known = device_tools.is_known_device(db, ctx.customer_id, device_id)
    evidence.append(
        make_evidence(
            agent=AGENT_NAME,
            evidence_type="device_known_check",
            source="postgresql",
            summary=(
                "Device known to customer"
                if known.get("known")
                else "Device first-seen / unknown for customer"
            ),
            data=known,
            confidence=0.9 if device_id else 0.3,
            verification_status="suspicious" if known.get("first_seen") else "confirmed",
            id_parts=(device_id or "none",),
        )
    )
    if not device_id:
        limitations.append("No device fingerprint on transaction")
    elif known.get("first_seen"):
        findings.append("Transaction performed from a first-seen / unknown device")
        indicators.append("new_device")
    else:
        findings.append("Device previously associated with customer")
        if known.get("is_trusted"):
            findings.append("Device marked trusted")

    devices = device_tools.list_customer_devices(db, ctx.customer_id)
    evidence.append(
        make_evidence(
            agent=AGENT_NAME,
            evidence_type="device_inventory",
            source="postgresql",
            summary=f"{len(devices)} known devices for customer",
            data={"devices": devices},
            confidence=0.9,
            id_parts=(ctx.customer_id,),
        )
    )

    shared_count = device_tools.shared_device_customer_count(db, device_id)
    if device_id and shared_count > 1:
        findings.append(
            f"Device identifier linked to {shared_count} customers (possible shared/mule signal)"
        )
        indicators.append("shared_device_multi_customer")
        evidence.append(
            make_evidence(
                agent=AGENT_NAME,
                evidence_type="shared_device",
                source="postgresql",
                summary=f"Shared device across {shared_count} customers",
                data={"device_identifier": device_id, "customer_count": shared_count},
                confidence=0.75,
                verification_status="suspicious",
                id_parts=(device_id,),
            )
        )

    # OTP failures in 24h before txn
    otp_count = 0
    if device_id:
        # reuse tool with filter; count in last 24h by scanning auth via device tool helper
        from app.tools.transaction_tools import get_auth_events

        events = get_auth_events(db, ctx.customer_id, before=before, hours=24)
        otp_count = sum(1 for e in events if e["event_type"] == "otp_failure")
        evidence.append(
            make_evidence(
                agent=AGENT_NAME,
                evidence_type="otp_failures_24h",
                source="postgresql",
                summary=f"{otp_count} OTP failures in 24h before transaction",
                data={"otp_failure_count_24h": otp_count, "window_end": before.isoformat()},
                confidence=0.85,
                verification_status="suspicious" if otp_count >= 2 else "confirmed",
                id_parts=(ctx.customer_id, before.isoformat()),
            )
        )
        if otp_count >= 2:
            findings.append("Multiple OTP failures observed shortly before transaction")
            indicators.append("otp_failures_before_txn")

    confidence = 0.8 if device_id else 0.4
    return AgentResult(
        agent=AGENT_NAME,
        status="completed",
        findings=findings,
        evidence=evidence,
        risk_indicators=indicators,
        confidence=confidence,
        limitations=limitations,
        implementation="python_sql",
        metadata={"otp_failure_count_24h": otp_count},
    )
