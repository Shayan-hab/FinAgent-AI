"""IP and threat intelligence agent — TI adapters + Python."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.agents.base import make_evidence, parse_txn_timestamp
from app.integrations.threat_intelligence import get_threat_intel_provider
from app.schemas.agents import AgentResult, InvestigationContext
from app.tools import ip_tools

AGENT_NAME = "ip_intelligence_agent"


def run_ip_intelligence_agent(db: Session, ctx: InvestigationContext) -> AgentResult:
    before = parse_txn_timestamp(ctx)
    ip = ctx.transaction_data.get("source_ip")
    findings: list[str] = []
    indicators: list[str] = []
    limitations: list[str] = []
    evidence = []

    classification = ip_tools.classify_ip(ip)
    evidence.append(
        make_evidence(
            agent=AGENT_NAME,
            evidence_type="ip_classification",
            source="python",
            summary=f"IP classification for {classification.get('ip')}",
            data=classification,
            confidence=0.95 if classification.get("valid") else 0.4,
            verification_status="confirmed" if classification.get("valid") else "unavailable",
            id_parts=(ip or "none",),
        )
    )
    if not classification.get("valid"):
        limitations.append(classification.get("limitation") or "IP unavailable/invalid")
        return AgentResult(
            agent=AGENT_NAME,
            status="partial",
            findings=["Unable to fully investigate IP"],
            evidence=evidence,
            risk_indicators=[],
            confidence=0.3,
            limitations=limitations,
            implementation="threat_intel_python",
        )

    if classification.get("is_private"):
        findings.append("Source IP is private/reserved — less meaningful for public TI")
        limitations.append("Private IP: external reputation often not applicable")

    history = ip_tools.ip_seen_before(db, ctx.customer_id, ip, before=before)
    evidence.append(
        make_evidence(
            agent=AGENT_NAME,
            evidence_type="ip_history",
            source="postgresql",
            summary=(
                f"IP {'seen' if history['seen_before'] else 'NOT seen'} in customer history before txn"
            ),
            data=history,
            confidence=0.9,
            verification_status="suspicious" if not history["seen_before"] else "confirmed",
            id_parts=(ip,),
        )
    )
    if not history["seen_before"]:
        findings.append("Source IP not previously associated with this customer")
        indicators.append("new_ip_for_customer")
    else:
        findings.append("Source IP has prior association with this customer")

    provider = get_threat_intel_provider()
    ti = provider.lookup_ip(str(ip))
    status = ti.get("status")
    evidence.append(
        make_evidence(
            agent=AGENT_NAME,
            evidence_type="threat_intelligence",
            source=f"threat_intel:{ti.get('provider')}",
            summary=ti.get("note") or f"TI status={status}",
            data=ti,
            confidence=0.7 if status == "ok" else 0.2,
            verification_status=(
                "suspicious"
                if ti.get("is_malicious")
                else ("unavailable" if status != "ok" else "confirmed")
            ),
            id_parts=(ip, ti.get("provider")),
        )
    )
    if status != "ok":
        limitations.append(ti.get("reason") or "Threat intelligence unavailable")
    elif ti.get("labeled_mock"):
        limitations.append("Threat intelligence result is from labeled MOCK provider")
    if ti.get("is_malicious"):
        findings.append("Threat intelligence indicates malicious reputation for IP")
        indicators.append("ti_malicious_ip")
    if ti.get("is_vpn_or_proxy"):
        findings.append("IP associated with VPN/proxy/hosting indicator (not proof of fraud)")
        indicators.append("vpn_or_proxy_indicator")
        limitations.append("VPN/hosting alone is not proof of malicious activity")

    historical = ip_tools.historical_customer_ips(db, ctx.customer_id, before=before)
    evidence.append(
        make_evidence(
            agent=AGENT_NAME,
            evidence_type="historical_ips",
            source="postgresql",
            summary=f"{len(historical)} historical IPs retrieved for customer",
            data={"ips": historical[:20]},
            confidence=0.85,
            id_parts=(ctx.customer_id,),
        )
    )

    confidence = 0.8 if not limitations else 0.55
    return AgentResult(
        agent=AGENT_NAME,
        status="completed",
        findings=findings,
        evidence=evidence,
        risk_indicators=indicators,
        confidence=confidence,
        limitations=limitations,
        implementation="threat_intel_python",
    )
