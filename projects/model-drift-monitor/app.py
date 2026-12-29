"""FastAPI wrapper around the drift monitor."""

from __future__ import annotations

from typing import Any

import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator

from generate import FEATURE_COLUMNS, generate_window
from monitor import MODEL_PATH, build_report, load_model, train_reference_model

app = FastAPI(title="Model Drift Monitor", version="1.0.0")
MAX_WINDOW_ROWS = 5000


class WindowRow(BaseModel):
    amount: float = Field(ge=0)
    tenure_months: float = Field(ge=0)
    txn_count: int = Field(ge=0)
    recency_days: float = Field(ge=0)
    label: int | None = None

    @field_validator("label")
    @classmethod
    def binary_label(cls, value: int | None) -> int | None:
        if value is not None and value not in (0, 1):
            raise ValueError("label must be 0 or 1")
        return value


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
    if reference_rows is None:
        try:
            return load_model(), generate_window(drifted=False)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

    reference = _frame(reference_rows)
    try:
        model = train_reference_model(reference)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return model, reference


@app.get("/health")
def health() -> dict[str, Any]:
    try:
        load_model()
        return {"status": "ok", "model_path": str(MODEL_PATH)}
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.post("/monitor")
def monitor(payload: MonitorRequest) -> dict[str, Any]:
    if len(payload.current) < 50:
        raise HTTPException(status_code=422, detail="current window must contain at least 50 rows")
    if len(payload.current) > MAX_WINDOW_ROWS:
        raise HTTPException(status_code=422, detail=f"current window must contain at most {MAX_WINDOW_ROWS} rows")
    if payload.reference is not None and len(payload.reference) > MAX_WINDOW_ROWS:
        raise HTTPException(status_code=422, detail=f"reference window must contain at most {MAX_WINDOW_ROWS} rows")
    try:
        current = _frame(payload.current)
        model, reference = _model_and_reference(payload.reference)
        if len(reference) < 50:
            raise HTTPException(status_code=422, detail="reference window must contain at least 50 rows")
        include_labels = current["label"].notna().all()
        if include_labels and reference["label"].isna().any():
            raise ValueError("reference labels are required for the delayed-label check")
        return build_report(reference, current, model, include_labels=include_labels)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
