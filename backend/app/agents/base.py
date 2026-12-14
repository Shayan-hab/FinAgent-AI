"""Shared helpers for investigation agents."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from app.schemas.agents import EvidenceItem, InvestigationContext


def evidence_id(agent: str, kind: str, *parts: Any) -> str:
    raw = "|".join([agent, kind, *[str(p) for p in parts]])
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
    return f"ev_{agent[:3]}_{digest}"


def parse_txn_timestamp(ctx: InvestigationContext) -> datetime:
    raw = ctx.transaction_data.get("timestamp")
    if isinstance(raw, datetime):
        return raw if raw.tzinfo else raw.replace(tzinfo=UTC)
    if isinstance(raw, str):
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    return datetime.now(UTC)


def amount_pkr(ctx: InvestigationContext) -> float:
    data = ctx.transaction_data
    for key in ("amount_pkr", "amount"):
        if key in data and data[key] is not None:
            return float(data[key])
    return 0.0


def make_evidence(
    *,
    agent: str,
    evidence_type: str,
    source: str,
    summary: str,
    data: dict[str, Any],
    confidence: float = 0.8,
    verification_status: str = "confirmed",
    id_parts: tuple[Any, ...] | list[Any] = (),
) -> EvidenceItem:
    return EvidenceItem(
        evidence_id=evidence_id(agent, evidence_type, *id_parts),
        evidence_type=evidence_type,
        evidence_source=source,
        summary=summary,
        data=data,
        confidence=confidence,
        verification_status=verification_status,  # type: ignore[arg-type]
    )


def as_uuid(value: UUID | str) -> UUID:
    return value if isinstance(value, UUID) else UUID(str(value))
