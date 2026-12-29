# Demand Forecast Service

Next-day demand forecasting on a seeded synthetic daily series with weekly seasonality, a slow trend, and promo shocks. Features at day `t` use only demand observed through `t-1`.

## Reproduce

```bash
python -m pip install -r requirements.txt
python train.py
python -m pytest -q
uvicorn app:app --host 127.0.0.1 --port 8000
```

## Evaluation

The committed run uses seed 7, 730 generated days, and a strict time split: 626 train rows ending 2025-10-01, 90 test rows from 2025-10-02 through 2025-12-30.

| Model | MAE | RMSE |
|---|---:|---:|
| HistGradientBoosting | 3.21 | 3.97 |
| Seasonal naive (`lag_7`) | 5.98 | 8.18 |

MLflow logs the same parameters and metrics under the local `mlruns/` directory.

## API

`GET /health`

`POST /predict`

```json
{
  "history": [{"date": "2025-12-01", "demand": 80.0, "promo": 0}],
  "promo": 1
}
```

`history` must contain at least 14 and at most 3650 consecutive daily rows. Gaps and duplicate dates are rejected. `POST /predict/batch` accepts up to 100 records.

## Limitations

The series is synthetic. Promo is treated as a known calendar flag. The service forecasts one day ahead and does not claim performance on real retail demand. The API has no authentication and loads a local joblib artifact, so it is meant for local runs.
