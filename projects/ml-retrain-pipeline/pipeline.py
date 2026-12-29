"""Local DAG runner for generate -> validate -> train -> evaluate -> promote."""

from __future__ import annotations

import argparse
import json
import math
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import Pipeline

from gate import decide_promotion
from generate import DEFAULT_SEED, FEATURE_COLUMNS, generate_stockout_frame
from registry import load_production, promote, record_decision, save_candidate
from validate import validate_frame

TASKS = ("generate", "validate", "train", "evaluate", "gate", "promote")


def time_split(frame: pd.DataFrame, test_fraction: float = 0.25) -> tuple[pd.DataFrame, pd.DataFrame]:
    ordered = frame.sort_values("as_of_date").reset_index(drop=True)
    cut = int(len(ordered) * (1.0 - test_fraction))
    if cut <= 0 or cut >= len(ordered):
        raise ValueError("invalid time split")
    train = ordered.iloc[:cut].reset_index(drop=True)
    test = ordered.iloc[cut:].reset_index(drop=True)
    if train["as_of_date"].max() >= test["as_of_date"].min():
        raise RuntimeError("time split leaked future rows")
    return train, test


def train_candidate(train: pd.DataFrame, seed: int) -> Pipeline:
    model = Pipeline(
        steps=[
            (
                "clf",
                RandomForestClassifier(
                    n_estimators=120,
                    max_depth=6,
                    min_samples_leaf=4,
                    random_state=seed,
                    n_jobs=1,
                ),
            ),
        ]
    )
    model.fit(train[FEATURE_COLUMNS], train["stockout"])
    return model


def score_auc(model: Pipeline, test: pd.DataFrame) -> float:
    if test["stockout"].nunique() < 2:
        raise ValueError("holdout must contain both stockout classes")
    probabilities = model.predict_proba(test[FEATURE_COLUMNS])[:, 1]
    auc = float(roc_auc_score(test["stockout"], probabilities))
    if not math.isfinite(auc):
        raise ValueError("holdout AUC is not finite")
    return auc


def run_pipeline(
    seed: int = DEFAULT_SEED,
    n_rows: int = 1200,
    drift: bool = False,
    data_path: Path | None = None,
) -> dict:
    run_id = datetime.now(timezone.utc).strftime("run-%Y%m%dT%H%M%S%fZ")
    if data_path is None:
        frame = generate_stockout_frame(n_rows=n_rows, seed=seed, drift=drift)
    else:
        frame = pd.read_csv(data_path)

    quality = validate_frame(frame)
    train, test = time_split(frame)
    if train["stockout"].nunique() < 2 or test["stockout"].nunique() < 2:
        raise ValueError("train and test splits must both contain both stockout classes")
    candidate = train_candidate(train, seed=seed)
    candidate_auc = score_auc(candidate, test)

    production = load_production()
    production_auc = None
    if production is not None:
        production_auc = score_auc(production["bundle"]["model"], test)

    decision = decide_promotion(candidate_auc, production_auc)
    metrics = {
        "run_id": run_id,
        "seed": seed,
        "drift": drift,
        "quality": quality,
        "n_train": int(len(train)),
        "n_test": int(len(test)),
        "candidate_auc": candidate_auc,
        "production_auc": production_auc,
        "decision": decision,
        "tasks": list(TASKS),
    }
    bundle = {"model": candidate, "feature_columns": FEATURE_COLUMNS, "seed": seed}
    save_candidate(run_id, bundle, metrics)

    if decision["promote"]:
        promote(run_id, bundle, metrics)
    record_decision(
        run_id=run_id,
        candidate_auc=candidate_auc,
        production_auc=production_auc,
        promoted=bool(decision["promote"]),
        reason=str(decision["reason"]),
    )
    Path("artifacts").mkdir(parents=True, exist_ok=True)
    Path("artifacts/last_run.json").write_text(json.dumps(metrics, indent=2) + "\n")
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the local retrain DAG")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--rows", type=int, default=1200)
    parser.add_argument("--drift", action="store_true")
    parser.add_argument("--data", type=Path, default=None)
    args = parser.parse_args()
    metrics = run_pipeline(seed=args.seed, n_rows=args.rows, drift=args.drift, data_path=args.data)
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
