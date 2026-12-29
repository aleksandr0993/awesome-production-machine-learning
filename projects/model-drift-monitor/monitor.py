"""Score a current window against a reference window and emit a JSON report."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline

from drift import delayed_label_check, feature_drift, prediction_drift
from generate import DEFAULT_SEED, FEATURE_COLUMNS, generate_window

PROJECT_DIR = Path(__file__).resolve().parent
MODEL_PATH = Path(os.environ.get("MODEL_PATH", PROJECT_DIR / "models" / "model.joblib"))


def train_reference_model(reference: pd.DataFrame, seed: int = DEFAULT_SEED) -> Pipeline:
    model = Pipeline(
        steps=[
            (
                "clf",
                RandomForestClassifier(
                    n_estimators=120,
                    max_depth=6,
                    min_samples_leaf=3,
                    random_state=seed,
                    n_jobs=1,
                ),
            ),
        ]
    )
    if "label" not in reference.columns or reference["label"].isna().any():
        raise ValueError("reference labels are required to train a model")
    train_end = max(int(len(reference) * 0.7), 1)
    train = reference.iloc[:train_end]
    if train["label"].nunique() < 2:
        raise ValueError("reference training rows must contain both classes")
    model.fit(train[FEATURE_COLUMNS], train["label"])
    return model


def save_model(model: Pipeline, path: Path = MODEL_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": model, "feature_columns": FEATURE_COLUMNS}, path)


def load_model(path: Path | None = None) -> Pipeline:
    model_path = MODEL_PATH if path is None else path
    if not model_path.exists():
        raise FileNotFoundError(f"model artifact not found: {model_path}")
    return joblib.load(model_path)["model"]


def build_report(
    reference: pd.DataFrame,
    current: pd.DataFrame,
    model: Pipeline,
    include_labels: bool = True,
) -> dict:
    ref_scores = model.predict_proba(reference[FEATURE_COLUMNS])[:, 1]
    cur_scores = model.predict_proba(current[FEATURE_COLUMNS])[:, 1]
    features = feature_drift(reference, current)
    predictions = prediction_drift(ref_scores, cur_scores)
    labels = None
    if include_labels and "label" in current.columns and "label" in reference.columns:
        # Score delayed labels on a held-out tail of the reference window so
        # in-sample fit does not inflate the baseline AUC.
        holdout_start = max(int(len(reference) * 0.7), 1)
        reference_eval = reference.iloc[holdout_start:]
        reference_eval_scores = model.predict_proba(reference_eval[FEATURE_COLUMNS])[:, 1]
        labels = delayed_label_check(
            reference_eval["label"].to_numpy(),
            reference_eval_scores,
            current["label"].to_numpy(),
            cur_scores,
        )

    alert = any(item["drifted"] for item in features) or predictions["drifted"]
    if labels is not None:
        alert = alert or bool(labels["drifted"])

    return {
        "n_reference": int(len(reference)),
        "n_current": int(len(current)),
        "feature_drift": features,
        "prediction_drift": predictions,
        "delayed_labels": labels,
        "alert": bool(alert),
        "thresholds": {
            "psi": 0.20,
            "ks": 0.15,
            "auc_drop": 0.08,
        },
    }


def run_monitor(
    current: pd.DataFrame,
    reference: pd.DataFrame | None = None,
    model: Pipeline | None = None,
    output: Path | None = None,
) -> dict:
    custom_reference = reference is not None
    reference = generate_window(seed=DEFAULT_SEED, drifted=False) if reference is None else reference
    if model is None:
        if custom_reference:
            model = train_reference_model(reference)
        elif MODEL_PATH.exists():
            model = load_model()
        else:
            model = train_reference_model(reference)
            save_model(model)
    report = build_report(reference, current, model)
    if output is not None:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, indent=2) + "\n")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the drift monitor")
    parser.add_argument("--current", type=Path, required=True)
    parser.add_argument("--reference", type=Path, default=None)
    parser.add_argument("--output", type=Path, default=Path("reports/latest.json"))
    args = parser.parse_args()

    current = pd.read_csv(args.current)
    reference = pd.read_csv(args.reference) if args.reference else None
    report = run_monitor(current=current, reference=reference, output=args.output)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
