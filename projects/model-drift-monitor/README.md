# Model Drift Monitor

Compares a reference window with a current window and writes a JSON report. The monitor checks feature PSI and KS, prediction drift, and delayed-label ROC-AUC on a held-out tail of the reference window.

## Reproduce

```bash
python -m pip install -r requirements.txt
python generate.py
python - <<'PY'
from generate import generate_window
from monitor import save_model, train_reference_model
save_model(train_reference_model(generate_window(drifted=False)))
PY
python monitor.py --current data/generated/current_stable.csv --reference data/generated/reference.csv --output reports/stable.json
python monitor.py --current data/generated/current_drifted.csv --reference data/generated/reference.csv --output reports/drifted.json
python -m pytest -q
uvicorn app:app --host 127.0.0.1 --port 8002
```

## Committed reports

Both windows contain 800 rows. Alert thresholds are PSI 0.20, KS 0.15, and AUC drop 0.08.

| Window | Feature drift | Prediction PSI | Holdout reference AUC | Current AUC | Alert |
|---|---|---:|---:|---:|---|
| Stable | none | 0.038 | 0.710 | 0.739 | no |
| Drifted | amount, txn_count, recency_days | 8.464 | 0.710 | 0.696 | yes |

The drifted alert is driven by feature and prediction drift. The delayed-label AUC drop on that window is 0.013, below the 0.08 threshold.

## API

`GET /health` returns 503 when the model artifact is missing.

`POST /monitor` with `current` rows and an optional `reference` window. Each window needs at least 50 rows and at most 5000 rows. Labels, when present, must be 0 or 1 and contain both classes. A supplied reference window is scored with a model trained on that reference.

## Limitations

The windows are synthetic. Thresholds are demonstration defaults, not a production alerting policy. The API has no authentication and loads a local joblib artifact, so it is meant for local runs.
