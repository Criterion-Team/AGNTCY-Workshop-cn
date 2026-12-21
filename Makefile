PY ?= python3
VENV ?= .venv
BIN := $(VENV)/bin
MIN_PY := 3.12
LINT_PATHS := shared tools tests agents mcp_servers scripts

.PHONY: install test test-slim contract gate1 acceptance lint up down reset clean venv-check slim-health \
        preflight coffee-fetch coffee-up coffee-down coffee-status coffee-clean

# Every target below runs the venv interpreter, never whatever python3 happens
# to be on PATH, so a developer cannot pass CI locally on the wrong Python.
venv-check:
	@test -x $(BIN)/python || { \
	  echo "no venv at $(VENV). run: make install PY=python$(MIN_PY)" >&2; exit 1; }

install:
	@$(PY) -c 'import sys; raise SystemExit(0 if sys.version_info[:2] >= (3, 12) else 1)' || { \
	  echo "need Python $(MIN_PY) or newer, got $$($(PY) -V 2>&1). run: make install PY=python$(MIN_PY)" >&2; exit 1; }
	$(PY) -m venv $(VENV)
	$(BIN)/pip install -q -e ".[dev]"

test: venv-check
	$(BIN)/python -m pytest -q tests/unit

# Needs `make up` first: drives real SLIM nodes, one process per pair.
test-slim: venv-check
	$(BIN)/python -m pytest -q -m slim tests/integration

slim-health: venv-check
	$(BIN)/python scripts/slim_health.py

preflight: venv-check
	$(BIN)/python scripts/preflight.py $(if $(PAIR),--pair $(PAIR),)

# Lab 1, coffeeAGNTCY at the pinned commit. coffee-down undoes coffee-up;
# coffee-clean undoes coffee-fetch.
coffee-fetch: venv-check
	$(BIN)/python scripts/coffeeagntcy.py fetch

coffee-up: venv-check
	$(BIN)/python scripts/coffeeagntcy.py up

coffee-status: venv-check
	$(BIN)/python scripts/coffeeagntcy.py status

coffee-down: venv-check
	$(BIN)/python scripts/coffeeagntcy.py down

coffee-clean: venv-check
	$(BIN)/python scripts/coffeeagntcy.py clean

contract: venv-check
	$(BIN)/python tools/check_contract.py

gate1: venv-check
	$(BIN)/python tools/check_contract.py --gate1

acceptance: venv-check
	$(BIN)/python -m pytest -q tests/acceptance

lint: venv-check
	$(BIN)/python -m ruff check $(LINT_PATHS)

up:
	docker compose -f platform/compose.yaml --env-file .env up -d

down:
	docker compose -f platform/compose.yaml --env-file .env down

reset:
	./scripts/reset_pair.sh $(PAIR)

# Removes only this project's build artefacts, all under the repo.
clean:
	$(PY) -c "import pathlib,shutil; [shutil.rmtree(p, ignore_errors=True) for p in ['$(VENV)', '.pytest_cache', '.ruff_cache']]; [shutil.rmtree(d, ignore_errors=True) for d in pathlib.Path('.').rglob('__pycache__')]"
