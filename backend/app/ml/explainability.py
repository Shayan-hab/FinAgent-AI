"""SHAP explanations for tree models."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

try:
    import shap
except ImportError:  # pragma: no cover
    shap = None


def top_shap_features(
    model: Any,
    feature_frame: pd.DataFrame,
    *,
    top_k: int = 5,
) -> list[dict[str, Any]]:
    """Return top contributing features for a single-row (or small) frame."""
    if shap is None:
        # Fallback: use feature importances if SHAP unavailable
        if hasattr(model, "feature_importances_"):
            importances = model.feature_importances_
            pairs = sorted(
                zip(feature_frame.columns, importances, strict=True),
                key=lambda x: abs(float(x[1])),
                reverse=True,
            )[:top_k]
            return [{"feature": f, "contribution": float(v)} for f, v in pairs]
        return []

    explainer = shap.TreeExplainer(model)
    values = explainer.shap_values(feature_frame)
    if isinstance(values, list):
        # binary booster sometimes returns [class0, class1]
        values = values[1]
    row = np.array(values[0]).reshape(-1)
    pairs = sorted(
        zip(feature_frame.columns, row, strict=True),
        key=lambda x: abs(float(x[1])),
        reverse=True,
    )[:top_k]
    return [{"feature": str(f), "contribution": float(v)} for f, v in pairs]


def global_feature_importance(model: Any, feature_columns: list[str]) -> list[dict[str, Any]]:
    if not hasattr(model, "feature_importances_"):
        return []
    pairs = sorted(
        zip(feature_columns, model.feature_importances_, strict=True),
        key=lambda x: float(x[1]),
        reverse=True,
    )
    return [{"feature": f, "importance": float(v)} for f, v in pairs]
