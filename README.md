# Production ML Portfolio

This repository contains four original, runnable machine learning projects. Each project uses seeded synthetic data, a time-aware or held-out evaluation, tests, and a serving or pipeline entry point. The numbers below come from the committed training runs in this repository.

The previous contents of this repository were a fork of the Awesome Production Machine Learning curated list. That list is not maintained here.

## Projects

| Project | Task | Serving / runtime | Held-out result |
|---|---|---|---|
| [demand-forecast-service](projects/demand-forecast-service) | Next-day demand forecasting | FastAPI | Test RMSE 3.97 vs seasonal-naive 8.18 |
| [support-ticket-nlp-api](projects/support-ticket-nlp-api) | Support ticket topic routing | FastAPI | Macro F1 0.81 on 80 held-out tickets |
| [ml-retrain-pipeline](projects/ml-retrain-pipeline) | Stockout-risk retrain and promotion | Local DAG runner | First model promoted at ROC-AUC 0.764 |
| [model-drift-monitor](projects/model-drift-monitor) | Feature, prediction, and delayed-label drift | CLI and FastAPI | Stable window: no alert. Drifted window: alert |

## Related public work

These repositories stay separate and are linked here for context:

- [synthetic-bank-churn-calibration](https://github.com/aleksandr0993/synthetic-bank-churn-calibration) — inactivity model, calibration, and Go inference
- [ResumeAdaptor](https://github.com/aleksandr0993/ResumeAdaptor) — vacancy matching and structured LLM workflows
- [voice-support-demo](https://github.com/aleksandr0993/voice-support-demo) — synthetic voice support prototype
- [Data-Science-projects](https://github.com/aleksandr0993/Data-Science-projects) — earlier notebook portfolio

## Setup

Python 3.12 is required.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

## Tests

```bash
make test
# or
./scripts/test_all.sh
```

GitHub Actions runs the same suite on Python 3.12.

## Scope

These projects are portfolio demonstrations. They do not use customer data, production traffic, or commercial model serving. The APIs have no authentication and load local joblib artifacts. Dockerfiles and Compose files are included for local container runs.
