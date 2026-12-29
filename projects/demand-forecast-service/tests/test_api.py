from pathlib import Path

from fastapi.testclient import TestClient

import app as service
from generate import generate_demand
from train import train_model


def _history_payload(n_days: int = 30) -> dict:
    frame = generate_demand(n_days=n_days, seed=7)
    return {
        "history": frame.to_dict(orient="records"),
        "promo": 1,
    }


def test_health_and_predict(tmp_path: Path, monkeypatch):
    train_model(
        history=generate_demand(n_days=180, seed=7),
        seed=7,
        test_days=30,
        model_dir=tmp_path,
    )
    monkeypatch.setattr(service, "MODEL_PATH", tmp_path / "model.joblib")
    monkeypatch.setattr(service, "_BUNDLE", None)
    client = TestClient(service.app)

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    response = client.post("/predict", json=_history_payload())
    assert response.status_code == 200
    body = response.json()
    assert body["predicted_demand"] > 0
    assert body["promo"] == 1
    assert "forecast_date" in body

    batch = client.post("/predict/batch", json={"records": [_history_payload(), _history_payload()]})
    assert batch.status_code == 200
    assert len(batch.json()["predictions"]) == 2


def test_predict_rejects_short_history(tmp_path: Path, monkeypatch):
    train_model(
        history=generate_demand(n_days=180, seed=7),
        seed=7,
        test_days=30,
        model_dir=tmp_path,
    )
    monkeypatch.setattr(service, "MODEL_PATH", tmp_path / "model.joblib")
    monkeypatch.setattr(service, "_BUNDLE", None)
    client = TestClient(service.app)
    response = client.post("/predict", json=_history_payload(n_days=5))
    assert response.status_code == 422


def test_predict_rejects_gapped_history(tmp_path: Path, monkeypatch):
    train_model(
        history=generate_demand(n_days=180, seed=7),
        seed=7,
        test_days=30,
        model_dir=tmp_path,
    )
    monkeypatch.setattr(service, "MODEL_PATH", tmp_path / "model.joblib")
    monkeypatch.setattr(service, "_BUNDLE", None)
    client = TestClient(service.app)

    payload = _history_payload(n_days=30)
    del payload["history"][20]
    single = client.post("/predict", json=payload)
    batch = client.post("/predict/batch", json={"records": [payload]})
    assert single.status_code == 422
    assert "consecutive daily" in single.json()["detail"]
    assert batch.status_code == 422
