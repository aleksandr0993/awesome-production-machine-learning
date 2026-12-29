"""FastAPI serving layer for next-day demand forecasts."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator

from features import MIN_HISTORY_DAYS, features_from_history

MAX_HISTORY_DAYS = 3650

MODEL_PATH = Path(os.environ.get("MODEL_PATH", "models/model.joblib"))

app = FastAPI(title="Demand Forecast Service", version="1.0.0")
_BUNDLE: dict[str, Any] | None = None


class HistoryPoint(BaseModel):
    date: str
    demand: float = Field(ge=0)
    promo: int

    @field_validator("promo")
    @classmethod
    def promo_flag(cls, value: int) -> int:
        if value not in (0, 1):
            raise ValueError("promo must be 0 or 1")
        return value


class PredictRequest(BaseModel):
    history: list[HistoryPoint]
    promo: int

    @field_validator("promo")
    @classmethod
    def promo_flag(cls, value: int) -> int:
        if value not in (0, 1):
            raise ValueError("promo must be 0 or 1")
        return value

    @field_validator("history")
    @classmethod
    def enough_history(cls, value: list[HistoryPoint]) -> list[HistoryPoint]:
        if len(value) < MIN_HISTORY_DAYS:
            raise ValueError(f"history must contain at least {MIN_HISTORY_DAYS} days")
        if len(value) > MAX_HISTORY_DAYS:
            raise ValueError(f"history must contain at most {MAX_HISTORY_DAYS} days")
        return value


class BatchPredictRequest(BaseModel):
    records: list[PredictRequest]


def load_bundle() -> dict[str, Any]:
    global _BUNDLE
    if _BUNDLE is None:
        if not MODEL_PATH.exists():
            raise FileNotFoundError(f"model artifact not found: {MODEL_PATH}")
        _BUNDLE = joblib.load(MODEL_PATH)
    return _BUNDLE


def _predict_one(payload: PredictRequest) -> dict[str, Any]:
    bundle = load_bundle()
    history = pd.DataFrame([point.model_dump() for point in payload.history])
    features = features_from_history(history, payload.promo)
    prediction = float(bundle["model"].predict(features[bundle["feature_columns"]])[0])
    next_date = str((pd.to_datetime(history["date"]).max() + pd.Timedelta(days=1)).date())
    return {
        "forecast_date": next_date,
        "predicted_demand": round(max(prediction, 0.0), 3),
        "promo": payload.promo,
    }


@app.get("/health")
def health() -> dict[str, Any]:
    try:
        load_bundle()
        return {"status": "ok", "model_path": str(MODEL_PATH)}
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.post("/predict")
def predict(payload: PredictRequest) -> dict[str, Any]:
    try:
        return _predict_one(payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.post("/predict/batch")
def predict_batch(payload: BatchPredictRequest) -> dict[str, Any]:
    if not payload.records:
        raise HTTPException(status_code=422, detail="records must not be empty")
    if len(payload.records) > 100:
        raise HTTPException(status_code=422, detail="batch size limit is 100")
    try:
        return {"predictions": [_predict_one(record) for record in payload.records]}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
