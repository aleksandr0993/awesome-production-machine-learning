import numpy as np

from drift import PSI_THRESHOLD, _psi, feature_drift
from generate import generate_window
from monitor import build_report, train_reference_model


def test_stable_window_does_not_alert():
    reference = generate_window(n_rows=600, seed=33, drifted=False)
    current = generate_window(n_rows=600, seed=34, drifted=False)
    model = train_reference_model(reference)
    report = build_report(reference, current, model)
    assert report["alert"] is False
    assert report["prediction_drift"]["drifted"] is False
    assert all(item["drifted"] is False for item in report["feature_drift"])


def test_drifted_window_alerts():
    reference = generate_window(n_rows=600, seed=33, drifted=False)
    current = generate_window(n_rows=600, seed=35, drifted=True)
    model = train_reference_model(reference)
    report = build_report(reference, current, model)
    assert report["alert"] is True
    assert any(item["drifted"] for item in report["feature_drift"])


def test_report_schema():
    reference = generate_window(n_rows=200, seed=33, drifted=False)
    current = generate_window(n_rows=200, seed=34, drifted=False)
    report = build_report(reference, current, train_reference_model(reference))
    assert set(report) >= {
        "n_reference",
        "n_current",
        "feature_drift",
        "prediction_drift",
        "delayed_labels",
        "alert",
        "thresholds",
    }
    assert report["delayed_labels"] is not None


def test_psi_counts_current_values_outside_reference_range():
    reference = generate_window(n_rows=400, seed=33, drifted=False)
    current = reference.copy()
    rng = np.random.default_rng(0)
    shifted = rng.choice(len(current), size=40, replace=False)
    current.loc[shifted, "amount"] = float(reference["amount"].max()) + 50.0

    psi = _psi(reference["amount"].to_numpy(dtype=float), current["amount"].to_numpy(dtype=float))
    amount = next(item for item in feature_drift(reference, current) if item["feature"] == "amount")

    assert psi >= PSI_THRESHOLD
    assert amount["psi"] >= PSI_THRESHOLD
    assert amount["drifted"] is True
