from pathlib import Path

import pipeline
import registry
from generate import generate_stockout_frame


def _isolate_artifacts(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(registry, "ARTIFACTS", tmp_path)
    monkeypatch.setattr(registry, "REGISTRY_DIR", tmp_path / "registry")
    monkeypatch.setattr(registry, "PRODUCTION_DIR", tmp_path / "production")
    monkeypatch.setattr(registry, "METADATA_DB", tmp_path / "metadata.sqlite")
    monkeypatch.setattr(registry, "PROMOTION_LOG", tmp_path / "promotion_log.jsonl")
    monkeypatch.chdir(tmp_path)


def test_pipeline_promotes_first_model(tmp_path: Path, monkeypatch):
    _isolate_artifacts(tmp_path, monkeypatch)
    metrics = pipeline.run_pipeline(seed=21, n_rows=1200)
    assert metrics["decision"]["promote"] is True
    assert metrics["candidate_auc"] >= 0.70
    assert (tmp_path / "production" / "model.joblib").exists()
    assert (tmp_path / "promotion_log.jsonl").exists()
    assert (tmp_path / "metadata.sqlite").exists()


def test_pipeline_dry_run_rejects_invalid_schema(tmp_path: Path, monkeypatch):
    _isolate_artifacts(tmp_path, monkeypatch)
    bad = generate_stockout_frame(n_rows=200, seed=21).drop(columns=["stockout"])
    data_path = tmp_path / "bad.csv"
    bad.to_csv(data_path, index=False)
    try:
        pipeline.run_pipeline(data_path=data_path)
        raised = False
    except ValueError:
        raised = True
    assert raised is True


def test_pipeline_rejects_single_class_holdout(tmp_path: Path, monkeypatch):
    _isolate_artifacts(tmp_path, monkeypatch)
    frame = generate_stockout_frame(n_rows=400, seed=21).sort_values("as_of_date").reset_index(drop=True)
    cut = int(len(frame) * 0.75)
    frame.loc[cut:, "stockout"] = 0
    frame.loc[0, "stockout"] = 1
    data_path = tmp_path / "single_class_holdout.csv"
    frame.to_csv(data_path, index=False)
    try:
        pipeline.run_pipeline(data_path=data_path)
        raised = False
    except ValueError as exc:
        raised = "both stockout classes" in str(exc)
    assert raised is True
    assert not (tmp_path / "production" / "model.joblib").exists()
