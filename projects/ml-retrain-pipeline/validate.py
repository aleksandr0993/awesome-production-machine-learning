"""Schema and quality checks before training."""

from __future__ import annotations

import pandas as pd

from generate import FEATURE_COLUMNS, REQUIRED_COLUMNS


def validate_frame(frame: pd.DataFrame) -> dict[str, int | float]:
    missing = [column for column in REQUIRED_COLUMNS if column not in frame.columns]
    if missing:
        raise ValueError(f"missing columns: {missing}")
    if frame.empty:
        raise ValueError("dataset is empty")
    if frame[REQUIRED_COLUMNS].isna().any().any():
        raise ValueError("dataset contains missing values")
    if not set(frame["stockout"].unique()).issubset({0, 1}):
        raise ValueError("stockout must be binary")
    if not set(frame["promo"].unique()).issubset({0, 1}):
        raise ValueError("promo must be binary")
    if (frame[FEATURE_COLUMNS] < 0).any().any():
        raise ValueError("feature values must be non-negative")
    if frame["stockout"].nunique() < 2:
        raise ValueError("both stockout classes must be present")

    dates = pd.to_datetime(frame["as_of_date"])
    if dates.duplicated().any():
        raise ValueError("as_of_date must be unique")

    return {
        "n_rows": int(len(frame)),
        "positive_rate": float(frame["stockout"].mean()),
        "start": str(dates.min()),
        "end": str(dates.max()),
    }
