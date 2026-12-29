from pathlib import Path

from fastapi.testclient import TestClient

import app as service
from generate import generate_tickets
from train import train_model


def _client(tmp_path: Path, monkeypatch) -> TestClient:
    train_model(tickets=generate_tickets(n_per_label=30, seed=11), seed=11, model_dir=tmp_path)
    monkeypatch.setattr(service, "MODEL_PATH", tmp_path / "model.joblib")
    monkeypatch.setattr(service, "_BUNDLE", None)
    return TestClient(service.app)


def test_classify_returns_label_and_confidence(tmp_path: Path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    health = client.get("/health")
    assert health.status_code == 200

    payload = {"text": "I was charged twice for invoice 4411 and need a refund"}
    first = client.post("/classify", json=payload)
    second = client.post("/classify", json=payload)
    assert first.status_code == 200
    assert first.json() == second.json()
    assert first.json()["label"] in {"billing", "technical", "account", "shipping"}
    assert 0 <= first.json()["confidence"] <= 1

    batch = client.post(
        "/classify/batch",
        json={"tickets": [payload, {"text": "Package 8821 is late and tracking has not updated"}]},
    )
    assert batch.status_code == 200
    assert len(batch.json()["predictions"]) == 2


def test_classify_rejects_invalid_text(tmp_path: Path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    empty = client.post("/classify", json={"text": "   "})
    too_long = client.post("/classify", json={"text": "x" * 2001})
    assert empty.status_code == 422
    assert too_long.status_code == 422


def test_classify_batch_returns_503_when_model_is_missing(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(service, "MODEL_PATH", tmp_path / "missing.joblib")
    monkeypatch.setattr(service, "_BUNDLE", None)
    client = TestClient(service.app)
    payload = {"text": "I was charged twice for invoice 4411 and need a refund"}
    single = client.post("/classify", json=payload)
    batch = client.post("/classify/batch", json={"tickets": [payload]})
    assert single.status_code == 503
    assert batch.status_code == 503
