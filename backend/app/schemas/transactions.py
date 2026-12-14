"""Transaction API schemas."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field


class TransactionCreate(BaseModel):
    transaction_reference: str = Field(min_length=3, max_length=64)
    customer_id: UUID
    account_id: UUID
    amount: Decimal = Field(gt=0)
    currency: str = "PKR"
    transaction_channel: str
    payment_rail: str
    transaction_type: str
    merchant_id: UUID | None = None
    beneficiary_account_ref: str | None = None
    beneficiary_bank_code: str | None = None
    source_ip: str | None = None
    device_fingerprint: str | None = None
    province: str | None = None
    city: str | None = None
    district: str | None = None
    timestamp: datetime
    # Optional scoring overrides — when omitted, Redis/Postgres feature store fills them
    customer_average_transaction_amount: float | None = None
    customer_transaction_velocity: float | None = None
    failed_login_count: int | None = None
    otp_failure_count: int | None = None
    new_device_indicator: int | None = None
    ip_first_seen: int | None = None
    beneficiary_first_seen: int | None = None
    unusual_transaction_hour: int | None = None
    unusual_location_indicator: int | None = None
    account_transfer_frequency: float | None = None
    beneficiary_count_24h: int | None = None
    previous_suspicious_activity: int | None = None
    account_age_days: float | None = None
    sender_receiver_relationship: str | None = None
    is_synthetic: bool = True
