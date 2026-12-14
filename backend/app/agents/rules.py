"""Configurable evidence rules for fraud correlation (deterministic)."""

from __future__ import annotations

from typing import Any

from app.schemas.agents import AgentResult, InvestigationContext, RuleResult


def _amt(ctx: InvestigationContext) -> float:
    data = ctx.transaction_data
    for key in ("amount_pkr", "amount"):
        if data.get(key) is not None:
            return float(data[key])
    return 0.0


def _collect_indicators(*results: AgentResult | None) -> set[str]:
    out: set[str] = set()
    for r in results:
        if r:
            out.update(r.risk_indicators)
    return out


def _evidence_ids(*results: AgentResult | None) -> list[str]:
    ids: list[str] = []
    for r in results:
        if r:
            ids.extend(e.evidence_id for e in r.evidence)
    return ids


def evaluate_rules(
    ctx: InvestigationContext,
    *,
    customer: AgentResult | None = None,
    ip: AgentResult | None = None,
    device: AgentResult | None = None,
    txn: AgentResult | None = None,
) -> list[RuleResult]:
    indicators = _collect_indicators(customer, ip, device, txn)
    meta_txn = (txn.metadata if txn else {}) or {}
    meta_device = (device.metadata if device else {}) or {}
    ml = ctx.ml_prediction or {}
    risk_score = int(ml.get("risk_score") or 0)
    channel = ctx.transaction_data.get("transaction_channel") or ctx.transaction_data.get("channel")
    amount = _amt(ctx)

    # Pull stats from customer evidence if present
    avg = 0.0
    if customer:
        for ev in customer.evidence:
            if ev.evidence_type == "spending_stats":
                avg = float(ev.data.get("average_amount_pkr") or 0)

    rules: list[RuleResult] = []

    burst = int(meta_txn.get("transfer_count_15m") or 0)
    rules.append(
        RuleResult(
            rule_id="VEL_BURST_15M",
            fired=burst >= 5 or "velocity_burst_15m" in indicators,
            severity="high",
            summary=f"Transfers in 15m window: {burst}",
            inputs={"transfer_count_15m": burst},
            evidence_refs=_evidence_ids(txn),
        )
    )

    new_device = "new_device" in indicators
    high_amt = avg > 0 and amount >= 3 * avg
    rules.append(
        RuleResult(
            rule_id="NEW_DEVICE_HIGH_AMT",
            fired=new_device and high_amt,
            severity="high",
            summary="First-seen device combined with high amount vs history",
            inputs={"new_device": new_device, "amount": amount, "avg": avg},
            evidence_refs=_evidence_ids(device, customer),
        )
    )

    if customer:
        for ev in customer.evidence:
            if ev.evidence_type == "amount_comparison" and ev.verification_status == "suspicious":
                high_amt = True

    beneficiary_new = ctx.transaction_data.get("beneficiary_first_seen") in (1, True, "1")
    rules.append(
        RuleResult(
            rule_id="NEW_BENEFICIARY_RAAST",
            fired=bool(
                channel in {"raast_p2p", "raast_p2m"}
                and (beneficiary_new or (high_amt and new_device))
            ),
            severity="high",
            summary="Raast transfer with new beneficiary and/or new-device high amount pattern",
            inputs={"channel": channel, "beneficiary_new": beneficiary_new, "new_device": new_device},
            evidence_refs=_evidence_ids(txn, customer, device),
        )
    )

    otp = int(meta_device.get("otp_failure_count_24h") or 0)
    rules.append(
        RuleResult(
            rule_id="OTP_FAIL_THEN_TXN",
            fired=otp >= 2 or "otp_failures_before_txn" in indicators or "failed_auth_then_success" in indicators,
            severity="critical",
            summary=f"OTP failures before transaction (count={otp})",
            inputs={"otp_failure_count_24h": otp},
            evidence_refs=_evidence_ids(device, txn),
        )
    )

    rules.append(
        RuleResult(
            rule_id="ATM_DEVIATION",
            fired=channel == "atm" and high_amt,
            severity="medium",
            summary="ATM withdrawal unusually high vs customer average",
            inputs={"channel": channel, "amount": amount, "avg": avg},
            evidence_refs=_evidence_ids(txn, customer),
        )
    )

    ben24 = int(meta_txn.get("beneficiary_count_24h") or 0)
    rules.append(
        RuleResult(
            rule_id="MULE_FAN_OUT",
            fired=ben24 >= 5 or "high_beneficiary_count_24h" in indicators,
            severity="high",
            summary=f"Distinct beneficiaries in 24h: {ben24}",
            inputs={"beneficiary_count_24h": ben24},
            evidence_refs=_evidence_ids(txn),
        )
    )

    rules.append(
        RuleResult(
            rule_id="SHARED_DEVICE_MULTI_CUST",
            fired="shared_device_multi_customer" in indicators,
            severity="high",
            summary="Device linked to multiple customers",
            inputs={},
            evidence_refs=_evidence_ids(device),
        )
    )

    rules.append(
        RuleResult(
            rule_id="TI_MALICIOUS_IP",
            fired="ti_malicious_ip" in indicators,
            severity="critical",
            summary="Threat intelligence flagged IP as malicious",
            inputs={},
            evidence_refs=_evidence_ids(ip),
        )
    )

    fired_count = sum(1 for r in rules if r.fired)
    rules.append(
        RuleResult(
            rule_id="CONFLICT_LOW_ML_HIGH_RULE",
            fired=fired_count >= 2 and risk_score < 50,
            severity="medium",
            summary="Multiple rules fired but ML risk score is moderate/low — analyst review needed",
            inputs={"fired_rules": fired_count, "ml_risk_score": risk_score},
            evidence_refs=[],
        )
    )

    return rules
