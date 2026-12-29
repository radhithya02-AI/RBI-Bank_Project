# Short commands for everyday work. `make setup` first, then `make dev`.
PYTHON ?= python3.12
BIN := .venv/bin

.PHONY: setup test lint build

setup:
	$(PYTHON) -m venv .venv
	$(BIN)/pip install --quiet -r requirements-dev.txt

test:
	$(BIN)/pytest -q -n auto

lint:
	$(BIN)/ruff check .
	$(BIN)/ruff format --check .

build:
	$(BIN)/python -m compileall -q backend
