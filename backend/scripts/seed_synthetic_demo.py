"""Seed a small Pakistan synthetic graph for demo ingest/scoring."""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import select

from app.core.security import hash_password
from app.database.session import SessionLocal
from app.models.customer import Account, Beneficiary, Customer, Merchant
from app.models.device import AuthenticationLog, DeviceFingerprint
from app.models.user import User

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def seed() -> None:
    with SessionLocal() as db:
        # Ensure analyst exists (seed_users may already have run)
        if db.scalar(select(User).where(User.email == "admin@example.com")) is None:
            db.add(
                User(
                    full_name="Platform Admin",
                    email="admin@example.com",
                    password_hash=hash_password("ChangeMeAdmin123!"),
                    role="admin",
                    is_active=True,
                )
            )

        existing = db.scalar(select(Customer).where(Customer.customer_reference == "PK-CUST-DEMO-001"))
        if existing:
            logger.info("Demo customers already present — skipping")
            db.commit()
            return

        now = datetime.now(UTC)
        customers = []
        for i, (ref, name, city) in enumerate(
            [
                ("PK-CUST-DEMO-001", "Ahmed Khan", ("Sindh", "Karachi", "South")),
                ("PK-CUST-DEMO-002", "Fatima Ali", ("Punjab", "Lahore", "Central")),
                ("PK-CUST-DEMO-003", "Usman Raza", ("Islamabad Capital Territory", "Islamabad", "Islamabad")),
            ]
        ):
            cust = Customer(
                id=uuid4(),
                customer_reference=ref,
                full_name=name,
                account_status="active",
                account_created_at=now - timedelta(days=400 + i * 90),
                customer_risk_category="low",
                customer_segment="retail",
                province=city[0],
                city=city[1],
                district=city[2],
                phone_hash=f"phonehash{i}",
                cnic_hash=f"cnichash{i}",
                is_synthetic=True,
            )
            db.add(cust)
            db.flush()
            acct = Account(
                id=uuid4(),
                customer_id=cust.id,
                account_reference=f"PK00DEMO{i:04d}000123456",
                account_type="current",
                currency="PKR",
                account_status="active",
                available_balance=Decimal("250000.0000"),
                is_synthetic=True,
            )
            db.add(acct)
            device = DeviceFingerprint(
                id=uuid4(),
                customer_id=cust.id,
                device_identifier=f"dev_demo_{i}",
                browser="Chrome Mobile",
                operating_system="Android",
                first_seen_at=now - timedelta(days=100),
                last_seen_at=now - timedelta(days=1),
                is_trusted=True,
                is_synthetic=True,
            )
            db.add(device)
            db.add(
                AuthenticationLog(
                    id=uuid4(),
                    customer_id=cust.id,
                    source_ip="203.0.113.10",
                    device_identifier=device.device_identifier,
                    event_type="login_success",
                    event_status="success",
                    timestamp=now - timedelta(hours=5),
                    is_synthetic=True,
                )
            )
            db.add(
                Beneficiary(
                    id=uuid4(),
                    customer_id=cust.id,
                    beneficiary_account_ref=f"PK00BEN{i:04d}999",
                    beneficiary_bank_code="DEMO01",
                    display_name=f"Known Beneficiary {i}",
                    first_seen_at=now - timedelta(days=60),
                    last_seen_at=now - timedelta(days=2),
                    is_synthetic=True,
                )
            )
            customers.append((cust, acct))

        db.add(
            Merchant(
                id=uuid4(),
                merchant_reference="M-DEMO-RAAST-001",
                name="Karachi Electronics (Synthetic)",
                category="electronics",
                city="Karachi",
                is_synthetic=True,
            )
        )
        db.commit()
        logger.info("Seeded %s synthetic demo customers", len(customers))
        for cust, acct in customers:
            print(f"{cust.customer_reference} customer_id={cust.id} account_id={acct.id}")


if __name__ == "__main__":
    seed()
