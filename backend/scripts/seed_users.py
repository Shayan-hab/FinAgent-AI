"""Seed default application users for local development."""

from __future__ import annotations

import logging

from sqlalchemy import select

from app.core.enums import UserRole
from app.core.security import hash_password
from app.database.session import SessionLocal
from app.models.user import User

logger = logging.getLogger(__name__)

DEFAULT_USERS = [
    {
        "full_name": "Platform Admin",
        "email": "admin@example.com",
        "password": "ChangeMeAdmin123!",
        "role": UserRole.ADMIN.value,
    },
    {
        "full_name": "Fraud Analyst",
        "email": "analyst@example.com",
        "password": "ChangeMeAnalyst123!",
        "role": UserRole.FRAUD_ANALYST.value,
    },
    {
        "full_name": "Investigator",
        "email": "investigator@example.com",
        "password": "ChangeMeInvest123!",
        "role": UserRole.INVESTIGATOR.value,
    },
    {
        "full_name": "Viewer",
        "email": "viewer@example.com",
        "password": "ChangeMeViewer123!",
        "role": UserRole.VIEWER.value,
    },
]


def seed() -> None:
    with SessionLocal() as db:
        for item in DEFAULT_USERS:
            existing = db.scalar(select(User).where(User.email == item["email"]))
            if existing:
                continue
            db.add(
                User(
                    full_name=item["full_name"],
                    email=item["email"],
                    password_hash=hash_password(item["password"]),
                    role=item["role"],
                    is_active=True,
                )
            )
        db.commit()
    logger.info("seed_users_complete")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    seed()
    print("Seeded default users (skipped if already present).")
    print("  admin@example.com / ChangeMeAdmin123!")
    print("  analyst@example.com / ChangeMeAnalyst123!")
