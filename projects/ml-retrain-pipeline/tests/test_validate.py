import pandas as pd
import pytest

from generate import generate_stockout_frame
from validate import validate_frame


def test_valid_frame_passes():
    report = validate_frame(generate_stockout_frame(n_rows=200, seed=21))
    assert report["n_rows"] == 200
    assert 0 < report["positive_rate"] < 1


def test_missing_column_fails():
    frame = generate_stockout_frame(n_rows=200, seed=21).drop(columns=["inventory"])
    with pytest.raises(ValueError, match="missing columns"):
        validate_frame(frame)


def test_nulls_fail():
    frame = generate_stockout_frame(n_rows=200, seed=21)
    frame.loc[0, "demand_7d"] = pd.NA
    with pytest.raises(ValueError, match="missing values"):
        validate_frame(frame)
