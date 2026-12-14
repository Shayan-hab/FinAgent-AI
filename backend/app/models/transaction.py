"""Pakistan-aware transactions and ML predictions."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Numeric, SmallInteger, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.mixins import UUIDPrimaryKeyMixin


class Transaction(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "transactions"
    __table_args__ = (
        Index("ix_transactions_customer_timestamp", "customer_id", "timestamp"),
        Index("ix_transactions_channel", "transaction_channel"),
        Index("ix_transactions_beneficiary", "beneficiary_account_ref"),
    )

    transaction_reference: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    customer_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("customers.id"), nullable=False, index=True
    )
    account_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("accounts.id"), nullable=False, index=True
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="PKR", nullable=False)
    amount_pkr: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    transaction_channel: Mapped[str] = mapped_column(String(50), nullable=False)
    payment_rail: Mapped[str] = mapped_column(String(50), nullable=False)
    transaction_type: Mapped[str] = mapped_column(String(50), nullable=False)
    merchant_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("merchants.id"), nullable=True
    )
    beneficiary_account_ref: Mapped[str | None] = mapped_column(String(64), nullable=True)
    beneficiary_bank_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    source_ip: Mapped[str | None] = mapped_column(String(64), nullable=True)
    device_fingerprint: Mapped[str | None] = mapped_column(String(128), nullable=True)
    province: Mapped[str | None] = mapped_column(String(100), nullable=True)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    district: Mapped[str | None] = mapped_column(String(100), nullable=True)
    channel_metadata: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    transaction_status: Mapped[str] = mapped_column(String(50), default="posted", nullable=False)
    risk_category: Mapped[str | None] = mapped_column(String(50), nullable=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    customer = relationship("Customer", back_populates="transactions")
    account = relationship("Account", back_populates="transactions")
    merchant = relationship("Merchant", back_populates="transactions")
    prediction = relationship("FraudPrediction", back_populates="transaction", uselist=False)
    investigations = relationship("Investigation", back_populates="transaction")


class FraudPrediction(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "fraud_predictions"

    transaction_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("transactions.id"), unique=True, nullable=False
    )
    model_name: Mapped[str] = mapped_column(String(100), nullable=False)
    model_version: Mapped[str] = mapped_column(String(50), nullable=False)
    data_tier: Mapped[str] = mapped_column(String(10), default="C", nullable=False)
    dataset_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    fraud_probability: Mapped[Decimal] = mapped_column(Numeric(8, 6), nullable=False)
    risk_score: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    predicted_class: Mapped[str] = mapped_column(String(50), nullable=False)
    feature_explanations: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    feature_vector_snapshot: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    transaction = relationship("Transaction", back_populates="prediction")
