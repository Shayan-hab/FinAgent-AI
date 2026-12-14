"""PaySim Tier A preprocessing — separate from Pakistan ops features."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from app.ml.config import PAYSIM_FEATURE_COLUMNS, datasets_dir


REQUIRED_COLUMNS = [
    "step",
    "type",
    "amount",
    "nameOrig",
    "oldbalanceOrg",
    "newbalanceOrig",
    "nameDest",
    "oldbalanceDest",
    "newbalanceDest",
    "isFraud",
]


def find_paysim_csv(base: Path | None = None) -> Path | None:
    root = base or datasets_dir() / "paysim"
    if not root.exists():
        return None
    for name in ("PS_20174392719_1491204439457_log.csv", "Fraud.csv", "paysim.csv"):
        candidate = root / name
        if candidate.exists():
            return candidate
    csvs = list(root.glob("*.csv"))
    return csvs[0] if csvs else None


def load_paysim_raw(path: Path, sample_rows: int | None = 400_000, seed: int = 42) -> pd.DataFrame:
    """Load PaySim CSV. Optionally stratified-sample for CI/local speed."""
    df = pd.read_csv(path)
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"PaySim CSV missing columns: {missing}")
    if sample_rows is not None and len(df) > sample_rows:
        fraud = df[df["isFraud"] == 1]
        legit = df[df["isFraud"] == 0]
        n_fraud = min(len(fraud), max(5_000, int(sample_rows * 0.05)))
        n_legit = sample_rows - n_fraud
        legit_s = legit.sample(n=min(n_legit, len(legit)), random_state=seed)
        fraud_s = fraud.sample(n=n_fraud, random_state=seed)
        df = pd.concat([legit_s, fraud_s], ignore_index=True).sample(frac=1.0, random_state=seed)
    return df


def transform_paysim(df: pd.DataFrame) -> pd.DataFrame:
    """
    Feature engineering for PaySim research model.

    Note: Original authors warn against using post-transaction balances for
    detection in some framings; we retain classic research features used in
    public notebooks but document leakage risk in the dataset card.
    """
    out = df.copy()
    # Balance error features commonly used in research (document limitations)
    out["errorBalanceOrig"] = out["newbalanceOrig"] + out["amount"] - out["oldbalanceOrg"]
    out["errorBalanceDest"] = out["oldbalanceDest"] + out["amount"] - out["newbalanceDest"]
    type_dummies = pd.get_dummies(out["type"], prefix="type")
    for col in [
        "type_CASH_IN",
        "type_CASH_OUT",
        "type_DEBIT",
        "type_PAYMENT",
        "type_TRANSFER",
    ]:
        if col not in type_dummies.columns:
            type_dummies[col] = 0
    out = pd.concat([out, type_dummies[PAYSIM_FEATURE_COLUMNS[5:10]]], axis=1)
    out["label"] = out["isFraud"].astype(int)
    out["data_tier"] = "A"
    out["dataset_id"] = "paysim"
    return out


def paysim_xy(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    transformed = transform_paysim(df) if "label" not in df.columns else df
    x = transformed[PAYSIM_FEATURE_COLUMNS].astype(float)
    y = transformed["label"].astype(int)
    return x, y


def dataset_card() -> dict:
    return {
        "dataset_id": "paysim",
        "tier": "A",
        "license": "CC-BY-SA-4.0",
        "source": "https://www.kaggle.com/datasets/ealaxi/paysim1",
        "original_features": REQUIRED_COLUMNS + ["isFlaggedFraud"],
        "fraud_definition": (
            "Simulated fraudulent agents take over accounts and empty funds via "
            "TRANSFER then CASH_OUT (Lopez-Rojas et al.)."
        ),
        "limitations": [
            "Not Pakistan-specific; mobile-money African service calibration",
            "Not Raast/IBFT channel vocabulary",
            "Balance-derived features may leak post-txn information — research use only",
            "Do not present PaySim metrics as Pakistani bank performance",
        ],
        "preprocessing_steps": [
            "Optional stratified sample for local training",
            "One-hot encode transaction type",
            "Compute errorBalanceOrig/Dest research features",
        ],
        "feature_mapping": {
            "TRANSFER": "analogous_to_transfer_velocity_patterns",
            "CASH_OUT": "analogous_to_withdrawal_like_exit",
        },
        "output_schema_version": "paysim_features_v1",
        "feature_columns": PAYSIM_FEATURE_COLUMNS,
    }
