"""FastAPI ticket routing service."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import joblib
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator

from preprocess import MAX_TEXT_LENGTH, normalize_text

MODEL_PATH = Path(os.environ.get("MODEL_PATH", "models/model.joblib"))
MAX_BATCH = 50

app = FastAPI(title="Support Ticket NLP API", version="1.0.0")
_BUNDLE: dict[str, Any] | None = None


class TicketRequest(BaseModel):
    text: str = Field(min_length=1, max_length=MAX_TEXT_LENGTH)

    @field_validator("text")
    @classmethod
    def valid_text(cls, value: str) -> str:
        normalize_text(value)
        return value


class BatchTicketRequest(BaseModel):
    tickets: list[TicketRequest]


def load_bundle() -> dict[str, Any]:
    global _BUNDLE
    if _BUNDLE is None:
        if not MODEL_PATH.exists():
            raise FileNotFoundError(f"model artifact not found: {MODEL_PATH}")
        _BUNDLE = joblib.load(MODEL_PATH)
    return _BUNDLE


def _classify(text: str) -> dict[str, Any]:
    bundle = load_bundle()
    pipeline = bundle["pipeline"]
    labels = list(pipeline.classes_)
    probabilities = pipeline.predict_proba([text])[0]
    ranked = sorted(
        (
            {"label": label, "confidence": round(float(prob), 4)}
            for label, prob in zip(labels, probabilities, strict=True)
        ),
        key=lambda item: item["confidence"],
        reverse=True,
    )
    return {
        "label": ranked[0]["label"],
        "confidence": ranked[0]["confidence"],
        "scores": ranked,
    }


@app.get("/health")
def health() -> dict[str, Any]:
    try:
        load_bundle()
        return {"status": "ok", "model_path": str(MODEL_PATH)}
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.post("/classify")
def classify(payload: TicketRequest) -> dict[str, Any]:
    try:
        return _classify(payload.text)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.post("/classify/batch")
def classify_batch(payload: BatchTicketRequest) -> dict[str, Any]:
    if not payload.tickets:
        raise HTTPException(status_code=422, detail="tickets must not be empty")
    if len(payload.tickets) > MAX_BATCH:
        raise HTTPException(status_code=422, detail=f"batch size limit is {MAX_BATCH}")
    try:
        return {"predictions": [_classify(ticket.text) for ticket in payload.tickets]}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
