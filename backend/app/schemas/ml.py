"""ML API schemas."""

from typing import Any

from pydantic import BaseModel, Field


class PredictRequest(BaseModel):
    transaction_id: str | None = None
    amount: float | None = Field(default=None, ge=0)
    transaction_amount_pkr: float | None = Field(default=None, ge=0)
    transaction_channel: str = "raast_p2p"
    payment_rail: str | None = None
    transaction_type: str | None = None
    customer_average_transaction_amount: float | None = None
    customer_transaction_velocity: float = 0
    transaction_amount_deviation: float | None = None
    account_age_days: float = 365
    failed_login_count: int = 0
    otp_failure_count: int = 0
    new_device_indicator: int = 0
    device_first_seen: int | None = None
    ip_first_seen: int = 0
    beneficiary_first_seen: int = 0
    unusual_transaction_hour: int = 0
    unusual_location_indicator: int = 0
    account_transfer_frequency: float = 0
    beneficiary_count_24h: int = 0
    previous_suspicious_activity: int = 0
    sender_receiver_relationship: str = "known"


class BatchPredictRequest(BaseModel):
    items: list[PredictRequest]


class FeatureContribution(BaseModel):
    feature: str
    contribution: float


class PredictResponse(BaseModel):
    transaction_id: str | None = None
    fraud_probability: float
    risk_score: int
    prediction: str
    model_name: str
    model_version: str
    artifact_id: str
    dataset_id: str | None = None
    data_tier: str | None = None
    top_features: list[FeatureContribution]
    prediction_timestamp: str
