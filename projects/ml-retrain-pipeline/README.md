# ML Retrain Pipeline

A local DAG runner for scheduled retraining. Apache Airflow is not required. The same task functions can be called from tests without a long-lived scheduler.

```mermaid
flowchart LR
  generate --> validate --> train --> evaluate --> gate --> promote
```

## Tasks

1. `generate` — seeded warehouse stockout-risk rows
2. `validate` — schema, missing values, binary labels, unique timestamps
3. `train` — time-based split and a random forest
4. `evaluate` — ROC-AUC on the later holdout
5. `gate` — promote only if candidate AUC is finite and at least 0.70 and, when a production model exists, improves AUC by at least 0.005. A holdout with one class stops the run before promotion.
6. `promote` — write the production artifact, SQLite metadata, and a JSONL promotion log

## Reproduce

```bash
python -m pip install -r requirements.txt
python pipeline.py
python pipeline.py --seed 22
python -m pytest -q
```

## Committed run

| Run | Seed | Candidate AUC | Production AUC on the same holdout | Decision |
|---|---:|---:|---:|---|
| First | 21 | 0.764 | none | promoted |
| Second | 22 | 0.740 | 0.769 | rejected, lift below 0.005 |

The production artifact after these runs is the first model.

## Limitations

The data are synthetic. The runner is a local demonstration of validation, evaluation, and promotion. It is not a deployed Airflow cluster.
