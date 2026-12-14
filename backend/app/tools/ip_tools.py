"""IP validation and historical comparison tools."""

from __future__ import annotations

import ipaddress
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.device import AuthenticationLog
from app.models.transaction import Transaction


def classify_ip(ip_address: str | None) -> dict[str, Any]:
    if not ip_address:
        return {
            "ip": None,
            "valid": False,
            "version": None,
            "is_private": None,
            "is_reserved": None,
            "is_loopback": None,
            "limitation": "No source IP on transaction",
        }
    try:
        addr = ipaddress.ip_address(ip_address)
    except ValueError:
        return {
            "ip": ip_address,
            "valid": False,
            "version": None,
            "is_private": None,
            "is_reserved": None,
            "is_loopback": None,
            "limitation": "Invalid IP address format",
        }
    return {
        "ip": ip_address,
        "valid": True,
        "version": addr.version,
        "is_private": addr.is_private,
        "is_reserved": addr.is_reserved,
        "is_loopback": addr.is_loopback,
        "is_global": addr.is_global,
    }


def historical_customer_ips(
    db: Session,
    customer_id: UUID,
    *,
    before: datetime,
    limit: int = 20,
) -> list[str]:
    txn_ips = db.scalars(
        select(Transaction.source_ip)
        .where(
            Transaction.customer_id == customer_id,
            Transaction.timestamp < before,
            Transaction.source_ip.is_not(None),
        )
        .order_by(Transaction.timestamp.desc())
        .limit(limit)
    ).all()
    auth_ips = db.scalars(
        select(AuthenticationLog.source_ip)
        .where(
            AuthenticationLog.customer_id == customer_id,
            AuthenticationLog.timestamp < before,
            AuthenticationLog.source_ip.is_not(None),
        )
        .order_by(AuthenticationLog.timestamp.desc())
        .limit(limit)
    ).all()
    ordered: list[str] = []
    for ip in list(txn_ips) + list(auth_ips):
        if ip and ip not in ordered:
            ordered.append(ip)
    return ordered


def ip_seen_before(
    db: Session,
    customer_id: UUID,
    ip_address: str | None,
    *,
    before: datetime,
) -> dict[str, Any]:
    if not ip_address:
        return {"ip": None, "seen_before": False, "limitation": "No IP provided"}
    txn_count = db.scalar(
        select(func.count()).select_from(Transaction).where(
            Transaction.customer_id == customer_id,
            Transaction.source_ip == ip_address,
            Transaction.timestamp < before,
        )
    ) or 0
    auth_count = db.scalar(
        select(func.count()).select_from(AuthenticationLog).where(
            AuthenticationLog.customer_id == customer_id,
            AuthenticationLog.source_ip == ip_address,
            AuthenticationLog.timestamp < before,
        )
    ) or 0
    return {
        "ip": ip_address,
        "seen_before": (txn_count + auth_count) > 0,
        "prior_txn_count": int(txn_count),
        "prior_auth_count": int(auth_count),
    }
