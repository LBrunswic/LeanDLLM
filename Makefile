# SCMD — every command a stage needs, so nothing important lives only in someone's shell history.
#
# The tier variable is the contract (see conftest.py): a tier that is not selected is DESELECTED, and
# a tier that IS selected but unavailable is a session ERROR rather than a skip.

PY      ?= python3
TIERS   ?= unit,cpu
PYTEST  ?= $(PY) -m pytest

.DEFAULT_GOAL := help
.PHONY: help test test-fast test-lean test-gpu test-all lint fmt doctor \
        report index verify hooks clean sync-node1 bootstrap-node1

help:  ## show this help
	@grep -hE '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) \
	  | awk 'BEGIN{FS=":.*?## "}{printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

# ── tests ────────────────────────────────────────────────────────────────────────────────────────
test: ## run the selected tiers (TIERS=unit,cpu by default)
	SCMD_TIERS=$(TIERS) $(PYTEST) -q

test-fast: ## unit tier only — the pre-commit loop, budgeted at 90 s
	SCMD_TIERS=unit $(PYTEST) -q

test-lean: ## add the Lean tier (needs the pinned REPL at 0cc6026 and a built mathlib)
	SCMD_TIERS=unit,cpu,lean $(PYTEST) -q

test-gpu: ## add the GPU tier (16 GB-safe variants; gpu24 is node1 only)
	SCMD_TIERS=unit,cpu,gpu $(PYTEST) -q

test-all: ## everything including `measure` — the gate run, node1
	SCMD_TIERS=all $(PYTEST) -q

# ── evidence ─────────────────────────────────────────────────────────────────────────────────────
# `report` RUNS the suite; there is no path that writes a report from anything else.
report: ## STAGE=S1 MODULE=M1 — run the suite and emit the stage report
	@test -n "$(STAGE)" || (echo "usage: make report STAGE=S1 MODULE=M1 [TIERS=...]"; exit 2)
	@test -n "$(MODULE)" || (echo "usage: make report STAGE=S1 MODULE=M1 [TIERS=...]"; exit 2)
	$(PY) tools/scoreboard.py emit --stage $(STAGE) --module $(MODULE) --tiers $(TIERS)

index: ## regenerate reports/SCOREBOARD.md
	$(PY) tools/scoreboard.py index

verify: ## re-derive every report and fail on drift (also runs in pre-commit)
	$(PY) tools/scoreboard.py verify reports

# ── environment ──────────────────────────────────────────────────────────────────────────────────
doctor: ## resolved host config, env lock, tier matrix — the first thing a bug report includes
	$(PY) -m scmd.common.doctor

hooks: ## point git at the committed hooks (idempotent; also done by the bootstrap)
	git config core.hooksPath .githooks
	chmod +x .githooks/pre-commit .githooks/commit-msg
	@echo "core.hooksPath = .githooks"

lint: ## ruff, if available. Never required for a stage gate — tests are.
	@command -v ruff >/dev/null 2>&1 && ruff check scmd tools tests conftest.py \
	  || echo "ruff not installed; skipping (lint is advisory, tests are the gate)"

fmt: ## ruff format, if available
	@command -v ruff >/dev/null 2>&1 && ruff format scmd tools tests conftest.py \
	  || echo "ruff not installed; skipping"

# ── node1 ────────────────────────────────────────────────────────────────────────────────────────
sync-node1: ## push main and fast-forward node1's working clone
	git push origin main
	ssh node1 'cd ~/LeanDLLM && git pull --ff-only && git log --oneline -1'

bootstrap-node1: ## one-time: /data layout, venv, pinned REPL, frozen mathlib copy
	bash tools/bootstrap_node1.sh

clean: ## drop caches and raw session logs (never touches reports/ or $$data_root)
	find . -name __pycache__ -type d -prune -exec rm -rf {} + 2>/dev/null || true
	rm -rf .pytest_cache .ruff_cache reports/_raw
