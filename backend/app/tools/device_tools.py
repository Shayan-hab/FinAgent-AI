"""Allowlisted device investigation tools."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.device import AuthenticationLog, DeviceFingerprint


def list_customer_devices(db: Session, customer_id: UUID) -> list[dict[str, Any]]:
    rows = db.scalars(
        select(DeviceFingerprint).where(DeviceFingerprint.customer_id == customer_id)
    ).all()
    return [
        {
            "device_identifier": d.device_identifier,
            "browser": d.browser,
            "operating_system": d.operating_system,
            "is_trusted": d.is_trusted,
            "first_seen_at": d.first_seen_at.isoformat(),
            "last_seen_at": d.last_seen_at.isoformat(),
        }
        for d in rows
    ]


def is_known_device(db: Session, customer_id: UUID, device_identifier: str | None) -> dict[str, Any]:
    if not device_identifier:
        return {
            "device_identifier": None,
            "known": False,
            "first_seen": True,
            "limitation": "No device fingerprint on transaction",
        }
    device = db.scalar(
        select(DeviceFingerprint).where(
            DeviceFingerprint.customer_id == customer_id,
            DeviceFingerprint.device_identifier == device_identifier,
        )
    )
    if device is None:
        return {
            "device_identifier": device_identifier,
            "known": False,
            "first_seen": True,
            "is_trusted": False,
        }
    return {
        "device_identifier": device_identifier,
        "known": True,
        "first_seen": False,
        "is_trusted": device.is_trusted,
        "browser": device.browser,
        "operating_system": device.operating_system,
        "first_seen_at": device.first_seen_at.isoformat(),
        "last_seen_at": device.last_seen_at.isoformat(),
    }


def shared_device_customer_count(db: Session, device_identifier: str | None) -> int:
    if not device_identifier:
        return 0
    return int(
        db.scalar(
            select(func.count(func.distinct(DeviceFingerprint.customer_id))).where(
                DeviceFingerprint.device_identifier == device_identifier
            )
        )
        or 0
    )


def otp_failures_before(
    db: Session,
    customer_id: UUID,
    *,
    before: datetime,
    device_identifier: str | None = None,
) -> int:
    query = select(func.count()).select_from(AuthenticationLog).where(
        AuthenticationLog.customer_id == customer_id,
        AuthenticationLog.event_type == "otp_failure",
        AuthenticationLog.timestamp < before,
    )
    if device_identifier:
        query = query.where(AuthenticationLog.device_identifier == device_identifier)
    # limit to recent day relative to before via tool caller windows when needed
    return int(db.scalar(query) or 0)
