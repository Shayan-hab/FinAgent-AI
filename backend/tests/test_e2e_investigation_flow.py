"""Phase 10 E2E: login → Raast txn → ML → agents → evidence → STR → decision → audit."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.security import hash_password
from app.database.session import SessionLocal
from app.main import create_app
from app.models.audit import AuditLog
from app.models.customer import Account, Customer
from app.models.investigation import StrDraft
from app.models.user import User
from tests.conftest import ml_artifact_ready, postgres_ready


pytestmark = [pytest.mark.e2e]


def _ensure_analyst(db) -> None:
    existing = db.scalar(select(User).where(User.email == "analyst@example.com"))
    if existing:
        return
    db.add(
        User(
            full_name="Fraud Analyst",
            email="analyst@example.com",
            password_hash=hash_password("ChangeMeAnalyst123!"),
            role="fraud_analyst",
            is_active=True,
        )
    )
    db.commit()


def _ensure_admin(db) -> None:
    existing = db.scalar(select(User).where(User.email == "admin@example.com"))
    if existing:
        return
    db.add(
        User(
            full_name="Platform Admin",
            email="admin@example.com",
            password_hash=hash_password("ChangeMeAdmin123!"),
            role="admin",
            is_active=True,
        )
    )
    db.commit()


def _seed_customer(db) -> tuple[str, str]:
    customer = Customer(
        id=uuid4(),
        customer_reference=f"E2E-CUST-{uuid4().hex[:8]}",
        full_name="E2E Synthetic Customer",
        account_status="active",
        account_created_at=datetime(2023, 1, 1, tzinfo=UTC),
        customer_risk_category="low",
        province="Sindh",
        city="Karachi",
        is_synthetic=True,
    )
    account = Account(
        id=uuid4(),
        customer_id=customer.id,
        account_reference=f"E2E-ACC-{uuid4().hex[:8]}",
        account_type="current",
        currency="PKR",
        account_status="active",
        available_balance=Decimal("500000.0000"),
        is_synthetic=True,
    )
    db.add(customer)
    db.add(account)
    db.commit()
    return str(customer.id), str(account.id)


@pytest.fixture
def client(e2e_env):
    if not postgres_ready():
        pytest.skip("Postgres not reachable")
    if not ml_artifact_ready():
        pytest.skip("ML artifact pk_ops_xgb_v1 not found — run scripts/train_pk_ops.py")
    with SessionLocal() as db:
        _ensure_analyst(db)
        _ensure_admin(db)
    return TestClient(create_app())


def test_e2e_raast_investigation_to_str_decision(client: TestClient):
    # 1) Login
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "analyst@example.com", "password": "ChangeMeAnalyst123!"},
    )
    assert login.status_code == 200, login.text
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}", "X-Correlation-ID": f"e2e-{uuid4().hex[:8]}"}

    # 2) Seed customer/account + ingest high-signal Raast payment
    with SessionLocal() as db:
        customer_id, account_id = _seed_customer(db)

    ref = f"E2E-RAAST-{uuid4().hex[:10]}"
    ingest = client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_reference": ref,
            "customer_id": customer_id,
            "account_id": account_id,
            "amount": "275000.00",
            "currency": "PKR",
            "transaction_channel": "raast_p2p",
            "payment_rail": "raast",
            "transaction_type": "transfer",
            "beneficiary_account_ref": "PK00E2ENEW0001234567",
            "source_ip": "198.51.100.66",
            "device_fingerprint": "e2e_new_device",
            "province": "Sindh",
            "city": "Karachi",
            "timestamp": datetime.now(UTC).isoformat(),
            "customer_average_transaction_amount": 8000,
            "customer_transaction_velocity": 12,
            "failed_login_count": 3,
            "otp_failure_count": 2,
            "new_device_indicator": 1,
            "ip_first_seen": 1,
            "beneficiary_first_seen": 1,
            "unusual_transaction_hour": 1,
            "unusual_location_indicator": 1,
            "account_transfer_frequency": 8,
            "beneficiary_count_24h": 6,
            "previous_suspicious_activity": 1,
            "account_age_days": 120,
            "sender_receiver_relationship": "new",
            "is_synthetic": True,
        },
    )
    assert ingest.status_code == 200, ingest.text
    body = ingest.json()
    assert body["prediction"]["risk_score"] >= 0
    assert body["investigation_triggered"] is True
    investigation_id = body["investigation_id"]
    assert investigation_id

    # 3) Start LangGraph / agent investigation
    started = client.post(f"/api/v1/investigations/{investigation_id}/start", headers=headers, json={"mode": "sync"})
    assert started.status_code == 200, started.text
    start_body = started.json()
    assert start_body.get("status") in {"awaiting_review", "running"}
    assert start_body.get("str_draft_status") == "draft" or "str_draft" in start_body

    # 4) Agents + evidence present
    agents = client.get(f"/api/v1/investigations/{investigation_id}/agents", headers=headers)
    assert agents.status_code == 200
    agent_items = agents.json()["items"]
    assert len(agent_items) >= 4
    names = {a["agent_name"] for a in agent_items}
    assert any("customer" in n for n in names)
    assert any("correlation" in n or "fraud" in n for n in names)

    evidence = client.get(f"/api/v1/investigations/{investigation_id}/evidence", headers=headers)
    assert evidence.status_code == 200
    assert isinstance(evidence.json()["items"], list)

    # 5) STR draft exists
    reports = client.get(
        f"/api/v1/reports?investigation_id={investigation_id}",
        headers=headers,
    )
    assert reports.status_code == 200
    drafts = reports.json()["items"]
    assert drafts, "Expected STR draft after investigation start"
    draft_id = drafts[0]["id"]
    assert drafts[0]["filing_status"] == "not_submitted"

    detail = client.get(f"/api/v1/reports/{draft_id}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["report_status"] == "draft"

    # 6) Analyst decision (approve) — filing stays not_submitted
    approve = client.post(
        f"/api/v1/reports/{draft_id}/approve",
        headers=headers,
        json={"comments": "E2E approve — internal disposition only"},
    )
    assert approve.status_code == 200, approve.text
    approved = approve.json()
    assert approved["action"] == "approve"
    assert approved["filing_status"] == "not_submitted"
    assert approved["str_draft"]["report_status"] == "approved"

    with SessionLocal() as db:
        draft = db.get(StrDraft, UUID(draft_id))
        assert draft is not None
        assert draft.filing_status == "not_submitted"
        assert draft.report_status == "approved"

    # 7) Audit trail visible to admin
    admin_login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "ChangeMeAdmin123!"},
    )
    assert admin_login.status_code == 200
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}
    audit = client.get("/api/v1/audit?action=str.approve", headers=admin_headers)
    assert audit.status_code == 200
    audit_items = audit.json()["items"]
    assert any(item.get("action") == "str.approve" for item in audit_items) or any(
        "approve" in str(item.get("action", "")) for item in audit_items
    )

    # Also confirm ingest audit exists in DB
    with SessionLocal() as db:
        ingest_audits = db.scalars(
            select(AuditLog).where(AuditLog.action == "transaction.ingest").limit(5)
        ).all()
        assert ingest_audits
