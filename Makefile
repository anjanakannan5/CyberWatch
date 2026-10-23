# ──────────────────────────────────────────────────────────────────────────────
# CyberWatch Makefile
# Compatible with Windows (PowerShell via 'python -m' style) and Unix.
# Run: make <target>
# ──────────────────────────────────────────────────────────────────────────────

PYTHON      := python
PIP         := $(PYTHON) -m pip
PYTEST      := $(PYTHON) -m pytest
SRC         := src
TESTS       := tests

.PHONY: install install-dev setup-dirs run-api run-frontend train-model \
        run-rdd-demo run-sql-demo run-streaming run-producer run-etl \
        test test-unit test-integration lint clean

## ── Environment ──────────────────────────────────────────────────────────────

install:
	$(PIP) install -r requirements.txt
	$(PIP) install -e $(SRC)

install-dev: install
	$(PIP) install -r requirements-dev.txt

setup-dirs:
	$(PYTHON) -c "import os; [os.makedirs(d, exist_ok=True) for d in ['data/CIC-IDS2017','data/archive','data/checkpoints','models','logs','frontend']]"
	@echo "Directories created."

## ── Services ─────────────────────────────────────────────────────────────────

run-api:
	$(PYTHON) -m cyberwatch.api.app

run-frontend:
	cd frontend && npm start

## ── ML Pipeline ──────────────────────────────────────────────────────────────

train-model:
	$(PYTHON) -m cyberwatch.ml.trainer

## ── Spark Demos ──────────────────────────────────────────────────────────────

run-rdd-demo:
	$(PYTHON) -m cyberwatch.processing.rdd_operations

run-sql-demo:
	$(PYTHON) -m cyberwatch.processing.spark_sql_queries

## ── Streaming ────────────────────────────────────────────────────────────────

run-streaming:
	$(PYTHON) -m cyberwatch.kafka.streaming_consumer

run-producer:
	$(PYTHON) -m cyberwatch.kafka.event_producer

## ── ETL / Ingestion ──────────────────────────────────────────────────────────

run-etl:
	$(PYTHON) -m cyberwatch.ingestion.batch_loader

## ── Tests ────────────────────────────────────────────────────────────────────

test:
	$(PYTEST) $(TESTS) --cov=src/cyberwatch --cov-report=term-missing

test-unit:
	$(PYTEST) $(TESTS)/unit -m unit

test-integration:
	$(PYTEST) $(TESTS)/integration -m integration

## ── Code Quality ─────────────────────────────────────────────────────────────

lint:
	$(PYTHON) -m ruff check $(SRC) $(TESTS)

## ── Housekeeping ─────────────────────────────────────────────────────────────

clean:
	$(PYTHON) -c "import shutil, os; [shutil.rmtree(d, ignore_errors=True) for d in ['__pycache__','src/cyberwatch/__pycache__','.pytest_cache','htmlcov','.ruff_cache']]"
	@echo "Clean complete."
