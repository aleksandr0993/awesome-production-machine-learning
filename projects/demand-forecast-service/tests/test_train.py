from pathlib import Path

from generate import generate_demand
from train import train_model


def test_model_beats_seasonal_baseline(tmp_path: Path):
    metrics = train_model(
        history=generate_demand(n_days=400, seed=7),
        seed=7,
        test_days=60,
        model_dir=tmp_path,
    )
    assert metrics["beats_baseline_rmse"] is True
    assert metrics["model"]["rmse"] < metrics["baseline_lag_7"]["rmse"]
    assert (tmp_path / "model.joblib").exists()
    assert (tmp_path / "metrics.json").exists()
