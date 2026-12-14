"""Allowlisted transaction and auth-log tools."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.device import AuthenticationLog
from app.models.transaction import FraudPrediction, Transaction


def get_transaction(db: Session, transaction_id: UUID) -> dict[str, Any] | None:
    txn = db.get(Transaction, transaction_id)
    if txn is None:
        return None
    return {
        "transaction_id": str(txn.id),
        "transaction_reference": txn.transaction_reference,
        "customer_id": str(txn.customer_id),
        "account_id": str(txn.account_id),
        "amount": str(txn.amount),
        "amount_pkr": str(txn.amount_pkr),
        "currency": txn.currency,
        "transaction_channel": txn.transaction_channel,
        "payment_rail": txn.payment_rail,
        "transaction_type": txn.transaction_type,
        "beneficiary_account_ref": txn.beneficiary_account_ref,
        "source_ip": txn.source_ip,
        "device_fingerprint": txn.device_fingerprint,
        "province": txn.province,
        "city": txn.city,
        "timestamp": txn.timestamp.isoformat(),
        "risk_category": txn.risk_category,
        "is_synthetic": txn.is_synthetic,
    }


def get_prediction_for_transaction(db: Session, transaction_id: UUID) -> dict[str, Any] | None:
    pred = db.scalar(
        select(FraudPrediction).where(FraudPrediction.transaction_id == transaction_id)
    )
    if pred is None:
        return None
    return {
        "fraud_probability": float(pred.fraud_probability),
        "risk_score": pred.risk_score,
        "predicted_class": pred.predicted_class,
        "model_name": pred.model_name,
        "model_version": pred.model_version,
        "data_tier": pred.data_tier,
        "feature_explanations": pred.feature_explanations,
    }


def get_recent_transactions(
    db: Session,
    customer_id: UUID,
    *,
    before: datetime,
    limit: int = 50,
) -> list[dict[str, Any]]:
    rows = db.scalars(
        select(Transaction)
        .where(Transaction.customer_id == customer_id, Transaction.timestamp < before)
        .order_by(Transaction.timestamp.desc())
        .limit(limit)
    ).all()
    return [
        {
            "transaction_id": str(t.id),
            "amount_pkr": str(t.amount_pkr),
            "channel": t.transaction_channel,
            "rail": t.payment_rail,
            "type": t.transaction_type,
            "beneficiary_account_ref": t.beneficiary_account_ref,
            "timestamp": t.timestamp.isoformat(),
        }
        for t in rows
    ]


def count_transfers_in_window(
    db: Session,
    customer_id: UUID,
    *,
    before: datetime,
    minutes: int = 15,
) -> int:
    start = before - timedelta(minutes=minutes)
    return int(
        db.scalar(
            select(func.count()).select_from(Transaction).where(
                Transaction.customer_id == customer_id,
                Transaction.transaction_type == "transfer",
                Transaction.timestamp >= start,
                Transaction.timestamp <= before,
            )
        )
        or 0
    )


def distinct_beneficiaries_24h(
    db: Session,
    customer_id: UUID,
    *,
    before: datetime,
) -> int:
    start = before - timedelta(hours=24)
    return int(
        db.scalar(
            select(func.count(func.distinct(Transaction.beneficiary_account_ref))).where(
                Transaction.customer_id == customer_id,
                Transaction.timestamp >= start,
                Transaction.timestamp <= before,
                Transaction.beneficiary_account_ref.is_not(None),
            )
        )
        or 0
    )


def get_auth_events(
    db: Session,
    customer_id: UUID,
    *,
    before: datetime,
    hours: int = 24,
) -> list[dict[str, Any]]:
    start = before - timedelta(hours=hours)
    rows = db.scalars(
        select(AuthenticationLog)
        .where(
            AuthenticationLog.customer_id == customer_id,
            AuthenticationLog.timestamp >= start,
            AuthenticationLog.timestamp <= before,
        )
        .order_by(AuthenticationLog.timestamp.asc())
    ).all()
    return [
        {
            "event_type": e.event_type,
            "event_status": e.event_status,
            "source_ip": e.source_ip,
            "device_identifier": e.device_identifier,
            "timestamp": e.timestamp.isoformat(),
        }
        for e in rows
    ]


def channel_breakdown(transactions: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for t in transactions:
        ch = t.get("channel") or "unknown"
        counts[ch] = counts.get(ch, 0) + 1
    return counts
