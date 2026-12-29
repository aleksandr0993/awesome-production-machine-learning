# Support Ticket NLP API

Routes synthetic support tickets into `billing`, `technical`, `account`, or `shipping`. The production candidate is TF-IDF with unigrams and bigrams plus logistic regression.

## Reproduce

```bash
python -m pip install -r requirements.txt
python train.py
python -m pytest -q
uvicorn app:app --host 127.0.0.1 --port 8001
```

## Evaluation

The committed run uses seed 11, 320 generated tickets, and a stratified 240/80 split.

| Label | Precision | Recall | F1 | Support |
|---|---:|---:|---:|---:|
| billing | 0.74 | 0.70 | 0.72 | 20 |
| technical | 0.83 | 0.75 | 0.79 | 20 |
| account | 0.86 | 0.95 | 0.90 | 20 |
| shipping | 0.81 | 0.85 | 0.83 | 20 |

Macro F1 is 0.81. The generator injects shared phrasing and occasional cross-topic sentences, so the score is not a keyword lookup.

Confusion matrix, rows = true labels, columns = predicted labels in the order billing, technical, account, shipping:

```
14  2  2  2
 2 15  1  2
 1  0 19  0
 2  1  0 17
```

## API

`GET /health`

`POST /classify` with `{"text": "..."}`. Text is limited to 2000 characters.

`POST /classify/batch` accepts up to 50 tickets and returns a label, confidence, and per-class scores.

## Limitations

Tickets are synthetic English templates. The API is a local demonstration and is not connected to a helpdesk. It has no authentication and loads a local joblib artifact.
