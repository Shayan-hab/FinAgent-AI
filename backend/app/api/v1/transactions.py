"""Transaction list/detail/ingest endpoints."""

from uuid import UUID

from fastapi import APIRouter, Header, HTTPException, Query, status
from sqlalchemy import func, select

from app.core.deps import CurrentUser, DbSession, RequireAnalystPlus
from app.models.transaction import FraudPrediction, Transaction
from app.schemas.transactions import TransactionCreate
from app.services.transaction_service import IngestError, ingest_transaction

router = APIRouter()


@router.get("")
def list_transactions(
    db: DbSession,
    _: RequireAnalystPlus,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    channel: str | None = None,
    customer_id: UUID | None = None,
) -> dict:
    query = select(Transaction)
    count_query = select(func.count()).select_from(Transaction)
    if channel:
        query = query.where(Transaction.transaction_channel == channel)
        count_query = count_query.where(Transaction.transaction_channel == channel)
    if customer_id:
        query = query.where(Transaction.customer_id == customer_id)
        count_query = count_query.where(Transaction.customer_id == customer_id)

    total = db.scalar(count_query) or 0
    rows = db.scalars(
        query.order_by(Transaction.timestamp.desc()).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return {
        "items": [
            {
                "id": str(t.id),
                "transaction_reference": t.transaction_reference,
                "customer_id": str(t.customer_id),
                "amount": str(t.amount),
                "currency": t.currency,
                "amount_pkr": str(t.amount_pkr),
                "transaction_channel": t.transaction_channel,
                "payment_rail": t.payment_rail,
                "transaction_type": t.transaction_type,
                "source_ip": t.source_ip,
                "device_fingerprint": t.device_fingerprint,
                "risk_category": t.risk_category,
                "timestamp": t.timestamp.isoformat(),
                "is_synthetic": t.is_synthetic,
            }
            for t in rows
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/{transaction_id}")
def get_transaction(transaction_id: UUID, db: DbSession, _: RequireAnalystPlus) -> dict:
    txn = db.get(Transaction, transaction_id)
    if txn is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")
    prediction = db.scalar(
        select(FraudPrediction).where(FraudPrediction.transaction_id == txn.id)
    )
    return {
        "id": str(txn.id),
        "transaction_reference": txn.transaction_reference,
        "customer_id": str(txn.customer_id),
        "account_id": str(txn.account_id),
        "amount": str(txn.amount),
        "currency": txn.currency,
        "amount_pkr": str(txn.amount_pkr),
        "transaction_channel": txn.transaction_channel,
        "payment_rail": txn.payment_rail,
        "transaction_type": txn.transaction_type,
        "beneficiary_account_ref": txn.beneficiary_account_ref,
        "source_ip": txn.source_ip,
        "device_fingerprint": txn.device_fingerprint,
        "province": txn.province,
        "city": txn.city,
        "district": txn.district,
        "risk_category": txn.risk_category,
        "timestamp": txn.timestamp.isoformat(),
        "is_synthetic": txn.is_synthetic,
        "prediction": None
        if prediction is None
        else {
            "fraud_probability": float(prediction.fraud_probability),
            "risk_score": prediction.risk_score,
            "predicted_class": prediction.predicted_class,
            "model_name": prediction.model_name,
            "model_version": prediction.model_version,
            "data_tier": prediction.data_tier,
            "dataset_id": prediction.dataset_id,
            "feature_explanations": prediction.feature_explanations,
        },
    }


@router.post("")
def create_transaction(
    body: TransactionCreate,
    db: DbSession,
    user: CurrentUser,
    x_correlation_id: str | None = Header(default=None, alias="X-Correlation-ID"),
) -> dict:
    try:
        return ingest_transaction(
            db,
            body,
            actor_id=user.id,
            correlation_id=x_correlation_id,
        )
    except IngestError as exc:
        status_code = status.HTTP_400_BAD_REQUEST
        if exc.code == "model_unavailable":
            status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        if exc.code == "duplicate_transaction":
            status_code = status.HTTP_409_CONFLICT
        raise HTTPException(status_code=status_code, detail=exc.message) from exc
