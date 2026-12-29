#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PYTHON="${PYTHON:-python3.12}"
VENV="${VENV:-$ROOT/.venv}"

if [[ ! -x "$VENV/bin/python" ]]; then
  "$PYTHON" -m venv "$VENV"
fi

"$VENV/bin/pip" install -U pip
"$VENV/bin/pip" install -r "$ROOT/requirements-dev.txt"

for project in \
  demand-forecast-service \
  support-ticket-nlp-api \
  ml-retrain-pipeline \
  model-drift-monitor
do
  echo "==> Testing $project"
  (
    cd "$ROOT/projects/$project"
    "$VENV/bin/python" -m pytest -q
  )
done
