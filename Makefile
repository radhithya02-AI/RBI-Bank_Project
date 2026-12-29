# Short commands for everyday work. `make setup` first, then `make dev`.
PYTHON ?= python3.12
BIN := .venv/bin

.PHONY: setup dev start test e2e eval lint build

setup:
	$(PYTHON) -m venv .venv
	$(BIN)/pip install --quiet -r requirements-dev.txt
	cd frontend && npm ci --no-audit --no-fund

# Two servers: the API on port 8000 and the website on http://localhost:5173
dev:
	(cd backend && ../$(BIN)/uvicorn app.api.main:app --reload --port 8000) & (cd frontend && npm run dev); kill %1

# The finished website and the API together, on http://localhost:8000. Run `make build` first
start:
	cd backend && ../$(BIN)/uvicorn app.api.main:app --port 8000

test:
	$(BIN)/pytest -q -n auto

# Browser tests against the built website
e2e: build
	cd frontend && npm run e2e -- --trace off

# 50 cases in offline mode, then the report in docs/EVAL_REPORT.md
eval:
	PYTHONPATH=backend:. $(BIN)/python -m evals.run
	PYTHONPATH=backend:. $(BIN)/python -m evals.report

lint:
	$(BIN)/ruff check .
	$(BIN)/ruff format --check .
	cd frontend && npm run lint

build:
	$(BIN)/python -m compileall -q backend
	cd frontend && npm run build
