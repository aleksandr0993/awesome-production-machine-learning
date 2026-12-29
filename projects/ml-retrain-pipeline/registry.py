"""Filesystem model registry with SQLite metadata and a promotion log."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import joblib

ARTIFACTS = Path("artifacts")
REGISTRY_DIR = ARTIFACTS / "registry"
PRODUCTION_DIR = ARTIFACTS / "production"
METADATA_DB = ARTIFACTS / "metadata.sqlite"
PROMOTION_LOG = ARTIFACTS / "promotion_log.jsonl"


def _connect() -> sqlite3.Connection:
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(METADATA_DB)
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS runs (
            run_id TEXT PRIMARY KEY,
            created_at TEXT NOT NULL,
            candidate_auc REAL NOT NULL,
            production_auc REAL,
            promoted INTEGER NOT NULL,
            reason TEXT NOT NULL
        )
        """
    )
    return connection


def save_candidate(run_id: str, bundle: dict, metrics: dict) -> Path:
    path = REGISTRY_DIR / run_id
    path.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, path / "model.joblib")
    (path / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    return path


def load_production() -> dict | None:
    model_path = PRODUCTION_DIR / "model.joblib"
    metrics_path = PRODUCTION_DIR / "metrics.json"
    if not model_path.exists() or not metrics_path.exists():
        return None
    return {
        "bundle": joblib.load(model_path),
        "metrics": json.loads(metrics_path.read_text()),
    }


def promote(run_id: str, bundle: dict, metrics: dict) -> None:
    PRODUCTION_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, PRODUCTION_DIR / "model.joblib")
    payload = dict(metrics)
    payload["run_id"] = run_id
    (PRODUCTION_DIR / "metrics.json").write_text(json.dumps(payload, indent=2) + "\n")


def record_decision(
    run_id: str,
    candidate_auc: float,
    production_auc: float | None,
    promoted: bool,
    reason: str,
) -> None:
    created_at = datetime.now(timezone.utc).isoformat()
    with _connect() as connection:
        connection.execute(
            """
            INSERT INTO runs (run_id, created_at, candidate_auc, production_auc, promoted, reason)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (run_id, created_at, candidate_auc, production_auc, int(promoted), reason),
        )
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    with PROMOTION_LOG.open("a", encoding="utf-8") as handle:
        handle.write(
            json.dumps(
                {
                    "run_id": run_id,
                    "created_at": created_at,
                    "candidate_auc": candidate_auc,
                    "production_auc": production_auc,
                    "promoted": promoted,
                    "reason": reason,
                }
            )
            + "\n"
        )
