"""Leakage-safe lag and calendar features for next-day demand."""

from __future__ import annotations

import pandas as pd

FEATURE_COLUMNS = [
    "lag_1",
    "lag_7",
    "lag_14",
    "rolling_mean_7",
    "day_of_week",
    "promo",
]
MIN_HISTORY_DAYS = 14


def _ensure_sorted(frame: pd.DataFrame) -> pd.DataFrame:
    required = {"date", "promo", "demand"}
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"missing columns: {sorted(missing)}")
    out = frame.copy()
    out["date"] = pd.to_datetime(out["date"])
    out = out.sort_values("date").reset_index(drop=True)
    if out["date"].duplicated().any():
        raise ValueError("duplicate dates are not allowed")
    if len(out) >= 2 and not out["date"].diff().iloc[1:].eq(pd.Timedelta(days=1)).all():
        raise ValueError("history dates must be consecutive daily values")
    return out


def build_training_frame(history: pd.DataFrame) -> pd.DataFrame:
    """Build supervised rows. Features at day t use only demand up to t-1."""
    frame = _ensure_sorted(history)
    frame["lag_1"] = frame["demand"].shift(1)
    frame["lag_7"] = frame["demand"].shift(7)
    frame["lag_14"] = frame["demand"].shift(14)
    frame["rolling_mean_7"] = frame["demand"].shift(1).rolling(7, min_periods=7).mean()
    frame["day_of_week"] = frame["date"].dt.dayofweek
    featured = frame.dropna(subset=FEATURE_COLUMNS + ["demand"]).reset_index(drop=True)
    return featured


def features_from_history(history: pd.DataFrame, promo: int) -> pd.DataFrame:
    """Create a one-row feature frame for the day after the last history date."""
    frame = _ensure_sorted(history)
    if len(frame) < MIN_HISTORY_DAYS:
        raise ValueError(f"need at least {MIN_HISTORY_DAYS} history days")
    if promo not in (0, 1):
        raise ValueError("promo must be 0 or 1")

    next_date = frame["date"].iloc[-1] + pd.Timedelta(days=1)
    row = {
        "lag_1": float(frame["demand"].iloc[-1]),
        "lag_7": float(frame["demand"].iloc[-7]),
        "lag_14": float(frame["demand"].iloc[-14]),
        "rolling_mean_7": float(frame["demand"].iloc[-7:].mean()),
        "day_of_week": int(next_date.dayofweek),
        "promo": int(promo),
    }
    return pd.DataFrame([row], columns=FEATURE_COLUMNS)


def time_split(featured: pd.DataFrame, test_days: int = 90) -> tuple[pd.DataFrame, pd.DataFrame]:
    if test_days <= 0 or test_days >= len(featured):
        raise ValueError("test_days must leave a non-empty train split")
    train = featured.iloc[:-test_days].reset_index(drop=True)
    test = featured.iloc[-test_days:].reset_index(drop=True)
    if train["date"].max() >= test["date"].min():
        raise RuntimeError("time split leaked future dates into train")
    return train, test
