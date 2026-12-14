"""Inference helpers for registered model artifacts."""

from __future__ import annotations

from datetime import UTC, datetime
from functools import lru_cache
from typing import Any

import pandas as pd

from app.core.config import get_settings
from app.data.synthetic.scenarios import CHANNEL_TO_RAIL, CHANNEL_TO_TYPE
from app.ml.config import OPS_FEATURE_COLUMNS
from app.ml.explainability import top_shap_features
from app.ml.model_registry import ModelArtifact, artifact_exists, load_artifact
from app.data.synthetic.generator import CHANNEL_CODES, RAIL_CODES, REL_CODES, TYPE_CODES


class ModelNotAvailableError(Exception):
    pass


@lru_cache(maxsize=4)
def get_loaded_artifact(artifact_id: str) -> ModelArtifact:
    return load_artifact(artifact_id)


def clear_model_cache() -> None:
    get_loaded_artifact.cache_clear()


def risk_category(score: int) -> str:
    settings = get_settings()
    if score <= settings.risk_low_max:
        return "low"
    if score <= settings.risk_medium_max:
        return "medium"
    if score <= settings.risk_high_max:
        return "high"
    return "critical"


def _relationship_code(value: str | None) -> int:
    if not value:
        return REL_CODES["new"]
    return REL_CODES.get(value, REL_CODES["new"])


def build_ops_feature_row(payload: dict[str, Any]) -> pd.DataFrame:
    """Build a single ops-feature row from API / ingest payload."""
    channel = payload.get("transaction_channel") or "raast_p2p"
    rail = payload.get("payment_rail") or CHANNEL_TO_RAIL.get(channel, "raast")
    txn_type = payload.get("transaction_type") or CHANNEL_TO_TYPE.get(channel, "transfer")
    amount = float(payload.get("transaction_amount_pkr") or payload.get("amount") or 0)
    avg = float(payload.get("customer_average_transaction_amount") or amount or 1)
    deviation = 0.0 if avg <= 0 else (amount - avg) / max(avg, 1.0)
    row = {
        "transaction_amount_pkr": amount,
        "customer_average_transaction_amount": avg,
        "customer_transaction_velocity": float(payload.get("customer_transaction_velocity") or 0),
        "transaction_amount_deviation": float(payload.get("transaction_amount_deviation") or deviation),
        "account_age_days": float(payload.get("account_age_days") or 365),
        "failed_login_count": int(payload.get("failed_login_count") or 0),
        "otp_failure_count": int(payload.get("otp_failure_count") or 0),
        "new_device_indicator": int(payload.get("new_device_indicator") or 0),
        "device_first_seen": int(payload.get("device_first_seen") or payload.get("new_device_indicator") or 0),
        "ip_first_seen": int(payload.get("ip_first_seen") or 0),
        "beneficiary_first_seen": int(payload.get("beneficiary_first_seen") or 0),
        "unusual_transaction_hour": int(payload.get("unusual_transaction_hour") or 0),
        "unusual_location_indicator": int(payload.get("unusual_location_indicator") or 0),
        "account_transfer_frequency": float(payload.get("account_transfer_frequency") or 0),
        "beneficiary_count_24h": int(payload.get("beneficiary_count_24h") or 0),
        "previous_suspicious_activity": int(payload.get("previous_suspicious_activity") or 0),
        "channel_code": int(payload.get("channel_code") or CHANNEL_CODES.get(channel, 0)),
        "rail_code": int(payload.get("rail_code") or RAIL_CODES.get(rail, 0)),
        "txn_type_code": int(payload.get("txn_type_code") or TYPE_CODES.get(txn_type, 0)),
        "relationship_code": int(
            payload.get("relationship_code")
            or _relationship_code(payload.get("sender_receiver_relationship"))
        ),
    }
    return pd.DataFrame([row], columns=OPS_FEATURE_COLUMNS)


def predict_ops(payload: dict[str, Any], *, artifact_id: str | None = None) -> dict[str, Any]:
    settings = get_settings()
    artifact_id = artifact_id or settings.ml_default_artifact
    if not artifact_exists(artifact_id):
        raise ModelNotAvailableError(
            f"No trained model artifact loaded ({artifact_id}). Run scripts/train_pk_ops.py."
        )
    artifact = get_loaded_artifact(artifact_id)
    features = build_ops_feature_row(payload)
    # Ensure column order matches training
    features = features[artifact.feature_columns]
    proba = float(artifact.model.predict_proba(features)[0][1])
    score = int(max(0, min(100, round(proba * 100))))
    category = risk_category(score)
    top = top_shap_features(artifact.model, features, top_k=5)
    return {
        "transaction_id": payload.get("transaction_id"),
        "fraud_probability": round(proba, 6),
        "risk_score": score,
        "prediction": category,
        "model_name": artifact.metadata.get("model_name", "xgboost"),
        "model_version": artifact.metadata.get("model_version", "1.0.0"),
        "artifact_id": artifact_id,
        "dataset_id": artifact.metadata.get("dataset_id"),
        "data_tier": artifact.metadata.get("data_tier"),
        "top_features": top,
        "prediction_timestamp": datetime.now(UTC).isoformat(),
    }
