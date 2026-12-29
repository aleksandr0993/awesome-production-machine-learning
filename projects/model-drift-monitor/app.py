"""FastAPI wrapper around the drift monitor."""

from __future__ import annotations

from typing import Any

import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from generate import FEATURE_COLUMNS, generate_window
from monitor import build_report, load_model, save_model, train_reference_model

app = FastAPI(title="Model Drift Monitor", version="1.0.0")


class WindowRow(BaseModel):
    amount: float = Field(ge=0)
    tenure_months: float = Field(ge=0)
    txn_count: int = Field(ge=0)
    recency_days: float = Field(ge=0)
    label: int | None = None


class MonitorRequest(BaseModel):
    current: list[WindowRow]
    reference: list[WindowRow] | None = None


def _frame(rows: list[WindowRow]) -> pd.DataFrame:
    frame = pd.DataFrame([row.model_dump() for row in rows])
    missing = [column for column in FEATURE_COLUMNS if column not in frame.columns]
    if missing:
        raise ValueError(f"missing columns: {missing}")
    return frame


def _model_and_reference(reference_rows: list[WindowRow] | None):
    reference = _frame(reference_rows) if reference_rows else generate_window(drifted=False)
    try:
        model = load_model()
    except FileNotFoundError:
        if "label" not in reference.columns or reference["label"].isna().any():
            raise HTTPException(status_code=503, detail="reference labels are required to train a model")
        model = train_reference_model(reference)
        save_model(model)
    return model, reference


@app.get("/health")
def health() -> dict[str, Any]:
    return {"status": "ok"}


@app.post("/monitor")
def monitor(payload: MonitorRequest) -> dict[str, Any]:
    if len(payload.current) < 50:
        raise HTTPException(status_code=422, detail="current window must contain at least 50 rows")
    try:
        current = _frame(payload.current)
        model, reference = _model_and_reference(payload.reference)
        if len(reference) < 50:
            raise HTTPException(status_code=422, detail="reference window must contain at least 50 rows")
        include_labels = "label" in current.columns and current["label"].notna().all()
        return build_report(reference, current, model, include_labels=include_labels)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
