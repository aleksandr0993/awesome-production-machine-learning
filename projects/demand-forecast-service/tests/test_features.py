import pandas as pd
import pytest

from features import FEATURE_COLUMNS, build_training_frame, features_from_history, time_split
from generate import generate_demand


def test_generator_is_deterministic():
    left = generate_demand(n_days=40, seed=7)
    right = generate_demand(n_days=40, seed=7)
    pd.testing.assert_frame_equal(left, right)


def test_training_features_do_not_use_same_day_demand():
    history = generate_demand(n_days=40, seed=7)
    featured = build_training_frame(history)
    first = featured.iloc[0]
    source = history.copy()
    source["date"] = pd.to_datetime(source["date"])
    row = source.loc[source["date"] == first["date"]].iloc[0]
    previous = source.loc[source["date"] < first["date"]]
    assert first["lag_1"] == previous["demand"].iloc[-1]
    assert first["rolling_mean_7"] == previous["demand"].iloc[-7:].mean()
    assert set(FEATURE_COLUMNS).issubset(featured.columns)


def test_future_demand_does_not_change_past_features():
    history = generate_demand(n_days=40, seed=7)
    featured = build_training_frame(history)
    mutated = history.copy()
    mutated.loc[mutated.index[-1], "demand"] = 9999.0
    mutated_featured = build_training_frame(mutated)
    pd.testing.assert_series_equal(
        featured.iloc[-2][FEATURE_COLUMNS],
        mutated_featured.iloc[-2][FEATURE_COLUMNS],
        check_names=False,
    )


def test_time_split_is_strictly_ordered():
    featured = build_training_frame(generate_demand(n_days=120, seed=7))
    train, test = time_split(featured, test_days=30)
    assert train["date"].max() < test["date"].min()


def test_serving_features_require_history():
    history = generate_demand(n_days=10, seed=7)
    with pytest.raises(ValueError, match="at least 14"):
        features_from_history(history, promo=0)


def test_gapped_history_is_rejected():
    history = generate_demand(n_days=30, seed=7).drop(index=20).reset_index(drop=True)
    with pytest.raises(ValueError, match="consecutive daily"):
        features_from_history(history, promo=0)
    with pytest.raises(ValueError, match="consecutive daily"):
        build_training_frame(history)
