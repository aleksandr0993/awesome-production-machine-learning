"""Train a next-day demand model and compare it with a seasonal naive baseline."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import mlflow
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error

from features import FEATURE_COLUMNS, build_training_frame, time_split
from generate import DEFAULT_SEED, generate_demand

MODEL_DIR = Path("models")
EXPERIMENT_NAME = "demand-forecast"


def rmse(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.sqrt(mean_squared_error(y_true, y_pred)))


def evaluate(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    return {
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "rmse": rmse(y_true, y_pred),
    }


def train_model(
    history: pd.DataFrame | None = None,
    seed: int = DEFAULT_SEED,
    test_days: int = 90,
    model_dir: Path = MODEL_DIR,
) -> dict:
    history = generate_demand(seed=seed) if history is None else history
    featured = build_training_frame(history)
    train, test = time_split(featured, test_days=test_days)

    model = HistGradientBoostingRegressor(
        max_depth=4,
        learning_rate=0.08,
        max_iter=200,
        random_state=seed,
    )
    model.fit(train[FEATURE_COLUMNS], train["demand"])

    model_pred = model.predict(test[FEATURE_COLUMNS])
    baseline_pred = test["lag_7"].to_numpy()
    y_true = test["demand"].to_numpy()

    metrics = {
        "seed": seed,
        "n_train": int(len(train)),
        "n_test": int(len(test)),
        "train_end": str(pd.to_datetime(train["date"]).max().date()),
        "test_start": str(pd.to_datetime(test["date"]).min().date()),
        "test_end": str(pd.to_datetime(test["date"]).max().date()),
        "model": evaluate(y_true, model_pred),
        "baseline_lag_7": evaluate(y_true, baseline_pred),
    }
    metrics["beats_baseline_rmse"] = metrics["model"]["rmse"] < metrics["baseline_lag_7"]["rmse"]

    model_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {"model": model, "feature_columns": FEATURE_COLUMNS, "seed": seed},
        model_dir / "model.joblib",
    )
    (model_dir / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")

    mlflow.set_experiment(EXPERIMENT_NAME)
    with mlflow.start_run(run_name="hist-gradient-boosting"):
        mlflow.log_params(
            {
                "seed": seed,
                "test_days": test_days,
                "max_depth": 4,
                "learning_rate": 0.08,
                "max_iter": 200,
            }
        )
        mlflow.log_metrics(
            {
                "model_mae": metrics["model"]["mae"],
                "model_rmse": metrics["model"]["rmse"],
                "baseline_mae": metrics["baseline_lag_7"]["mae"],
                "baseline_rmse": metrics["baseline_lag_7"]["rmse"],
            }
        )
        mlflow.log_artifact(str(model_dir / "metrics.json"))

    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description="Train the demand forecast model")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--test-days", type=int, default=90)
    parser.add_argument("--model-dir", type=Path, default=MODEL_DIR)
    args = parser.parse_args()
    metrics = train_model(seed=args.seed, test_days=args.test_days, model_dir=args.model_dir)
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
