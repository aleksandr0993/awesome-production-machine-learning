PYTHON ?= python3.12
VENV ?= .venv
BIN := $(VENV)/bin

.PHONY: venv install test test-forecast test-nlp test-retrain test-drift

venv:
	$(PYTHON) -m venv $(VENV)

install: venv
	$(BIN)/pip install -U pip
	$(BIN)/pip install -r requirements-dev.txt

test: test-forecast test-nlp test-retrain test-drift

test-forecast:
	cd projects/demand-forecast-service && ../../$(BIN)/python -m pytest -q

test-nlp:
	cd projects/support-ticket-nlp-api && ../../$(BIN)/python -m pytest -q

test-retrain:
	cd projects/ml-retrain-pipeline && ../../$(BIN)/python -m pytest -q

test-drift:
	cd projects/model-drift-monitor && ../../$(BIN)/python -m pytest -q
