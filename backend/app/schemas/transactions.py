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
    # Optional scoring features (from feature store / client)
    customer_average_transaction_amount: float | None = None
    customer_transaction_velocity: float = 0
    failed_login_count: int = 0
    otp_failure_count: int = 0
    new_device_indicator: int = 0
    ip_first_seen: int = 0
    beneficiary_first_seen: int = 0
    unusual_transaction_hour: int = 0
    unusual_location_indicator: int = 0
    account_transfer_frequency: float = 0
    beneficiary_count_24h: int = 0
    previous_suspicious_activity: int = 0
    account_age_days: float = 365
    sender_receiver_relationship: str = "known"
    is_synthetic: bool = True
