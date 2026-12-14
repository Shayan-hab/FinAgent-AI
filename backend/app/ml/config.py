"""ML paths and feature configuration."""

from pathlib import Path

from app.core.config import get_settings

# Feature columns for Tier C Pakistan ops model (leakage-safe at prediction time)
OPS_FEATURE_COLUMNS: list[str] = [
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
]

PAYSIM_FEATURE_COLUMNS: list[str] = [
    "amount",
    "oldbalanceOrg",
    "newbalanceOrig",
    "oldbalanceDest",
    "newbalanceDest",
    "type_CASH_IN",
    "type_CASH_OUT",
    "type_DEBIT",
    "type_PAYMENT",
    "type_TRANSFER",
    "errorBalanceOrig",
    "errorBalanceDest",
]


def repo_root() -> Path:
    # backend/app/ml/config.py -> parents: ml, app, backend, repo
    return Path(__file__).resolve().parents[3]


def artifacts_dir() -> Path:
    settings = get_settings()
    path = Path(settings.ml_model_dir)
    if not path.is_absolute():
        path = repo_root() / path
    path.mkdir(parents=True, exist_ok=True)
    return path


def datasets_dir() -> Path:
    path = repo_root() / "ml" / "datasets"
    path.mkdir(parents=True, exist_ok=True)
    return path
