"""Shared preprocessing utilities."""

from __future__ import annotations

import pandas as pd


def assert_no_null_features(frame: pd.DataFrame, columns: list[str]) -> None:
    missing = frame[columns].isna().any()
    bad = [c for c, is_bad in missing.items() if bool(is_bad)]
    if bad:
        raise ValueError(f"Nulls present in feature columns: {bad}")
