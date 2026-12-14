"""Transaction ingest: persist, score via feature store, optionally open investigation."""

from __future__ import annotations

from decimal import Decimal
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.enums import InvestigationStatus
from app.ml.predict import ModelNotAvailableError, predict_ops
from app.models.customer import Account, Customer
from app.models.investigation import Investigation
from app.models.transaction import FraudPrediction, Transaction
from app.schemas.transactions import TransactionCreate
from app.services.audit_service import write_audit
from app.services.feature_store import get_feature_store


class IngestError(Exception):
    def __init__(self, message: str, code: str = "ingest_error") -> None:
        self.message = message
        self.code = code
        super().__init__(message)


def ingest_transaction(
    db: Session,
    payload: TransactionCreate,
    *,
    actor_id=None,
    correlation_id: str | None = None,
) -> dict:
    settings = get_settings()
    customer = db.get(Customer, payload.customer_id)
    if customer is None:
        raise IngestError("Customer not found", "customer_not_found")
    account = db.get(Account, payload.account_id)
    if account is None or account.customer_id != payload.customer_id:
        raise IngestError("Account not found for customer", "account_not_found")

    existing = db.scalar(
        select(Transaction).where(Transaction.transaction_reference == payload.transaction_reference)
    )
    if existing is not None:
        raise IngestError("Duplicate transaction_reference", "duplicate_transaction")

    amount_pkr = payload.amount if payload.currency.upper() == "PKR" else payload.amount
    txn = Transaction(
        id=uuid4(),
        transaction_reference=payload.transaction_reference,
        customer_id=payload.customer_id,
        account_id=payload.account_id,
        amount=payload.amount,
        currency=payload.currency.upper(),
        amount_pkr=Decimal(amount_pkr),
        transaction_channel=payload.transaction_channel,
        payment_rail=payload.payment_rail,
        transaction_type=payload.transaction_type,
        merchant_id=payload.merchant_id,
        beneficiary_account_ref=payload.beneficiary_account_ref,
        beneficiary_bank_code=payload.beneficiary_bank_code,
        source_ip=payload.source_ip,
        device_fingerprint=payload.device_fingerprint,
        province=payload.province,
        city=payload.city,
        district=payload.district,
        timestamp=payload.timestamp,
        transaction_status="posted",
        is_synthetic=payload.is_synthetic,
    )
    db.add(txn)
    db.flush()

    store = get_feature_store()
    # Explicit non-null payload fields override Redis/Postgres-derived features (demo/tests).
    override_fields = [
        "customer_average_transaction_amount",
        "customer_transaction_velocity",
        "failed_login_count",
        "otp_failure_count",
        "new_device_indicator",
        "ip_first_seen",
        "beneficiary_first_seen",
        "unusual_transaction_hour",
        "unusual_location_indicator",
        "account_transfer_frequency",
        "beneficiary_count_24h",
        "previous_suspicious_activity",
        "account_age_days",
        "sender_receiver_relationship",
    ]
    overrides = {
        name: getattr(payload, name) for name in override_fields if getattr(payload, name) is not None
    }

    feature_payload = store.scoring_feature_overlay(
        db,
        payload.customer_id,
        amount_pkr=float(txn.amount_pkr),
        transaction_channel=txn.transaction_channel,
        payment_rail=txn.payment_rail,
        transaction_type=txn.transaction_type,
        as_of=txn.timestamp,
        device_fingerprint=txn.device_fingerprint,
        source_ip=txn.source_ip,
        beneficiary_account_ref=txn.beneficiary_account_ref,
        request_overrides=overrides,
    )
    feature_payload["transaction_id"] = str(txn.id)

    try:
        prediction = predict_ops(feature_payload)
    except ModelNotAvailableError as exc:
        db.rollback()
        raise IngestError(str(exc), "model_unavailable") from exc

    txn.risk_category = prediction["prediction"]
    fp = FraudPrediction(
        id=uuid4(),
        transaction_id=txn.id,
        model_name=prediction["model_name"],
        model_version=prediction["model_version"],
        data_tier=prediction.get("data_tier") or "C",
        dataset_id=prediction.get("dataset_id"),
        fraud_probability=Decimal(str(prediction["fraud_probability"])),
        risk_score=prediction["risk_score"],
        predicted_class=prediction["prediction"],
        feature_explanations={
            "top_features": prediction["top_features"],
            "feature_source": feature_payload.get("feature_source"),
            "feature_cache_hit": feature_payload.get("feature_cache_hit"),
        },
    )
    db.add(fp)

    investigation = None
    investigation_triggered = prediction["risk_score"] >= settings.investigation_risk_threshold
    if investigation_triggered:
        investigation = Investigation(
            id=uuid4(),
            investigation_reference=f"INV-{txn.transaction_reference}",
            transaction_id=txn.id,
            customer_id=txn.customer_id,
            initial_risk_score=prediction["risk_score"],
            investigation_status=InvestigationStatus.PENDING.value,
            iteration_count=0,
        )
        db.add(investigation)

    write_audit(
        db,
        actor_id=actor_id,
        action="transaction.ingest",
        resource_type="transaction",
        resource_id=str(txn.id),
        details={
            "risk_score": prediction["risk_score"],
            "investigation_triggered": investigation_triggered,
            "feature_source": feature_payload.get("feature_source"),
            "feature_cache_hit": feature_payload.get("feature_cache_hit"),
        },
        correlation_id=correlation_id,
    )
    db.commit()
    db.refresh(txn)

    # Cache prediction; invalidate customer feature caches so next score sees this txn
    store.cache_prediction(txn.id, prediction)
    store.invalidate_customer(txn.customer_id)

    return {
        "transaction_id": str(txn.id),
        "transaction_reference": txn.transaction_reference,
        "prediction": prediction,
        "feature_source": feature_payload.get("feature_source"),
        "feature_cache_hit": feature_payload.get("feature_cache_hit"),
        "investigation_triggered": investigation_triggered,
        "investigation_id": str(investigation.id) if investigation else None,
        "investigation_status": investigation.investigation_status if investigation else None,
    }
