"""Train a TF-IDF + logistic regression ticket router."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

from generate import DEFAULT_SEED, LABELS, generate_tickets
from preprocess import normalize_text

MODEL_DIR = Path("models")


def build_pipeline(seed: int = DEFAULT_SEED) -> Pipeline:
    return Pipeline(
        steps=[
            (
                "tfidf",
                TfidfVectorizer(
                    preprocessor=normalize_text,
                    ngram_range=(1, 2),
                    min_df=1,
                    max_features=4000,
                ),
            ),
            (
                "clf",
                LogisticRegression(
                    max_iter=400,
                    random_state=seed,
                ),
            ),
        ]
    )


def train_model(
    tickets: pd.DataFrame | None = None,
    seed: int = DEFAULT_SEED,
    model_dir: Path = MODEL_DIR,
) -> dict:
    tickets = generate_tickets(seed=seed) if tickets is None else tickets
    train, test = train_test_split(
        tickets,
        test_size=0.25,
        random_state=seed,
        stratify=tickets["label"],
    )

    pipeline = build_pipeline(seed=seed)
    pipeline.fit(train["text"], train["label"])
    predicted = pipeline.predict(test["text"])

    report = classification_report(
        test["label"],
        predicted,
        labels=list(LABELS),
        output_dict=True,
        zero_division=0,
    )
    matrix = confusion_matrix(test["label"], predicted, labels=list(LABELS))
    metrics = {
        "seed": seed,
        "n_train": int(len(train)),
        "n_test": int(len(test)),
        "labels": list(LABELS),
        "macro_f1": float(f1_score(test["label"], predicted, average="macro")),
        "weighted_f1": float(f1_score(test["label"], predicted, average="weighted")),
        "per_label": {
            label: {
                "precision": float(report[label]["precision"]),
                "recall": float(report[label]["recall"]),
                "f1": float(report[label]["f1-score"]),
                "support": int(report[label]["support"]),
            }
            for label in LABELS
        },
        "confusion_matrix": {
            "labels": list(LABELS),
            "rows_true_cols_pred": matrix.tolist(),
        },
    }

    model_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump({"pipeline": pipeline, "labels": list(LABELS), "seed": seed}, model_dir / "model.joblib")
    (model_dir / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description="Train the ticket routing model")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--model-dir", type=Path, default=MODEL_DIR)
    args = parser.parse_args()
    metrics = train_model(seed=args.seed, model_dir=args.model_dir)
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
