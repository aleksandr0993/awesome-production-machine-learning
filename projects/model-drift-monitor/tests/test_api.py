from fastapi.testclient import TestClient

import app as service
from generate import generate_window
from monitor import save_model, train_reference_model


def test_monitor_endpoint(tmp_path, monkeypatch):
    reference = generate_window(n_rows=200, seed=33, drifted=False)
    model = train_reference_model(reference)
    model_path = tmp_path / "model.joblib"
    save_model(model, model_path)
    monkeypatch.setattr("monitor.MODEL_PATH", model_path)
    monkeypatch.setattr("app.load_model", lambda: model)

    client = TestClient(service.app)
    assert client.get("/health").json()["status"] == "ok"

    stable = generate_window(n_rows=80, seed=34, drifted=False)
    drifted = generate_window(n_rows=80, seed=35, drifted=True)
    stable_response = client.post(
        "/monitor",
        json={
            "reference": reference.to_dict(orient="records"),
            "current": stable.to_dict(orient="records"),
        },
    )
    drifted_response = client.post(
        "/monitor",
        json={
            "reference": reference.to_dict(orient="records"),
            "current": drifted.to_dict(orient="records"),
        },
    )
    assert stable_response.status_code == 200
    assert drifted_response.status_code == 200
    assert drifted_response.json()["alert"] is True


def test_monitor_rejects_short_window():
    client = TestClient(service.app)
    response = client.post("/monitor", json={"current": [{"amount": 1, "tenure_months": 1, "txn_count": 1, "recency_days": 1}]})
    assert response.status_code == 422


def test_health_requires_model(tmp_path, monkeypatch):
    monkeypatch.setattr("monitor.MODEL_PATH", tmp_path / "missing.joblib")
    client = TestClient(service.app)
    response = client.get("/health")
    assert response.status_code == 503


def test_monitor_rejects_invalid_and_single_class_labels(tmp_path, monkeypatch):
    reference = generate_window(n_rows=80, seed=33, drifted=False)
    model = train_reference_model(reference)
    model_path = tmp_path / "model.joblib"
    save_model(model, model_path)
    monkeypatch.setattr("monitor.MODEL_PATH", model_path)
    client = TestClient(service.app)

    invalid = reference.copy()
    invalid["label"] = 7
    invalid_response = client.post(
        "/monitor",
        json={"current": invalid.to_dict(orient="records")},
    )
    assert invalid_response.status_code == 422

    single_class = reference.copy()
    single_class["label"] = 0
    single_response = client.post(
        "/monitor",
        json={"current": single_class.to_dict(orient="records")},
    )
    assert single_response.status_code == 422
    assert "both classes" in single_response.json()["detail"]


def test_monitor_requires_reference_labels_when_current_labels_are_present():
    reference = generate_window(n_rows=80, seed=33, drifted=False)
    current = generate_window(n_rows=80, seed=34, drifted=False)
    reference_rows = reference.drop(columns=["label"]).to_dict(orient="records")
    client = TestClient(service.app)
    response = client.post(
        "/monitor",
        json={"reference": reference_rows, "current": current.to_dict(orient="records")},
    )
    assert response.status_code == 422
    assert "reference labels" in response.json()["detail"]
