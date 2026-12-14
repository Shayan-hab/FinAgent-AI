"""Allowlisted read-only customer investigation tools."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.customer import Account, Customer
from app.models.transaction import Transaction


def get_customer_profile(db: Session, customer_id: UUID) -> dict[str, Any] | None:
    customer = db.get(Customer, customer_id)
    if customer is None:
        return None
    return {
        "customer_id": str(customer.id),
        "customer_reference": customer.customer_reference,
        "full_name": customer.full_name,
        "account_status": customer.account_status,
        "customer_risk_category": customer.customer_risk_category,
        "province": customer.province,
        "city": customer.city,
        "district": customer.district,
        "is_synthetic": customer.is_synthetic,
        "account_created_at": customer.account_created_at.isoformat()
        if customer.account_created_at
        else None,
    }


def get_customer_accounts(db: Session, customer_id: UUID) -> list[dict[str, Any]]:
    rows = db.scalars(select(Account).where(Account.customer_id == customer_id)).all()
    return [
        {
            "account_id": str(a.id),
            "account_reference": a.account_reference,
            "account_type": a.account_type,
            "currency": a.currency,
            "account_status": a.account_status,
            "available_balance": str(a.available_balance),
        }
        for a in rows
    ]


def get_spending_stats(
    db: Session,
    customer_id: UUID,
    *,
    before: datetime,
    window_hours: int = 24 * 30,
) -> dict[str, Any]:
    window_start = before - timedelta(hours=window_hours)
    avg_amt = db.scalar(
        select(func.avg(Transaction.amount_pkr)).where(
            Transaction.customer_id == customer_id,
            Transaction.timestamp < before,
        )
    )
    count_window = db.scalar(
        select(func.count()).select_from(Transaction).where(
            Transaction.customer_id == customer_id,
            Transaction.timestamp >= window_start,
            Transaction.timestamp < before,
        )
    ) or 0
    max_amt = db.scalar(
        select(func.max(Transaction.amount_pkr)).where(
            Transaction.customer_id == customer_id,
            Transaction.timestamp < before,
        )
    )
    return {
        "average_amount_pkr": float(avg_amt or 0),
        "max_amount_pkr": float(max_amt or 0),
        "txn_count_window": int(count_window),
        "window_hours": window_hours,
        "before": before.isoformat(),
    }


def compare_amount_to_history(
    amount_pkr: Decimal | float,
    stats: dict[str, Any],
) -> dict[str, Any]:
    avg = float(stats.get("average_amount_pkr") or 0)
    amount = float(amount_pkr)
    ratio = None if avg <= 0 else amount / avg
    return {
        "amount_pkr": amount,
        "historical_average_pkr": avg,
        "ratio_to_average": ratio,
        "is_unusual_amount": bool(ratio is not None and ratio >= 3.0),
    }
