"""Build customer feature snapshots from PostgreSQL (authoritative source)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.customer import Account, Beneficiary, Customer
from app.models.device import AuthenticationLog, DeviceFingerprint
from app.models.investigation import Investigation
from app.models.transaction import Transaction


def _as_float(value: Decimal | float | int | None, default: float = 0.0) -> float:
    if value is None:
        return default
    return float(value)


def build_customer_features(
    db: Session,
    customer_id: UUID,
    *,
    as_of: datetime | None = None,
    device_fingerprint: str | None = None,
    source_ip: str | None = None,
    beneficiary_account_ref: str | None = None,
) -> dict[str, Any]:
    """
    Leakage-safe feature snapshot using only events strictly before `as_of`.
    """
    as_of = as_of or datetime.now(UTC)
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise ValueError(f"Customer not found: {customer_id}")

    account = db.scalar(
        select(Account).where(Account.customer_id == customer_id).order_by(Account.created_at.asc())
    )
    account_age_days = 0.0
    if account is not None:
        created = account.created_at
        if created.tzinfo is None:
            created = created.replace(tzinfo=UTC)
        account_age_days = max(0.0, (as_of - created).total_seconds() / 86400.0)
    elif customer.account_created_at is not None:
        created = customer.account_created_at
        if created.tzinfo is None:
            created = created.replace(tzinfo=UTC)
        account_age_days = max(0.0, (as_of - created).total_seconds() / 86400.0)

    window_24h = as_of - timedelta(hours=24)
    window_1h = as_of - timedelta(hours=1)

    avg_amt = db.scalar(
        select(func.avg(Transaction.amount_pkr)).where(
            Transaction.customer_id == customer_id,
            Transaction.timestamp < as_of,
        )
    )
    velocity_24h = db.scalar(
        select(func.count()).select_from(Transaction).where(
            Transaction.customer_id == customer_id,
            Transaction.timestamp >= window_24h,
            Transaction.timestamp < as_of,
        )
    ) or 0
    velocity_1h = db.scalar(
        select(func.count()).select_from(Transaction).where(
            Transaction.customer_id == customer_id,
            Transaction.timestamp >= window_1h,
            Transaction.timestamp < as_of,
        )
    ) or 0
    transfer_freq = db.scalar(
        select(func.count()).select_from(Transaction).where(
            Transaction.customer_id == customer_id,
            Transaction.transaction_type == "transfer",
            Transaction.timestamp >= window_24h,
            Transaction.timestamp < as_of,
        )
    ) or 0
    beneficiary_count_24h = db.scalar(
        select(func.count(func.distinct(Transaction.beneficiary_account_ref))).where(
            Transaction.customer_id == customer_id,
            Transaction.timestamp >= window_24h,
            Transaction.timestamp < as_of,
            Transaction.beneficiary_account_ref.is_not(None),
        )
    ) or 0

    failed_logins = db.scalar(
        select(func.count()).select_from(AuthenticationLog).where(
            AuthenticationLog.customer_id == customer_id,
            AuthenticationLog.event_type.in_(["login_failure", "login_failed"]),
            AuthenticationLog.timestamp >= window_24h,
            AuthenticationLog.timestamp < as_of,
        )
    ) or 0
    otp_failures = db.scalar(
        select(func.count()).select_from(AuthenticationLog).where(
            AuthenticationLog.customer_id == customer_id,
            AuthenticationLog.event_type == "otp_failure",
            AuthenticationLog.timestamp >= window_24h,
            AuthenticationLog.timestamp < as_of,
        )
    ) or 0

    known_devices = {
        row.device_identifier
        for row in db.scalars(
            select(DeviceFingerprint).where(DeviceFingerprint.customer_id == customer_id)
        ).all()
    }
    new_device = 0
    device_first_seen = 0
    if device_fingerprint:
        if device_fingerprint not in known_devices:
            new_device = 1
            device_first_seen = 1
        else:
            # First-seen relative to as_of: no auth/device activity before as_of
            prior = db.scalar(
                select(func.count()).select_from(DeviceFingerprint).where(
                    DeviceFingerprint.customer_id == customer_id,
                    DeviceFingerprint.device_identifier == device_fingerprint,
                    DeviceFingerprint.first_seen_at < as_of,
                )
            ) or 0
            device_first_seen = 0 if prior else 1
            new_device = device_first_seen

    ip_first_seen = 0
    if source_ip:
        prior_ip = db.scalar(
            select(func.count()).select_from(Transaction).where(
                Transaction.customer_id == customer_id,
                Transaction.source_ip == source_ip,
                Transaction.timestamp < as_of,
            )
        ) or 0
        prior_auth_ip = db.scalar(
            select(func.count()).select_from(AuthenticationLog).where(
                AuthenticationLog.customer_id == customer_id,
                AuthenticationLog.source_ip == source_ip,
                AuthenticationLog.timestamp < as_of,
            )
        ) or 0
        ip_first_seen = 0 if (prior_ip + prior_auth_ip) else 1

    beneficiary_first_seen = 0
    relationship = "known"
    if beneficiary_account_ref:
        prior_ben = db.scalar(
            select(func.count()).select_from(Beneficiary).where(
                Beneficiary.customer_id == customer_id,
                Beneficiary.beneficiary_account_ref == beneficiary_account_ref,
                Beneficiary.first_seen_at < as_of,
            )
        ) or 0
        prior_ben_txn = db.scalar(
            select(func.count()).select_from(Transaction).where(
                Transaction.customer_id == customer_id,
                Transaction.beneficiary_account_ref == beneficiary_account_ref,
                Transaction.timestamp < as_of,
            )
        ) or 0
        if prior_ben + prior_ben_txn == 0:
            beneficiary_first_seen = 1
            relationship = "new"

    previous_suspicious = db.scalar(
        select(func.count()).select_from(Investigation).where(
            Investigation.customer_id == customer_id,
            Investigation.created_at < as_of,
        )
    ) or 0

    hour = as_of.hour
    unusual_hour = 1 if hour < 5 or hour >= 23 else 0

    return {
        "schema_version": "v1",
        "customer_id": str(customer_id),
        "computed_at": as_of.isoformat(),
        "source": "postgresql",
        "customer_average_transaction_amount": _as_float(avg_amt, 0.0),
        "customer_transaction_velocity": float(velocity_24h),
        "transactions_last_hour": float(velocity_1h),
        "account_age_days": float(account_age_days),
        "failed_login_count": int(failed_logins),
        "otp_failure_count": int(otp_failures),
        "new_device_indicator": int(new_device),
        "device_first_seen": int(device_first_seen),
        "ip_first_seen": int(ip_first_seen),
        "beneficiary_first_seen": int(beneficiary_first_seen),
        "unusual_transaction_hour": int(unusual_hour),
        "unusual_location_indicator": 0,
        "account_transfer_frequency": float(transfer_freq),
        "beneficiary_count_24h": int(beneficiary_count_24h),
        "previous_suspicious_activity": 1 if previous_suspicious else 0,
        "sender_receiver_relationship": relationship,
        "stale": False,
    }


def build_recent_transactions(db: Session, customer_id: UUID, *, limit: int = 20) -> dict[str, Any]:
    rows = db.scalars(
        select(Transaction)
        .where(Transaction.customer_id == customer_id)
        .order_by(Transaction.timestamp.desc())
        .limit(limit)
    ).all()
    return {
        "schema_version": "v1",
        "customer_id": str(customer_id),
        "source": "postgresql",
        "items": [
            {
                "transaction_id": str(t.id),
                "transaction_reference": t.transaction_reference,
                "amount_pkr": str(t.amount_pkr),
                "channel": t.transaction_channel,
                "timestamp": t.timestamp.isoformat(),
                "risk_category": t.risk_category,
            }
            for t in rows
        ],
    }


def build_known_devices(db: Session, customer_id: UUID) -> dict[str, Any]:
    rows = db.scalars(
        select(DeviceFingerprint).where(DeviceFingerprint.customer_id == customer_id)
    ).all()
    return {
        "schema_version": "v1",
        "customer_id": str(customer_id),
        "source": "postgresql",
        "items": [
            {
                "device_identifier": d.device_identifier,
                "browser": d.browser,
                "operating_system": d.operating_system,
                "is_trusted": d.is_trusted,
                "first_seen_at": d.first_seen_at.isoformat(),
                "last_seen_at": d.last_seen_at.isoformat(),
            }
            for d in rows
        ],
    }


def build_beneficiaries(db: Session, customer_id: UUID) -> dict[str, Any]:
    rows = db.scalars(select(Beneficiary).where(Beneficiary.customer_id == customer_id)).all()
    return {
        "schema_version": "v1",
        "customer_id": str(customer_id),
        "source": "postgresql",
        "items": [
            {
                "beneficiary_account_ref": b.beneficiary_account_ref,
                "beneficiary_bank_code": b.beneficiary_bank_code,
                "display_name": b.display_name,
                "first_seen_at": b.first_seen_at.isoformat(),
                "last_seen_at": b.last_seen_at.isoformat(),
            }
            for b in rows
        ],
    }
