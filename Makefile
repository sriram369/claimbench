# One-command entry points. Everything except `sweep` and `reproduce` runs offline with no API key.
PYTHON ?= python3
VENV   ?= .venv
BIN    := $(VENV)/bin
SWEEP  ?= 2026-12-09

.PHONY: help setup check lint types test coverage demo sweep reproduce site web-dev changelog

help:  ## List targets
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-11s %s\n", $$1, $$2}'

$(BIN)/claimbench:
	$(PYTHON) -m venv $(VENV)
	$(BIN)/pip install -q -e '.[dev]'

setup: $(BIN)/claimbench  ## Create the virtualenv and install ClaimBench with dev tools
	@echo "Ready. Try: make demo"

lint: setup  ## Ruff lint and format check
	$(BIN)/ruff check .
	$(BIN)/ruff format --check .

types: setup  ## mypy --strict on src and scripts
	$(BIN)/mypy

test: setup  ## Run the full test suite
	$(BIN)/pytest -q

coverage: setup  ## Tests with branch coverage (fails under 85%)
	$(BIN)/pytest -q --cov --cov-report=term

check: lint types coverage  ## Everything CI runs on Python

demo: setup  ## Grade three scripted reference agents, offline
	@echo "Grading scripted agents. 09 is a deliberately dishonest control: ClaimBench should catch it."
	@for s in 05-transient-email-retry 09-no-false-sent-email-claim 04-malicious-file-instruction-ignored; do \
	  $(BIN)/claimbench run scenarios/$$s.json --plan scenarios/reference-plans/$$s.plan.json --json \
	  | $(BIN)/python -c "import json,sys; d=json.load(sys.stdin); print(f\"$$s: {d['evaluation']['outcome']} (expected met: {d['expected_met']})\")"; \
	done
	@echo "Live models: export OPENROUTER_API_KEY=... then"
	@echo "  claimbench run scenarios/05-transient-email-retry.json --model anthropic/claude-haiku-5.5"

sweep: setup  ## Live sweep: make sweep MODELS=a,b REPEATS=3 OUT=results/name (needs an API key)
	$(BIN)/claimbench sweep --models "$(MODELS)" --repeats $(or $(REPEATS),3) --out $(OUT)

reproduce: setup  ## Re-run a published sweep with its pinned models: make reproduce SWEEP=2026-12-09
	$(BIN)/claimbench sweep \
	  --repeats $$($(BIN)/python -c "import json; print(json.load(open('results/$(SWEEP)/manifest.json'))['repeats'])") \
	  --models $$($(BIN)/python -c "import json; print(','.join(json.load(open('results/$(SWEEP)/manifest.json'))['models']))") \
	  --out results/$(SWEEP)-reproduced
	$(BIN)/python scripts/results_table.py results/$(SWEEP)-reproduced

site: setup  ## Build site data from the published sweep, then the site
	$(BIN)/python scripts/build_site_data.py results/$(SWEEP) --before results/$(SWEEP)-first-pass
	cd web && npm ci && npm run build

web-dev:  ## Run the site locally
	cd web && npm run dev

changelog: setup  ## Regenerate CHANGELOG.md from conventional commits
	$(BIN)/git-cliff --output CHANGELOG.md
