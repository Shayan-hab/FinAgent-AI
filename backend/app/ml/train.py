"""Train XGBoost / LightGBM fraud models."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier

from app.core.config import get_settings
from app.data.synthetic.generator import GeneratorConfig, generate_ops_feature_frame
from app.ml.config import OPS_FEATURE_COLUMNS, PAYSIM_FEATURE_COLUMNS
from app.ml.evaluate import evaluate_binary_classifier
from app.ml.explainability import global_feature_importance
from app.ml.model_registry import save_artifact

try:
    from lightgbm import LGBMClassifier
except ImportError:  # pragma: no cover
    LGBMClassifier = None


def _build_model(model_family: str, scale_pos_weight: float) -> Any:
    settings_family = model_family.lower()
    if settings_family == "lightgbm":
        if LGBMClassifier is None:
            raise RuntimeError("lightgbm is not installed")
        return LGBMClassifier(
            n_estimators=200,
            learning_rate=0.05,
            num_leaves=31,
            subsample=0.9,
            colsample_bytree=0.9,
            random_state=42,
            scale_pos_weight=scale_pos_weight,
        )
    # default XGBoost
    return XGBClassifier(
        n_estimators=200,
        max_depth=5,
        learning_rate=0.05,
        subsample=0.9,
        colsample_bytree=0.9,
        objective="binary:logistic",
        eval_metric="aucpr",
        random_state=42,
        n_jobs=4,
        scale_pos_weight=scale_pos_weight,
    )


def train_pk_ops(
    *,
    n_transactions: int = 8000,
    seed: int | None = None,
    artifact_id: str = "pk_ops_xgb_v1",
) -> dict[str, Any]:
    settings = get_settings()
    seed = settings.synthetic_seed if seed is None else seed
    df = generate_ops_feature_frame(
        GeneratorConfig(
            n_transactions=n_transactions,
            seed=seed,
            generator_version=settings.synthetic_generator_version,
        )
    )
    x = df[OPS_FEATURE_COLUMNS].astype(float)
    y = df["label"].astype(int)
    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=0.25, random_state=seed, stratify=y
    )
    pos = float(y_train.sum())
    neg = float(len(y_train) - y_train.sum())
    scale = neg / max(pos, 1.0)
    model = _build_model(settings.ml_primary_model, scale)
    model.fit(x_train, y_train)
    proba = model.predict_proba(x_test)[:, 1]
    evaluation = evaluate_binary_classifier(
        y_test.to_numpy(),
        proba,
        dataset_id="pk_synthetic_v1",
        data_tier="C",
        extra={
            "split": "stratified_holdout_25pct",
            "generator_version": settings.synthetic_generator_version,
            "seed": seed,
            "feature_importance": global_feature_importance(model, OPS_FEATURE_COLUMNS),
            "disclaimer": (
                "Trained on Tier C synthetic Pakistani banking scenarios. "
                "Not real bank customers or official SBP microdata."
            ),
        },
    )
    metadata = {
        "model_name": settings.ml_primary_model,
        "model_version": "1.0.0",
        "artifact_id": artifact_id,
        "dataset_id": "pk_synthetic_v1",
        "data_tier": "C",
        "trained_at": datetime.now(UTC).isoformat(),
        "n_train": int(len(x_train)),
        "n_test": int(len(x_test)),
        "currency": "PKR",
    }
    save_artifact(
        artifact_id=artifact_id,
        model=model,
        feature_columns=OPS_FEATURE_COLUMNS,
        metadata=metadata,
        evaluation=evaluation,
    )
    return {"metadata": metadata, "evaluation": evaluation}


def train_paysim(
    *,
    csv_path: str | None = None,
    sample_rows: int = 300_000,
    artifact_id: str = "paysim_xgb_v1",
) -> dict[str, Any]:
    from app.data.pipelines.paysim.preprocess import (
        dataset_card,
        find_paysim_csv,
        load_paysim_raw,
        paysim_xy,
    )

    path = Path(csv_path) if csv_path else find_paysim_csv()
    if path is None:
        raise FileNotFoundError(
            "PaySim CSV not found. Run scripts/download_paysim.py or place CSV under ml/datasets/paysim/"
        )
    raw = load_paysim_raw(path, sample_rows=sample_rows)
    x, y = paysim_xy(raw)
    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=0.25, random_state=42, stratify=y
    )
    pos = float(y_train.sum())
    neg = float(len(y_train) - y_train.sum())
    model = _build_model(get_settings().ml_primary_model, neg / max(pos, 1.0))
    model.fit(x_train, y_train)
    proba = model.predict_proba(x_test)[:, 1]
    evaluation = evaluate_binary_classifier(
        y_test.to_numpy(),
        proba,
        dataset_id="paysim",
        data_tier="A",
        extra={
            "split": "stratified_holdout_25pct",
            "feature_importance": global_feature_importance(model, PAYSIM_FEATURE_COLUMNS),
            "dataset_card": dataset_card(),
            "disclaimer": "Research model on PaySim — not Pakistan bank performance.",
        },
    )
    metadata = {
        "model_name": get_settings().ml_primary_model,
        "model_version": "1.0.0",
        "artifact_id": artifact_id,
        "dataset_id": "paysim",
        "data_tier": "A",
        "trained_at": datetime.now(UTC).isoformat(),
        "n_train": int(len(x_train)),
        "n_test": int(len(x_test)),
        "source_csv": str(path),
    }
    save_artifact(
        artifact_id=artifact_id,
        model=model,
        feature_columns=PAYSIM_FEATURE_COLUMNS,
        metadata=metadata,
        evaluation=evaluation,
    )
    return {"metadata": metadata, "evaluation": evaluation}
