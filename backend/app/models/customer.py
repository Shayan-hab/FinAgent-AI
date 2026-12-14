"""Customers, accounts, merchants, beneficiaries."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import Boolean, DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.mixins import UUIDPrimaryKeyMixin


class Customer(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "customers"

    customer_reference: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    account_status: Mapped[str] = mapped_column(String(50), default="active", nullable=False)
    account_created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    customer_risk_category: Mapped[str] = mapped_column(String(50), default="low", nullable=False)
    customer_segment: Mapped[str | None] = mapped_column(String(50), nullable=True)
    province: Mapped[str | None] = mapped_column(String(100), nullable=True)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    district: Mapped[str | None] = mapped_column(String(100), nullable=True)
    # Hashed only — never used as ML features
    phone_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    cnic_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    accounts = relationship("Account", back_populates="customer")
    devices = relationship("DeviceFingerprint", back_populates="customer")
    authentication_logs = relationship("AuthenticationLog", back_populates="customer")
    beneficiaries = relationship("Beneficiary", back_populates="customer")
    transactions = relationship("Transaction", back_populates="customer")
    investigations = relationship("Investigation", back_populates="customer")


class Account(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "accounts"

    customer_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("customers.id"), nullable=False, index=True
    )
    account_reference: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    account_type: Mapped[str] = mapped_column(String(50), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="PKR", nullable=False)
    account_status: Mapped[str] = mapped_column(String(50), default="active", nullable=False)
    # Ledger-style balance for demo only — NUMERIC, not float
    available_balance: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0"), nullable=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    customer = relationship("Customer", back_populates="accounts")
    transactions = relationship("Transaction", back_populates="account")


class Merchant(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "merchants"

    merchant_reference: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str | None] = mapped_column(String(100), nullable=True)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    transactions = relationship("Transaction", back_populates="merchant")


class Beneficiary(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "beneficiaries"

    customer_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("customers.id"), nullable=False, index=True
    )
    beneficiary_account_ref: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    beneficiary_bank_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    display_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    first_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    customer = relationship("Customer", back_populates="beneficiaries")
