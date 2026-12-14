"""Tier D bank ingest interface (ready path — no real bank data in open v1)."""

from __future__ import annotations

from typing import Any


REQUIRED_OPS_COLUMNS = [
    "transaction_amount_pkr",
    "customer_average_transaction_amount",
    "customer_transaction_velocity",
    "transaction_amount_deviation",
    "account_age_days",
    "failed_login_count",
    "otp_failure_count",
    "new_device_indicator",
    "device_first_seen",
    "ip_first_seen",
    "beneficiary_first_seen",
    "unusual_transaction_hour",
    "unusual_location_indicator",
    "account_transfer_frequency",
    "beneficiary_count_24h",
    "previous_suspicious_activity",
    "channel_code",
    "rail_code",
    "txn_type_code",
    "relationship_code",
    "label",
]


def validate_bank_feature_frame(columns: list[str]) -> dict[str, Any]:
    missing = [c for c in REQUIRED_OPS_COLUMNS if c not in columns]
    return {
        "valid": not missing,
        "missing_columns": missing,
        "note": "Map authorized bank extracts to internal_features_v1 before training bank_<id>_xgb_v*.",
    }
