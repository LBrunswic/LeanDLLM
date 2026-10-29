# SCMD — every command a stage needs, so nothing important lives only in someone's shell history.
#
# The tier variable is the contract (see conftest.py): a tier that is not selected is DESELECTED, and
# a tier that IS selected but unavailable is a session ERROR rather than a skip.

PY      ?= python3
TIERS   ?= unit,cpu
PYTEST  ?= $(PY) -m pytest

# THE USER SITE IS OFF FOR EVERYTHING `make` RUNS.
#
# Both hosts run conda environments, and a conda interpreter puts `~/.local/lib/pythonX.Y` AHEAD of
# its own site-packages. node1 still has an ORPHANED `~/.local/lib/python3.13` tree — 2.5 GB of torch
# left behind when a workstation update moved the system python to 3.14 and removed 3.13 — and
# leaving the user site on lets it shadow the env's own torch 2.10.0+cu128. That is the exact
# silent-shadowing failure `constraints.txt` exists to prevent, so it is closed here rather than left
# to whoever remembers to export it. `conda activate scmd` sets it too; this covers the direct
# `PY=~/miniconda3/envs/scmd/bin/python` path as well.
export PYTHONNOUSERSITE = 1

.DEFAULT_GOAL := help
.PHONY: signature-keys signature-tokens signature-ranking signature-modelview \
        signature-match slot-buckets \
        help test test-fast test-lean test-gpu test-all lint fmt doctor s26-measure report-S26 \
        report report-S0b report-S2 report-S3 corpus deps canon index verify hooks clean \
        fixtures-review s8b-measure report-S8b s9-measure report-S9 s10-measure report-S10 \
        s11-measure report-S11 s12-measure report-S12 s13-measure report-S13 serve freeze \
        s14-gate report-S14 s15-measure s15-lean s15-oracle report-S15 \
        s23-measure s23-lean report-S23 s21-measure report-S21 s22-preflight \
        sync-node1 bootstrap-node1 fleet fleet-check fleet-probe \
        cloud-doctor cloud-profiles cloud-ls cloud-reap cloud-push cloud-push-lean \
        s41-measure report-S41 s42-measure report-S42 \
        s43-measure report-S43 s43c-measure report-S43c s43d-measure report-S43d \
        s43e-measure s43e-compliance report-S43e v6-compliance \
        spec-register spec-check certify-contracts contracts-dashboard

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

fixtures-review: ## diff every regenerable fixture; ACCEPT="<why>" to write + log the reason
	$(PY) tools/fixtures.py $(if $(ONLY),--only "$(ONLY)") $(if $(ACCEPT),--accept "$(ACCEPT)")

# ── evidence ─────────────────────────────────────────────────────────────────────────────────────
# `report` RUNS the suite; there is no path that writes a report from anything else.
report: ## STAGE=S1 MODULE=M1 [MEASUREMENTS=path.json] — run the suite and emit the stage report
	@test -n "$(STAGE)" || (echo "usage: make report STAGE=S1 MODULE=M1 [TIERS=...] [MEASUREMENTS=...]"; exit 2)
	@test -n "$(MODULE)" || (echo "usage: make report STAGE=S1 MODULE=M1 [TIERS=...] [MEASUREMENTS=...]"; exit 2)
	$(PY) tools/scoreboard.py emit --stage $(STAGE) --module $(MODULE) --tiers $(TIERS) \
	  $(if $(MEASUREMENTS),--measurements $(MEASUREMENTS)) $(if $(GAPS),--gaps $(GAPS)) \
	  $(if $(PYTEST_ARGS),-- $(PYTEST_ARGS))

# `required_measurements` in gates.toml are produced by a MEASUREMENT command, not by the test suite:
# they take minutes to hours and write outside the repo. Each one gets a target here so the exact
# command that produced a committed figure is recoverable — the inherited measurement scripts had
# hardcoded absolute paths and their numbers are unreproducible today because of it.
corpus: ## S2's four figures: all 8,169 Mathlib files through the REPL. WORKERS=16, resumable
	$(PY) -m scmd.lean.cli extract-corpus -w $(or $(WORKERS),16)

report-S0b: ## re-take node1's environment measurements and emit S0b
	$(PY) tools/measure/s0b_env.py --out $(or $(OUT),/tmp/s0b_env.json)
	$(MAKE) report STAGE=S0b MODULE=M0 TIERS=unit \
	  MEASUREMENTS=$(or $(OUT),/tmp/s0b_env.json)

v5-probe: ## S40's REPL probe: the v4.33.1 binary answers, and imports Mathlib + P2M.Util
	$(PY) tools/measure/v5_toolchain.py \
	  --repl-dir $(or $(REPL),/data/scmd/tools/repl-v4.33.1) \
	  --workspace $(or $(WORKSPACE),/data/scmd/lean/library-v4.33.1/flt) \
	  --out $(or $(OUT),/data/scmd/lean/flt-stage-a/v5_toolchain_probe.json)

# THE MEASUREMENT AND THE REPORT ARE SEPARATE TARGETS, and that is WR-45 rather than tidiness.
# `s40-gate` ends `return 1 if any(m["verdict"] == "fail" ...)`, which is right — a failing row must
# not be scripted past — and make stops a recipe at its first non-zero line. Chaining it into
# `report-S40` would make the report unreachable at exactly the moment there was something to
# report, which is how S8b measured two failing rows and produced no report at all.
# `test_a_report_recipe_only_merges_and_emits` is the structural form of that rule and it caught
# this recipe; the first version chained both the probe and the gate.
s40-measure: ## S40's measurement pass: the REPL probe, then the rows. READ ITS EXIT CODE.
	$(MAKE) v5-probe
	$(PY) -m scmd.report.cli s40-gate \
	  --probe $(or $(OUT),/data/scmd/lean/flt-stage-a/v5_toolchain_probe.json) \
	  --node1-toml-sha $$($(PY) -c "import tomllib;print(tomllib.load(open('config/gates.toml','rb'))['S40']['thresholds']['node1_toml_sha256_16'])") \
	  --verify-exit $$($(PY) tools/scoreboard.py verify reports >/dev/null 2>&1; echo $$?)

report-S40: ## S40's report. Run `make s40-measure` FIRST — this only emits, so a RED can be reported
	$(MAKE) report STAGE=S40 MODULE=M6 TIERS=unit,cpu \
	  MEASUREMENTS=/data/scmd/data/s40_v1/measurements.json

# ── S41 / S42: corpus_v5's audit and extraction rows, each from artifacts, no Lean ──────────────
V5_FLT   ?= /data/scmd/lean/library-v4.33.1/flt
V5_CANON ?= /data/scmd/corpus/v5_p2m_gcp/canon
s41-measure: ## S41's rows from the build's and the extraction's artifacts (node1). READ ITS EXIT CODE.
	$(PY) tools/measure/v5_flt_audit.py --package-root $(V5_FLT) \
	  --records $(V5_CANON)/records.jsonl --deps $(V5_CANON)/deps.jsonl \
	  --out /data/scmd/data/s41_v1/measurements.json

report-S41: ## S41's report. Run `make s41-measure` FIRST — this only emits
	$(MAKE) report STAGE=S41 MODULE=M1 TIERS=unit,cpu,measure \
	  MEASUREMENTS=/data/scmd/data/s41_v1/measurements.json GAPS=reports/gaps/S41.json

s42-measure: ## S42's three producers, then the rows. V5_OLD names mathlib@fabf563a's records for the cross-revision axis.
	$(PY) tools/measure/v5_resolver_control.py --deps $(V5_CANON)/deps.jsonl --package-root $(V5_FLT) \
	  --names /data/scmd/lean/env_names_v1.flt_p2m.tsv --out /data/scmd/data/s42_v1/resolver_control.json
	$(PY) tools/measure/v5_cross_revision.py --new $(V5_CANON)/records.jsonl \
	  --old $(or $(V5_OLD),/data/scmd/corpus/extract_v3/records.jsonl) --out /data/scmd/data/s42_v1/cross_revision.json
	$(PY) -m scmd.report.cli s42-gate --host node1-v5 --deps $(V5_CANON)/deps.jsonl \
	  --resolver /data/scmd/data/s42_v1/resolver_control.json \
	  --cross-revision /data/scmd/data/s42_v1/cross_revision.json \
	  $(if $(V5_SHARD),--shard-measurements $(V5_SHARD)/measurements.json) --arm-k $(or $(ARM_K),64)

report-S42: ## S42's report. Run `make s42-measure` FIRST — this only emits
	$(MAKE) report STAGE=S42 MODULE=M2 TIERS=unit,cpu,measure \
	  MEASUREMENTS=/data/scmd/data/s42_v1/measurements.json

s43-measure: ## S43's rows from the freeze shard's own measurements (node1). READ ITS EXIT CODE.
	@test -n "$(V5_SHARD)" || { echo "set V5_SHARD=/data/scmd/shards/corpus_v5b"; exit 2; }
	$(PY) -m scmd.report.cli s43-gate --host node1-v5 \
	  --shard-measurements $(V5_SHARD)/measurements.json

report-S43: ## S43's report. Run `make s43-measure` FIRST — this only emits
	$(MAKE) report STAGE=S43 MODULE=M2 TIERS=unit,cpu,measure \
	  MEASUREMENTS=/data/scmd/data/s43_v1/measurements.json GAPS=reports/gaps/S43.json

s43c-measure: ## S43c's rows: the v5c shard, its lexer audit and its compliance run (node1). READ ITS EXIT CODE.
	@test -n "$(V5C_SHARD)" || { echo "set V5C_SHARD=/data/scmd/shards/corpus_v5c"; exit 2; }
	$(PY) -m scmd.report.cli s43c-gate --host node1-v5 --shard $(V5C_SHARD) \
	  --audit $(V5C_SHARD)/audit.json --compliance $(V5C_SHARD)/compliance.json

report-S43c: ## S43c's report. Run `make s43c-measure` FIRST — this only emits
	$(MAKE) report STAGE=S43c MODULE=M2 TIERS=unit,cpu,measure \
	  MEASUREMENTS=/data/scmd/data/s43c_v1/measurements.json GAPS=reports/gaps/S43c.json

s43d-measure: ## S43d's rows: audit a released v5d database; with V5D_VIEW, its view, surface probes and Lean gold oracle too (node1). READ ITS EXIT CODE.
	@test -n "$(V5D_RELEASE)" || { echo "set V5D_RELEASE=<scmd-bench release dir of corpus_v5d>"; exit 2; }
	$(PY) tools/corpus/v5d_db_audit.py $(V5D_RELEASE) /data/scmd/data/s43d_v1/db_audit.json
	@if [ -n "$(V5D_VIEW)" ]; then \
	  test -n "$(SCMD_BENCH)" -a -n "$(V5D_SPEC)" -a -n "$(V5D_TOKENIZER)" || { echo "set SCMD_BENCH=<the scmd-bench checkout that built V5D_RELEASE> V5D_SPEC=<its corpora/v5d.toml> V5D_TOKENIZER=<the view's tokenizer key>"; exit 2; }; \
	  $(PY) -m scmd.data.view.probes $(V5D_VIEW) $(V5D_TOKENIZER) $(V5D_VIEW)/surface_probes.json || exit 2; \
	  $(PY) -m scmd.data.view.cli oracle --view $(V5D_VIEW) --database $(V5D_RELEASE) \
	    --scmd-bench $(SCMD_BENCH) --spec $(V5D_SPEC) --out $(V5D_VIEW)/oracle.json || exit 2; \
	  $(PY) -m scmd.report.cli s43d-gate --host node1-v5 --db-audit /data/scmd/data/s43d_v1/db_audit.json \
	    --view-audit $(V5D_VIEW)/view_audit.json --surface-probes $(V5D_VIEW)/surface_probes.json \
	    --oracle $(V5D_VIEW)/oracle.json; \
	else \
	  $(PY) -m scmd.report.cli s43d-gate --host node1-v5 --db-audit /data/scmd/data/s43d_v1/db_audit.json; \
	fi

report-S43d: ## S43d's report. Run `make s43d-measure` FIRST — this only emits
	$(MAKE) report STAGE=S43d MODULE=M2 TIERS=unit,cpu,lean,measure \
	  MEASUREMENTS=/data/scmd/data/s43d_v1/measurements.json

# ── S43e: corpus v5e — the view of the Phase B database (build 5), and cst2k ─────────────────────
V5E_VIEW      ?= /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3
V5E_VIEW_SPEC ?= config/views/v5e-mathlibonly-b5-cst2k-encode.toml
V5E_CST2K     ?= /data/scmd/tok/cst2k_v2/measure/measurements.json
s43e-measure: ## S43e's rows from the view's audit, probes and kernel-mode oracle and cst2k's measure (node1). READ ITS EXIT CODE.
	$(PY) -m scmd.report.cli s43e-gate --host node1-v5 --view-spec $(V5E_VIEW_SPEC) \
	  --audit $(V5E_VIEW)/audit.json --probes $(V5E_VIEW)/probes.json --oracle $(V5E_VIEW)/oracle.json \
	  --cst2k $(V5E_CST2K) --out /data/scmd/data/s43e_v1

# The compliance suite's v5e subject (tests/compliance/): the frozen subset (77ce3837) as the training
# view serves it and as its Phase B release stores it, the v5 mathlib name table, and scmd-bench-v2's
# kernel-term report for the same subset and mathlib (db584cd6). `make s43e-compliance` builds the two
# bundles; report-S43e exports the four paths, so the suite runs on the data the pilot trains on.
V5E_COMPLIANCE ?= /data/scmd/compliance/v5e-545a1e67
s43e-compliance: ## S43e's compliance subject: the subset as the v5e view and its release hold it (node1)
	$(PY) tools/corpus/compliance_bundle.py --view $(V5E_VIEW) --database /data/scmd/scratch/v5e/ml/release-b5 \
	  --subset tests/fixtures/compliance_subset.json --ambient /data/scmd/compliance/declared_ambient_none.json \
	  --out $(V5E_COMPLIANCE)/view_bundle.json
	$(PY) tools/corpus/compliance_bundle.py --database /data/scmd/scratch/v5e/ml/release-b5 \
	  --subset tests/fixtures/compliance_subset.json --out $(V5E_COMPLIANCE)/database_bundle.json

# The compliance suite's v6 subject: the same frozen subset (77ce3837) as the v6 encode view serves it
# (corpus_v6_ml_view, cst2k_v6) and as its release stores it, with the ambient constants that
# release's MANIFEST declares (`boundary.ambient_constants`). The v6 pin has no Lean-dumped name table
# and no kernel-term report yet, so this builds the two bundles only: tests/compliance reads them with
# SCMD_COMPLIANCE_NAMES / SCMD_COMPLIANCE_TERMS at the v6 pin (WP-M V01-g01).
V6_VIEW       ?= /data/scmd/shards/corpus_v6_ml_view
V6_RELEASE    ?= /data/scmd-bench/releases/v6a-59a84fd0825ec6e1
V6_COMPLIANCE ?= /data/scmd/compliance/v6a-9ba56a78
v6-compliance: ## the compliance subject: the subset as the v6 view and its release hold it (node1)
	mkdir -p $(V6_COMPLIANCE)
	$(PY) -c "import json, sys; m = json.load(open(sys.argv[1])); \
	  json.dump(sorted(m['boundary']['ambient_constants']), open(sys.argv[2], 'w'))" \
	  $(V6_RELEASE)/MANIFEST.json $(V6_COMPLIANCE)/declared_ambient.json
	$(PY) tools/corpus/compliance_bundle.py --view $(V6_VIEW) --database $(V6_RELEASE) \
	  --subset tests/fixtures/compliance_subset.json --ambient $(V6_COMPLIANCE)/declared_ambient.json \
	  --out $(V6_COMPLIANCE)/view_bundle.json
	$(PY) tools/corpus/compliance_bundle.py --database $(V6_RELEASE) \
	  --subset tests/fixtures/compliance_subset.json --out $(V6_COMPLIANCE)/database_bundle.json

report-S43e: export SCMD_COMPLIANCE_BUNDLE := $(V5E_COMPLIANCE)/view_bundle.json
report-S43e: export SCMD_COMPLIANCE_DATABASE_BUNDLE := $(V5E_COMPLIANCE)/database_bundle.json
report-S43e: export SCMD_COMPLIANCE_NAMES := /data/scmd/lean/env_names_v5_mathlib.tsv
report-S43e: export SCMD_COMPLIANCE_TERMS := /data/scmd-bench/reports/mathlib-compliance-77ce3837.terms.json
# Two tests are EXCLUDED from [S43e]'s session, each by name, and the exclusion is recorded in the
# report's pytest argv:
#  - test_view_oracle.py's v5d mini-release test is [S43d]'s instrument (the v5d view of scmd-bench's
#    scmdb/4 mini release, `scmd.lean.v5d_oracle`); [S43e]'s gold oracle is the v5e kernel-mode one
#    (`scmd/data/view/oracle2.py`, `v5e.gold_oracle_whole_view_frac`). It has no role in this stage.
#  - test_int_lean_verify.py (the v4.31 REPL verifier's integration tests): its SessionCycler tests ran
#    for over an hour with the REPL idle in two full sessions on a loaded node1; GAP-M1-018.
report-S43e: ## S43e's report. Run `make s43e-measure` and `make s43e-compliance` FIRST — this only emits
	$(MAKE) report STAGE=S43e MODULE=M2 TIERS=unit,cpu,lean,measure \
	  MEASUREMENTS=/data/scmd/data/s43e_v1/measurements.json GAPS=reports/gaps/S43e.json \
	  PYTEST_ARGS="-p no:cacheprovider --ignore=tests/integration/test_int_lean_verify.py --deselect tests/unit/test_view_oracle.py::test_the_oracle_on_scmd_bench_s_mini_release"

report-S2: ## the full S2 evidence chain: corpus measurement, then the suite, then the report
	$(MAKE) corpus
	$(MAKE) report STAGE=S2 MODULE=M1 TIERS=unit,cpu,lean \
	  MEASUREMENTS=$$($(PY) -m scmd.lean.cli corpus-path extract --file measurements.json)

deps: ## S3's corpus figures: every proof's source-level premises. WORKERS=16, resumable
	$(PY) -m scmd.lean.cli resolve-deps -w $(or $(WORKERS),16)

# node1 only, and not part of `report-S3`: the join that picks its targets reads S2's
# `extract_v2/records.jsonl`, which is GB-scale and lives only where the extraction ran. What
# travels to the laptop is the OUTPUT — `canon_v1/{canon.jsonl,measurements.json}` — and that is
# what `report-S3` merges, exactly as it merges the deps pass's.
canon: ## S3's corpus canonicalisation run: every whole-proof automation call. WORKERS=16, resumable
	$(PY) -m scmd.lean.cli canon-corpus -w $(or $(WORKERS),16) --progress-every 300

report-S3: ## S3's evidence chain: the corpus passes' measurements, the fixture pass, suite, report
	$(MAKE) deps
	$(PY) -m scmd.lean.cli s3-measure --out /tmp/s3_fixtures.json --detail /tmp/s3_oracle.json
	$(PY) -m scmd.lean.cli merge-measurements /tmp/s3_fixtures.json \
	  $$($(PY) -m scmd.lean.cli corpus-path deps --file measurements.json) \
	  $$($(PY) -m scmd.lean.cli corpus-path canon --file measurements.json) --out /tmp/s3_all.json
	$(MAKE) report STAGE=S3 MODULE=M1 TIERS=unit,cpu,lean MEASUREMENTS=/tmp/s3_all.json

tok-train: ## S4: retrain ms32k + ms16k on the seed-0 split. ~90 s to encode, ~15 s each
	$(PY) -m scmd.tok.cli train

tok-holdout: ## S4's §4 figures: 4.809 / 4.238 / 3.941 on the 408-file holdout. No Lean needed
	$(PY) -m scmd.tok.cli verify --holdout

# node1 only, and not part of `report-S4`: it reads S2's `records.jsonl`, which is 707 MB and lives
# only where the extraction ran. What travels is the OUTPUT, and that is what `report-S4` merges —
# the same arrangement `canon` has. It runs with `--pure` there because node1's torch interpreter
# has no `tokenizers`, which is the point of having a second implementation at all.
tok-roundtrip: ## S4: all 393,857 statements and proofs, byte-exact. ~40 s at --pure
	$(PY) -m scmd.tok.cli --pure roundtrip-corpus

# `GAPS=` carries the gap LEDGER, and it is committed rather than assembled at the prompt. S1 closed
# GAP-M1-001 by dropping it from a /tmp file nobody kept, so the closure exists only as an absence;
# a file under `reports/gaps/` makes "this stage closed that" a diff. Only the gaps a stage actually
# touched belong in its ledger — S4 closes GAP-TOK-001 and invalidates GAP-F2-001's figure by
# retraining the artifact it was measured on, and it restates nothing else.
report-S4: ## S4's evidence chain: the holdout figures, both passes' measurements, suite, report
	$(MAKE) tok-holdout
	$(PY) -m scmd.lean.cli merge-measurements \
	  $$($(PY) -m scmd.tok.cli tok-path holdout --file measurements.json) \
	  $$($(PY) -m scmd.tok.cli tok-path roundtrip --file measurements.json) --out /tmp/s4_all.json
	$(MAKE) report STAGE=S4 MODULE=M4 TIERS=unit,cpu,measure MEASUREMENTS=/tmp/s4_all.json \
	  GAPS=reports/gaps/S4.json

# node1 only, same reason as `tok-roundtrip`: it joins S2's `records.jsonl` to S3's `deps.jsonl`.
tok-align: ## S5: span alignment, gold-label rendering and the Ly tail over every parsed block
	$(PY) -m scmd.tok.cli --pure align-corpus

tok-repl: ## S5: the 200 gold proofs through the tokenizer, against a live REPL. ~14 min
	$(PY) -m scmd.tok.cli s5-measure

report-S5: ## S5's evidence chain: the REPL pass, both corpus passes' measurements, suite, report
	$(MAKE) tok-repl
	$(PY) -m scmd.lean.cli merge-measurements \
	  $$($(PY) -m scmd.tok.cli tok-path align --file measurements.json) \
	  $$($(PY) -m scmd.tok.cli tok-path repl --file measurements.json) --out /tmp/s5_all.json
	$(MAKE) report STAGE=S5 MODULE=M4 TIERS=unit,cpu,lean,measure MEASUREMENTS=/tmp/s5_all.json \
	  GAPS=reports/gaps/S5.json

# Needs Lean, and that is all — one session, ~8 s including `import Mathlib`. Not a stage and not
# gated: it re-derives the evidence behind `references/lean/`. A DIFF here is a fact about Lean
# having changed, which is why `--force` is required to record one.
lean-probes: ## references/lean/: re-run every probe and record the replies
	$(PY) -m scmd.lean.cli probes --write

lean-probes-force: ## as above, accepting a changed reply (the toolchain or a probe moved)
	$(PY) -m scmd.lean.cli probes --write --force

# ── module contracts: spec/SCMDContracts.lean, doc/module-contracts.md ───────────────────────────
spec-register: ## regenerate doc/module-contracts-register.md from spec/SCMDContracts.lean's tags
	$(PY) tools/spec_contracts.py --write

spec-check: ## the contracts' drift guard (unit) and the spec's elaboration + axiom audit (lean, via M1)
	SCMD_TIERS=unit,lean $(PY) -m pytest -q tests/unit/test_spec_contracts.py \
	  tests/integration/test_int_lean_spec_contracts.py

# The dashboard's record is committed evidence, like a stage report: re-certify from the host that
# runs the tiers, and commit from that host. `CERT_TIERS` defaults to what one node1 session has.
CERT_TIERS ?= unit,cpu,lean
certify-contracts: ## run every test the contracts cite + the Lean audit; write reports/contracts/certification.json and the dashboard
	$(PY) tools/contracts_dashboard.py certify --tiers $(CERT_TIERS)

contracts-dashboard: ## re-render doc/module-contracts.html from the spec, the doc and the last certification
	$(PY) tools/contracts_dashboard.py render

# Needs NOTHING — no GPU, no Lean, no `$data_root`. `references/train/`'s probes are LAYER 1: they
# recompute a statistic from a frozen, sha256-digested input, so they run in seconds on any host.
# That is the whole reason the fourth KB is affordable at all; the expensive evidence was already
# paid for by the runs, and these only re-derive from it. A DIFF here is a fact about an ARTIFACT
# having been re-measured, which is why `--force` is required to record one.
train-probes: ## references/train/: recompute every derived probe and record it
	$(PY) tools/measure/train_probes.py --write

train-probes-force: ## as above, accepting a changed observation (an input artifact moved)
	$(PY) tools/measure/train_probes.py --write --force

index: ## regenerate reports/SCOREBOARD.md
	$(PY) tools/scoreboard.py index

verify: ## re-derive every report and fail on drift (also runs in pre-commit)
	$(PY) tools/scoreboard.py verify reports

# ── the fleet ────────────────────────────────────────────────────────────────────────────────────
# `doc/fleet.md` is the inventory. `config/fleet.toml` is what the code reads.
fleet: ## the fleet as the dispatcher sees it — one line per card, with its exact launch prefix
	$(PY) -m scmd.bench.fleet show

fleet-check: ## config/hosts/*.toml against config/fleet.toml. Non-zero on any disagreement
	$(PY) -m scmd.bench.fleet check

# NOT in `test`, and not a gate: it needs the network and other people's machines. Run it when
# `fleet-check` is green and a placement still behaves as though it landed somewhere else.
fleet-probe: ## ssh each machine and compare declared hardware against measured. Allocates no GPU
	$(PY) -m scmd.bench.fleet probe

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
# ── GCP compute offload ──────────────────────────────────────────────────────────────────────────
# The SDK is an unpacked tarball in $$HOME and is NOT on node1's non-interactive PATH — the same
# trap as elan/lake, and for the same reason it is prepended here rather than left to whoever
# remembers. `doc/gcloud-ops.md` is the companion; read "The GPU blocker" before planning a GPU run.
CLOUD = PATH=$$HOME/google-cloud-sdk/bin:$$PATH $(PY) -m scmd.cloud.cli

cloud-doctor: ## GCP: auth, LIVE quota, pending quota requests, instances, budget
	$(CLOUD) doctor

cloud-profiles: ## GCP: the committed machine shapes, hourly rate, whole-credit runtime
	$(CLOUD) profiles

cloud-ls: ## GCP: what is running right now and roughly what it has cost
	$(CLOUD) ls

cloud-reap: ## GCP: delete every instance past its TTL and every halted one. Safe on a timer
	$(CLOUD) reap

cloud-push: ## GCP: stage the tracked tree (~10 MB) — re-run after every change a VM must see
	$(CLOUD) push-repo

cloud-push-lean: ## GCP: stage the frozen mathlib + pinned REPL (~8 GB). Once, from node1
	$(CLOUD) push-lean

sync-node1: ## push main and fast-forward node1's working clone
	git push origin main
	ssh node1 'cd ~/LeanDLLM && git pull --ff-only && git log --oneline -1'

bootstrap-node1: ## one-time: /data layout, venv, pinned REPL, frozen mathlib copy
	bash tools/bootstrap_node1.sh

clean: ## drop caches and raw session logs (never touches reports/ or $$data_root)
	find . -name __pycache__ -type d -prune -exec rm -rf {} + 2>/dev/null || true
	rm -rf .pytest_cache .ruff_cache reports/_raw

# node1 only, same reason as the other corpus passes: they read S2's `records.jsonl`.
f2-gate: ## S6: premise.under_lp_frac — GAP-F2-001's gate over the real premise universe
	$(PY) -m scmd.data.cli --pure f2-gate

shards: ## S6's once-only build: records + deps -> shards, splits, and every S6 gate
	$(PY) -m scmd.data.cli --pure build $(if $(OUT),--out $(OUT))

# ── GAP-RUNS-016: the per-tier re-encode ───────────────────────────────────────
# The MAIN tier pairs with ms32k (§8.1) and no ms32k shard ever existed — `--which` defaults to
# the pilot's ms16k and `make shards` without OUT= writes corpus_v2 IN PLACE. This target is the
# maintainer's 2026-08-16 decision executed: an explicit sibling, corpus_v2 never written to
# (its manifest sha is pinned by S8b's report and every v2 checkpoint). First built 2026-08-16:
# 193,249 examples, corpus_id 37a4dffa1fb8eb4e, S6-suite green.
shards-v2-ms32k: ## GAP-RUNS-016: the main tier's ms32k sibling of corpus_v2. node1, ~10 min
	$(PY) -m scmd.data.cli --pure build --which ms32k \
	  --out $$($(PY) -m scmd.data.cli data-path shards_v2_ms32k)

shards-v2-ms16ks: ## S30: the two signature-channel siblings of corpus_v2 (tele + d8). node1, ~20 min
	$(PY) -m scmd.data.cli --pure build --which ms16ks --sig tele \
	  --out $$($(PY) -m scmd.data.cli data-path shards_v2_ms16ks_tele)
	$(PY) -m scmd.data.cli --pure build --which ms16ks --sig d8 \
	  --out $$($(PY) -m scmd.data.cli data-path shards_v2_ms16ks_d8)

# ── S21 / P10: the corpus_v3 freeze ────────────────────────────────────────────
# WHY THESE PATHS ARE VARIABLES AND NOT `data-path` LOOKUPS. corpus_v3's inputs live in a tree the
# path registry does not know: `corpus-path extract` still answers `extract_v2` and `data-path
# shards` still answers `corpus_v2`, because those keys name the corpus that is FROZEN and moving
# them would re-point every committed S6/S8b figure at a different artifact. The v3 sweep was run
# with explicit `--out`s for that reason. So the paths are named once, here, overridable, which is
# the same bargain the rest of this file makes: the point is that the command that produced a
# committed figure is recoverable, not that no path is ever written down.
V3_CORPUS ?= /data/scmd/corpus/v3d
V3_SHARD  ?= /data/scmd/shards/corpus_v3
V3_HOST   ?= node1

# `--out` IS MANDATORY AND ITS OMISSION IS DESTRUCTIVE: without it `build` resolves to
# `$$data_root/shards/corpus_v2` and every write is an unconditional `write_text`. There is no
# overwrite guard.
s21-measure: ## S21's two measurement passes: the corpus_v3 freeze build, then f2. node1, ~2.5 h
	$(PY) -m scmd.data.cli --host $(V3_HOST) build \
	  --records   $(V3_CORPUS)/extract/records.jsonl \
	  --deps      $(V3_CORPUS)/deps/deps.jsonl \
	  --hypo-bank $(V3_CORPUS)/hypo/hypo.jsonl \
	  --names-dir $(V3_CORPUS)/names \
	  --out       $(V3_SHARD)
	$(PY) -m scmd.data.cli --host $(V3_HOST) f2-gate \
	  --records $(V3_CORPUS)/extract/records.jsonl \
	  --deps    $(V3_CORPUS)/deps/deps.jsonl \
	  --bank    $(V3_CORPUS)/hypo \
	  --out     $(V3_CORPUS)/f2

# 12 of `[S21]`'s 13 required rows come from the build and the 13th — `premise.under_lp_frac` —
# from f2, and `--measurements` takes ONE file, which is why the merge is not optional.
report-S21: ## S21's evidence chain: the suite and the report. Run `make s21-measure` first (node1)
	$(PY) -m scmd.lean.cli merge-measurements \
	  $(V3_CORPUS)/f2/measurements.json \
	  $(V3_SHARD)/measurements.json --out /tmp/s21_all.json
	$(MAKE) report STAGE=S21 MODULE=M2 TIERS=unit,cpu,lean,measure \
	  MEASUREMENTS=/tmp/s21_all.json GAPS=reports/gaps/S21.json

# ── S22 ────────────────────────────────────────────────────────────────────────
# THE PREFLIGHT IS NOT OPTIONAL AND COSTS A SECOND. `[S22].ambient_version_required = 2` was
# pre-registered and read by no code until S21f (GAP-RUNS-018) — the row whose whole job is to stop
# a multi-day GPU run from training on the wrong corpus. It refuses corpus_v2 (ambient version 1)
# and refuses an UNREGISTERED shard, which is not hypothetical: `corpus_v3_probe_v2bank` sits beside
# the frozen shard, same builder and same boundary, superseded.
s22-preflight: ## [S22]: refuse the pilot unless shards/corpus_v3 is the frozen, ambient-2 corpus
	$(PY) -m scmd.train.cli --host $(V3_HOST) corpus-preflight --stage S22 --shard corpus_v3

# ── S32 · corpus_v4 ────────────────────────────────────────────────────────────
# THE SAME BARGAIN THE V3_* BLOCK MAKES: the paths are named once, here, overridable, because the
# point is that the command which produced a committed figure is recoverable — not that no path is
# ever written down. corpus_v4 re-runs the `deps` phase ONLY; `v3d/extract` and `v3d/names` are its
# inputs unchanged, which is why `V4_EXTRACT` points into the v3 tree and is not a typo.
V4_DEPS    ?= /data/scmd/corpus/deps_v4
V4_EXTRACT ?= /data/scmd/corpus/v3d/extract
V4_SHARD   ?= /data/scmd/shards/corpus_v4
V4_TOK     ?= ms16kv4
V4_HOST    ?= node1
#: The 14 sources `config/sources/v4-exclusions.json` names. Spelled here because `--skip` takes
#: names, and derived from the ledger by `make v4-skip` so the two cannot drift silently.
V4_SKIP    ?= $(shell $(PY) -c "from scmd.common.paths import source_exclusions; print(' '.join(sorted(source_exclusions(corpus='v4'))))")

v4-skip: ## print the sources the v4 ledger excludes, as `--skip` takes them
	@echo $(V4_SKIP)

# ~13-17 h at 8 workers. EIGHT, not 16: a REPL worker that RETAINS every environment it elaborates
# is not the corpus pool `recommend_workers` measures, and 16 of them killed a worker at 8.3 GB.
v4-deps: ## S32 step 1: deps_v4 — resolve-deps over the elaborator population. node1, ~13-17 h
	$(PY) tools/corpus/sweep_sources.py --out $(V4_DEPS) --host $(V4_HOST) \
	  --phase deps --population elaborator -w 8 --skip $(V4_SKIP)

# The control decides whether the pass above is interpretable at all, so it runs BEFORE the screen
# and before the build — not as a post-hoc reassurance.
v4-control: ## S32 step 2: the narrow pass ⊆ the widened one, identity on the intersection
	$(PY) tools/corpus/deps_population_control.py \
	  --old /data/scmd/corpus/v3d/deps/deps.jsonl --new $(V4_DEPS)/deps/deps.jsonl \
	  --records $(V4_EXTRACT)/records.jsonl --out $(V4_DEPS)/control.json

v4-screen: ## S32 step 3: the gold oracle over the REPAIRED rows; emits the drop list. ~1.5 h at 8
	$(PY) tools/corpus/gold_screen.py --old /data/scmd/corpus/v3d/deps/deps.jsonl \
	  --new $(V4_DEPS)/deps/deps.jsonl --records $(V4_EXTRACT)/records.jsonl \
	  --shards 8 --host $(V4_HOST) --names-dir /data/scmd/corpus/v3d/names \
	  --out $(V4_DEPS)/screen

# `--out` IS MANDATORY AND ITS OMISSION IS DESTRUCTIVE: without it `build` resolves to
# `$$data_root/shards/corpus_v2` and every write is an unconditional `write_text`. There is no
# overwrite guard. The same warning the V3 block carries, for the same reason.
#
# `--which $(V4_TOK)` and `--which` on f2 are not optional either: `premise.under_lp_frac` counts
# TOKENS, so measuring it under ms16k while the shard is built with ms16kv4 arbitrates `[S8b]`'s
# ladder on a budget the corpus does not have.
v4-build: ## S32 step 6: build shards/corpus_v4 under the screens, then f2. node1, ~1 h
	$(PY) -m scmd.data.cli --host $(V4_HOST) build \
	  --records   $(V4_EXTRACT)/records.jsonl \
	  --deps      $(V4_DEPS)/deps/deps.jsonl \
	  --names-dir /data/scmd/corpus/v3d/names \
	  --which     $(V4_TOK) --refuse-unk \
	  --drop-list $(V4_DEPS)/screen/drop_list.json \
	  --out       $(V4_SHARD)
	$(PY) -m scmd.data.cli --host $(V4_HOST) f2-gate \
	  --records $(V4_EXTRACT)/records.jsonl --deps $(V4_DEPS)/deps/deps.jsonl \
	  --which $(V4_TOK) --out $(V4_DEPS)/f2

# NO `GAPS=` YET, AND THAT IS DELIBERATE RATHER THAN AN OMISSION. `cmd_emit` defaults `gaps` to
# `[]` and only refuses when a COMMITTED ledger differs from what was passed — so with no
# `reports/gaps/S32.json` this target works, and passing the flag would make it crash on a missing
# file. Creating an empty ledger instead would make S32 a fourth ORPHAN_LEDGER and turn a pinned
# test red for a stage that has filed no gaps: "a new one means a stage started filing gaps", and
# S32 has not. When it files its first, the ledger and this flag land in the SAME commit, which is
# the ledger-first discipline `test_the_committed_report_carries_the_gap_ledger_it_was_emitted_from`
# enforces anyway.
report-S32: ## S32's evidence chain: merge the two measurement files, run the suite, render
	$(PY) -m scmd.lean.cli merge-measurements \
	  $(V4_DEPS)/f2/measurements.json $(V4_SHARD)/measurements.json --out /tmp/s32_all.json
	$(MAKE) report STAGE=S32 MODULE=M2 TIERS=unit,cpu,lean,measure \
	  MEASUREMENTS=/tmp/s32_all.json

# ── S25 ────────────────────────────────────────────────────────────────────────
# corpus_v2s: the v2 inputs through the S25 builder — five legacy arrays byte-identical
# ([S25].v2_array_identity is the gate), the sixth carrying tactic spans. node1, ~25 min.
# corpus_v2 itself is NEVER written to; the paths come from `data-path`, never spelled (WR-21).
corpus-v2s: ## [S25]: rebuild the v2 inputs with spans into $data_root/shards/corpus_v2s
	$(PY) -m scmd.data.cli --pure build --out $$($(PY) -m scmd.data.cli data-path shards_v2s)

spans-audit: ## [S25]: bytes, the v2 identity, the seeded re-derivation, and the mask rows
	$(PY) -m scmd.data.cli --pure spans-audit \
	  --shard $$($(PY) -m scmd.data.cli data-path shards_v2s) \
	  --against $$($(PY) -m scmd.data.cli data-path shards --file manifest.json)

report-S25: ## S25's evidence chain: the audit rows (+ the smoke rows when taken), suite, report
	$(MAKE) report STAGE=S25 MODULE=M2 TIERS=unit,cpu,measure,gpu24 \
	  MEASUREMENTS=$(or $(MEASUREMENTS),$$($(PY) -m scmd.data.cli data-path s25 --file measurements.json)) \
	  GAPS=reports/gaps/S25.json

report-S6: ## S6's evidence chain: both passes' measurements, the suite, the report
	$(PY) -m scmd.lean.cli merge-measurements \
	  $$($(PY) -m scmd.data.cli data-path f2 --file measurements.json) \
	  $$($(PY) -m scmd.data.cli data-path shards --file measurements.json) --out /tmp/s6_all.json
	$(MAKE) report STAGE=S6 MODULE=M2 TIERS=unit,cpu,measure MEASUREMENTS=/tmp/s6_all.json \
	  GAPS=reports/gaps/S6.json

# ── S7 ───────────────────────────────────────────────────────────────────────────────────────────
# Both read S2's `records.jsonl` and S3's `deps.jsonl`. `bm25` spawns no Lean; `nearmiss` is the one
# M2 pass that must, because "not provably equal to the original" is a question only an elaborator
# answers.
bm25: ## S7: the k1/b sweep, the gold-vs-hard gap, and the exclusion gate. ~10 min, CPU
	$(PY) -m scmd.data.cli bm25

nearmiss: ## S7: the three-sidedly verified near-miss bank. WORKERS=12, resumable, hours
	$(PY) -m scmd.data.cli nearmiss -w $(or $(WORKERS),12)

report-S7: ## S7's evidence chain: both passes' measurements, the suite, the report
	$(PY) -m scmd.lean.cli merge-measurements \
	  $$($(PY) -m scmd.data.cli data-path bm25 --file measurements.json) \
	  $$($(PY) -m scmd.data.cli data-path nearmiss --file measurements.json) --out /tmp/s7_all.json
	$(MAKE) report STAGE=S7 MODULE=M2 TIERS=unit,cpu,lean,measure MEASUREMENTS=/tmp/s7_all.json \
	  GAPS=reports/gaps/S7.json

# ── S8 ───────────────────────────────────────────────────────────────────────────────────────────
# Reads the shard, the premise universe and S7's near-miss bank. No Lean: every question is about
# where a slot lands and how fast the loop runs. The uniformity gates need the FULL corpus — at
# 4,000 examples the per-slot counts at K=64 are Poisson noise and `slot_obs_over_exp_maxdev`
# measures the sample rather than the sampler.
assemble: ## S8: slot uniformity, the K draw, dataloader throughput. ~2 h at full corpus, CPU
	$(PY) -m scmd.data.cli --pure assemble --stage $(or $(STAGE),S8) \
	  --examples $(or $(EXAMPLES),160654) -w $(or $(WORKERS),6)

# ── S14 ──────────────────────────────────────────────────────────────────────────────────────────
# The one stage whose figures are host-independent: no $data_root, no Lean, no GPU. Exhaustive
# enumeration to n = 12 and six hand-derived decoding orders.
s14-gate: ## S14: the estimator against brute force, AFP/tau against the committed orders
	$(PY) -m scmd.eval.cli s14-gate

# A MEASUREMENT PASS NEVER RUNS INSIDE A `report-*` RECIPE — WR-45, and it cost S8b its report.
# Every pass ends `return 1 if any(m["verdict"] == "fail" for m in ms) else 0`, which is correct:
# a failing row must not be scripted past. But make stops the recipe at the first non-zero line, so
# a pass INSIDE the report chain makes the report unreachable exactly when there is something to
# report — the RED that `status`-is-computed exists to commit. `report-S6`, `report-S7` and
# `report-S8` were always built the other way round, starting from a `measurements.json` a separate
# target already wrote, which is the only reason S7 could commit RED. The two recipes that were not
# now are: run `make s8b-measure` / `make s14-gate` first, read the verdicts, then emit.
report-S14: ## S14's evidence chain: the suite and the report. Run `make s14-gate` first
	$(MAKE) report STAGE=S14 MODULE=M7 TIERS=unit,cpu \
	  MEASUREMENTS=$$($(PY) -m scmd.eval.cli data-path --file measurements.json)

# ── S9 ───────────────────────────────────────────────────────────────────────────────────────────
# Two of S9's ten rows are `gpu24` and cannot be taken anywhere but node1: `conftest.py` fails the
# session under 23 GB of VRAM rather than skipping, so a throughput or peak-VRAM claim cannot be
# made from the laptop's 16 GB card by accident. The other eight are CPU arithmetic and run on both.
# THE TWO `[perf]` FLAGS ARE PASSED HERE, AND THEIR ABSENCE WAS WR-63. The 2026-08-04 re-pin moved
# `[S9]`'s four throughput/VRAM rows to the ADOPTED STACK, which is what `configs/{pilot40m,
# main150m}.toml` run — but this recipe passed nothing and both flags are `store_true`, so the
# published re-derivation timed the unoptimised path and returned ~341.9 ms against a committed
# 226.05. A measurement whose own recipe does not reproduce it is not re-derivable, whatever the
# report says. `PERF=` overrides for probing the other path: `make s9-measure PERF=`.
PERF ?= --compile-model --flex-cross-attention

s9-measure: ## S9: invariance, params, R9 init, and (node1) ms/step + peak VRAM. Adopted stack; PERF= for the bare path
	$(PY) -m scmd.model.cli s9-gate $(PERF)

report-S9: ## S9's evidence chain: the suite and the report. Run `make s9-measure` first
	$(MAKE) report STAGE=S9 MODULE=M3 TIERS=unit,cpu,gpu,gpu24 \
	  MEASUREMENTS=$$($(PY) -m scmd.model.cli data-path --file measurements.json) \
	  GAPS=reports/gaps/S9.json

# ── S10 ──────────────────────────────────────────────────────────────────────────────────────────
# Four rows, all CPU: an equation each. The 1e5-sample Monte Carlo dominates the runtime (~3 min).
s10-measure: ## S10: the NELBO identity, tactic atomicity, overfit-one-batch, repair locality
	$(PY) -m scmd.model.cli s10-gate

report-S10: ## S10's evidence chain: the suite and the report. Run `make s10-measure` first
	$(MAKE) report STAGE=S10 MODULE=M3 TIERS=unit,cpu,gpu,lean \
	  MEASUREMENTS=$$($(PY) -m scmd.model.cli data-path --stage S10 --file measurements.json) \
	  GAPS=reports/gaps/S9.json

# ── S11 ──────────────────────────────────────────────────────────────────────────────────────────
# `resume_bitwise` spawns three interpreters, so this is minutes rather than seconds and belongs
# outside the report chain like every other measurement pass (WR-45).
s11-measure: ## S11: grad-accum at unequal counts, EMA against the closed form, bitwise resume
	$(PY) -m scmd.train.cli s11-gate

report-S11: ## S11's evidence chain: the suite and the report. Run `make s11-measure` first
	$(MAKE) report STAGE=S11 MODULE=M5 TIERS=unit,cpu,gpu,gpu24 \
	  MEASUREMENTS=$$($(PY) -m scmd.train.cli data-path --file measurements.json) \
	  GAPS=reports/gaps/S11.json

# ── S15 ──────────────────────────────────────────────────────────────────────────────────────────
# The CPU rows run anywhere. The ORACLE does not: `[S15]`'s `do_not_proceed_if` is the gold-proof
# oracle at 1.000, which needs a live REPL, and it is a separate target so that a host without one
# emits an INCOMPLETE report rather than a green stage that never checked its own instrument.
s15-measure: ## S15: the CPU rows (ablations, estimator hygiene, admissibility)
	$(PY) -m scmd.eval.cli s15-gate

# NEITHER TARGET ABOVE OR BELOW PRODUCES `[S15]`'s TWO REQUIRED ROWS, and both look as if they do.
# `s15-measure` takes the CPU rows and prints `NOT MEASURED: [...]` for the other two;
# `s15-oracle` runs the oracle for its EXIT CODE and writes nothing (`cmd_oracle` prints and
# returns). So a node1 emit that runs both still emits a report missing
# `eval.gold_oracle_pass1` and `eval.verify_per_s`. This target is the one that measures them.
s15-lean: ## S15's two required rows: the oracle, the corrupted arm, and verify throughput. Needs Lean
	$(PY) -m scmd.eval.cli s15-gate --with-lean

s15-oracle: ## S15's do_not_proceed_if as a CHAIN GUARD: non-zero below 1.000. Writes nothing
	$(PY) -m scmd.eval.cli oracle --n $(or $(N),200)

report-S15: ## S15's evidence chain: the suite and the report. Run `make s15-lean` first
	$(MAKE) report STAGE=S15 MODULE=M7 TIERS=unit,cpu,lean,gpu \
	  MEASUREMENTS=$$($(PY) -m scmd.eval.cli data-path --stage S15 --file measurements.json) \
	  GAPS=reports/gaps/S15.json

# ── S23 ──────────────────────────────────────────────────────────────────────────────────────────
# The S15 split, inherited: `s23-measure` takes the CPU rows (the parity battery over the
# committed fixture, and the report-only policy shape) and prints `NOT MEASURED:
# ['rl.reward_oracle_agreement']`. Only `s23-lean` produces the agreement row — the M9 adapter,
# composed over render_candidate -> lean_verifier by M7 (M9 spawns nothing), against gold +
# ids-corrupted candidates from the 200-target gold-oracle fixture, 8 pooled workers.
s23-measure: ## S23: the CPU rows (env parity battery, policy shape)
	$(PY) -m scmd.eval.cli s23-gate

s23-lean: ## S23's reward-agreement row: the adapter against the live oracle chain. Needs Lean
	$(PY) -m scmd.eval.cli s23-gate --with-lean

report-S23: ## S23's evidence chain: the suite and the report. Run `make s23-lean` first
	$(MAKE) report STAGE=S23 MODULE=M9 TIERS=unit,cpu \
	  MEASUREMENTS=$$($(PY) -m scmd.eval.cli data-path --stage S23 --file measurements.json)

# ── S26 ────────────────────────────────────────────────────────────────────────
# The CPU rows (tactic completeness, frozen bytes, CARD figures) always run; the corpus rows —
# round-trip and the two [S5]-hazard span rows on the completed twins — need S2's records.jsonl
# and S3's deps.jsonl and are skipped with a loud NOT MEASURED where absent, leaving the report
# INCOMPLETE. Both hosts carry the inputs; the pass attests host + what it read (WR-30).
s26-measure: ## [S26]: completeness, frozen bytes, and the twins' corpus rows
	$(PY) -m scmd.tok.cli s26-measure

report-S26: ## S26's evidence chain: the s26 pass output, suite, report
	$(MAKE) report STAGE=S26 MODULE=M4 TIERS=unit,cpu,measure \
	  MEASUREMENTS=$$($(PY) -m scmd.tok.cli tok-path s26 --file measurements.json)

# ── S16 ────────────────────────────────────────────────────────────────────────
# THE ONLY TARGET HERE THAT TAKES HOURS IS `s16-smoke`, AND IT IS NOT IN THE REPORT CHAIN — three
# 20-epoch arms, ~7.6 h each, sequential because the two R4 arms cannot co-reside on one card.
# `s16-measure` then reads what they wrote; it is seconds.
#
# `s16-prereg` MUST RUN BEFORE S17's runs are opened and it is not part of any chain, deliberately.
# It writes R4's decision rule against run ids that do not exist yet, which is the only moment the
# rule can precede the answer (`plan/P8-gate/caveats.md` §8: "it cannot be repaired afterwards").
# Re-running it is safe; editing the rule is refused by `rule_sha`.
s16-prereg: ## [S16]: pre-register R4's three comparison rows, before S17's runs exist
	$(PY) -m scmd.train.cli r4-declare

s16-smoke: ## [S16]: one 20-epoch arm. ARM=pilot40m|ar40m RUN=<id> [SET=optim.peak_lr=6e-4]
	@test -n "$(ARM)" || (echo "usage: make s16-smoke ARM=pilot40m RUN=s16-scmd-lr3e4 [SET=k=v]"; exit 2)
	@test -n "$(RUN)" || (echo "usage: make s16-smoke ARM=pilot40m RUN=s16-scmd-lr3e4 [SET=k=v]"; exit 2)
	$(PY) -m scmd.train.run --config configs/$(ARM).toml --steps $(or $(STEPS),60280) \
	  --run-id $(RUN) --resume $(if $(SET),--set $(SET))

# NEITHER `s16-measure` NOR `s16-smoke` PRODUCES `run.pass1_nonzero`, and `s16-measure` looks as if
# it does — the same trap the S15 block above documents. It prints `NOT MEASURED: [...]` and the
# report renders INCOMPLETE. `s16-pass1` is the target that measures it, and it needs a live REPL.
s16-pass1: ## [S16]'s fifth row: sample a checkpoint and verify in Lean. Needs a REPL. node1
	$(PY) -m scmd.eval.cli s16-pass1 --run $(or $(RUN),s16-scmd-lr3e4) \
	  --out $$($(PY) -m scmd.report.cli data-path --stage S16)/pass1.json

s16-measure: ## [S16]: the five rows, from the store the smoke runs wrote. Add --pass1-from
	$(PY) -m scmd.report.cli s16-gate --run $(or $(RUN),s16-scmd-lr3e4) \
	  $(if $(AR_RUN),--ar-run $(AR_RUN)) $(if $(LR6E4_RUN),--lr6e4-run $(LR6E4_RUN)) \
	  $(if $(PASS1),--pass1-from $(PASS1))

report-S16: ## S16's evidence chain: the suite and the report. Run `make s16-measure` first
	$(MAKE) report STAGE=S16 MODULE=runs TIERS=unit,cpu,lean,gpu,gpu24,measure \
	  MEASUREMENTS=$$($(PY) -m scmd.report.cli data-path --stage S16 --file measurements.json) \
	  GAPS=reports/gaps/S16.json

# ── S18 ────────────────────────────────────────────────────────────────────────
# THE RUN IS THE 3.96-DAY SPEND AND IT IS NOT IN THIS CHAIN (`plan/queue/2026-08-10-node1-main150m.toml`,
# finished 2026-08-16 12:59:47Z). Neither is the evaluation campaign that produces the eval rows'
# inputs — `plan/queue/2026-08-16-node1-main150m-eval.toml`, ~24 h of sampling, pooled verification and
# held-out loss through `tools/measure/`, pre-registered at tests/fixtures/main150m_eval_prereg.json.
# `s18-measure` READS what both wrote; it is seconds, opens no card and runs no Lean.
#
# `run.peak_vram_gb` SHIPS RED BY DECISION (GAP-RUNS-015, reports/gaps/S18.json): the pin derives a
# training peak from a bench that never allocates optimizer state, the run exceeded it at step 2, and
# the bar is not moved after the measurement it governs. Expect `s18-measure` to exit 1 for it.
s18-measure: ## [S18]: the four rows + companions from the store and the campaign's verdict shards
	$(PY) -m scmd.report.cli s18-gate --run $(or $(RUN),s18-main150m) \
	  $(if $(VERDICTS_FILE),--verdicts-file $(VERDICTS_FILE)) \
	  $(if $(VERDICTS_NOVEL),--verdicts-novel $(VERDICTS_NOVEL)) \
	  $(if $(VERDICTS_TEMPORAL),--verdicts-temporal $(VERDICTS_TEMPORAL)) \
	  $(if $(PILOT_VERDICTS_NOVEL),--pilot-verdicts-novel $(PILOT_VERDICTS_NOVEL)) \
	  $(if $(PILOT_STRATA),--pilot-strata-from $(PILOT_STRATA)) \
	  $(if $(HELDOUT),--heldout-from $(HELDOUT)) $(if $(PILOT_HELDOUT),--pilot-heldout-from $(PILOT_HELDOUT)) \
	  $(if $(GOLD_CONTROL),--gold-control-from $(GOLD_CONTROL))

report-S18: ## S18's evidence chain: the suite (all tiers, node1) and the report. Run `make s18-measure` first
	$(MAKE) report STAGE=S18 MODULE=runs TIERS=unit,cpu,lean,gpu,gpu24,measure \
	  MEASUREMENTS=$$($(PY) -m scmd.report.cli data-path --stage S18 --file measurements.json) \
	  GAPS=reports/gaps/S18.json

# ── S13 ──────────────────────────────────────────────────────────────────────────────────────────
# The only stage whose gate needs neither a GPU, a corpus, nor Lean: `[S13]` requires `unit, cpu`
# and its two figures come from a synthetic store this pass builds itself.
s13-measure: ## S13: render time on a 3M-row store, and byte-stability across two processes
	$(PY) -m scmd.report.cli s13-gate

report-S13: ## S13's evidence chain: the suite and the report. Run `make s13-measure` first
	$(MAKE) report STAGE=S13 MODULE=M6 TIERS=unit,cpu \
	  MEASUREMENTS=$$($(PY) -m scmd.report.cli data-path --file measurements.json)

serve: ## the live dashboard on 127.0.0.1:8787, read-only against $data_root's store
	$(PY) -m scmd.report.cli serve

# ── the denoising dashboard ──────────────────────────────────────────────────────────────────────
# A DIAGNOSTIC, NOT A GATE. Nothing here can satisfy a `required_measurement`: it draws whatever it
# is pointed at and its `n` is a flag, which is exactly the freedom `[S16].pass1_probe_targets`
# exists to deny the gated probe. The artifact stamps host, checkpoint and sampler so a screenshot
# of it cannot travel as a rate.
#
# Two steps and not one, because the halves cost three orders of magnitude apart: `denoise-trace`
# rebuilds the premise universe from the 707 MB `records.jsonl` and (unless NO_LEAN=1) imports
# mathlib per session, while `denoise-page` is a pure function of the JSON and takes milliseconds.
# Iterating on the rendering must not re-run the sampler.
denoise-trace: ## trace a checkpoint's reverse trajectory over N real targets -> a JSON
	$(PY) -m scmd.eval.cli denoise-trace --run $(or $(RUN),s16-scmd-lr3e4) \
	  --config $(or $(CONFIG),configs/pilot40m.toml) --n $(or $(N),8) \
	  $(if $(STEP),--step $(STEP)) $(if $(DRAWS),--draws $(DRAWS)) \
	  $(if $(SPLIT),--split $(SPLIT)) $(if $(NO_LEAN),--no-lean) $(if $(OUT),--out $(OUT))

denoise-page: ## render a trace JSON as one self-contained HTML page. TRACE=<path>
	@test -n "$(TRACE)" || { echo "usage: make denoise-page TRACE=<path to the trace json>"; \
	  exit 2; }
	$(PY) -m scmd.report.cli denoise $(TRACE) $(if $(OUT),--out $(OUT)) --open

denoise: ## trace and render in one go: make denoise RUN=<id> [N=8] [STEP=] [NO_LEAN=1]
	@out=$$($(PY) -m scmd.eval.cli data-path --stage denoise \
	   --file $(or $(RUN),s16-scmd-lr3e4).json); \
	 $(MAKE) denoise-trace OUT=$$out && $(MAKE) denoise-page TRACE=$$out

freeze: ## render the committed report from a store: report.html + report.md + manifest.json
	$(PY) -m scmd.report.cli freeze $(if $(OUT),--out $(OUT))

# ── S12 ──────────────────────────────────────────────────────────────────────────────────────────
# `train.mfu_reported` needs a real optimizer step on a real card, so `--mfu-from` takes a JSON a
# node1 run wrote. Without it the row is DROPPED and the report renders INCOMPLETE, which is the
# designed behaviour: a stage that measured nothing must not be able to render green.
s12-measure: ## S12: store write overhead and query latency (add --mfu-from on node1)
	$(PY) -m scmd.train.cli s12-gate --rows $(or $(ROWS),200000) $(if $(MFU),--mfu-from $(MFU))

report-S12: ## S12's evidence chain: the suite and the report. Run `make s12-measure` first
	$(MAKE) report STAGE=S12 MODULE=M5 TIERS=unit,cpu,gpu24 \
	  MEASUREMENTS=$$($(PY) -m scmd.train.cli data-path --stage S12 --file measurements.json) \
	  GAPS=reports/gaps/S25.json

s8b-measure: ## S8b's measurement passes: f2 + assemble. Non-zero on a failing row, by design
	$(PY) -m scmd.data.cli f2-gate --bank $$($(PY) -m scmd.lean.cli corpus-path hypo)
	$(PY) -m scmd.data.cli --pure assemble --stage S8b \
	  --examples $(or $(EXAMPLES),192836) -w $(or $(WORKERS),6)

report-S8b: ## S8b's evidence chain: the suite and the report. Run `make s8b-measure` first (node1)
	$(PY) -m scmd.lean.cli merge-measurements \
	  $$($(PY) -m scmd.data.cli data-path f2 --file measurements.json) \
	  $$($(PY) -m scmd.data.cli data-path shards --file measurements.json) \
	  $$($(PY) -m scmd.data.cli data-path assemble --file measurements.json) --out /tmp/s8b_all.json
	$(MAKE) report STAGE=S8b MODULE=M2 TIERS=unit,cpu,measure MEASUREMENTS=/tmp/s8b_all.json \
	  GAPS=reports/gaps/S8b.json

report-S8: ## S8's evidence chain: the assembler pass, the suite, the report
	$(MAKE) report STAGE=S8 MODULE=M2 TIERS=unit,cpu,measure \
	  MEASUREMENTS=$$($(PY) -m scmd.data.cli data-path assemble --file measurements.json) \
	  GAPS=reports/gaps/S8.json

# ── S7b ──────────────────────────────────────────────────────────────────────────────────────────
# GAP-M2-006. Hypothesis-style verification writes `theorem τ (p₁ : β₁) … : target := π`, so every
# slot's text has to be a well-formed BINDER TYPE in the scope the verifier parses it in — which the
# `pp_type` S2 stored is not (6.7% as-is). `hypo-bank` is the pass that makes one and proves it did,
# by elaborating `noncomputable example : β := @name` for every premise. Lean, resumable, ~50 min at
# 20 workers on node1. Nothing downstream may freeze `Lp` until `hyp-gate` reports.
hypo-bank: ## S7b: every cited premise as a VERIFIED binder type. WORKERS=20, resumable, ~50 min
	$(PY) -m scmd.lean.cli hypo-bank -w $(or $(WORKERS),20)

# ── the signature-tokenization investigation (report-only; moves no gate) ──────────────────────
# Lean already tokenises a type — `DiscrTree` — and `doc/signature-tokenization.md` is the reading.
# `signature-keys` needs Lean and is the only slow-ish rung at 85.7 s for all 110,181 premises,
# because `#discr_tree_key`'s `getType` is a `getConstInfo` lookup and never elaborates. The other
# three are CPU-only and read committed artifacts. Fixtures land in `tests/fixtures/` by hand and
# are pinned by `tests/unit/test_measure_signature_{keys,ranking}.py`.
signature-keys: ## DiscrTree key path per cited premise. Lean, one session, ~90 s
	$(PY) tools/measure/signature_keys.py

sigkeys-export: ## S30's signature-key bank (cli corpus-path sigkeys): conclusion d8 + telescope d4 paths, cited universe UNION the corpus_v2 targets. Lean, one session
	$(PY) tools/measure/signature_keys.py --export --keep 8 --tele-keep 4 \
	  --names-file $$($(PY) -c "from scmd.common.paths import load_host_config; print(load_host_config().data_root + '/shards/corpus_v2/decls.txt')")

shards-v2-ms16ks-cdepth: ## S33: the content-depth siblings of corpus_v2 — both renderings plus the matched control. node1, ~30 min
	$(PY) -m scmd.data.cli --pure build --which ms16ks --sig cdepth \
	  --out $$($(PY) -m scmd.data.cli data-path shards_v2_ms16ks_cdepth)
	$(PY) -m scmd.data.cli --pure build --which ms16ks --sig cdepthground \
	  --out $$($(PY) -m scmd.data.cli data-path shards_v2_ms16ks_cdepthground)
	$(PY) -m scmd.data.cli --pure build --which ms16ks --sig cdepthrand \
	  --out $$($(PY) -m scmd.data.cli data-path shards_v2_ms16ks_cdepthrand)

sigkeys-cdepth-export: ## S33's CONTENT-DEPTH bank (cli corpus-path sigkeys-cdepth): same population, same alphabet as sigkeys-export, budget spent on application arguments. Lean, one session, ~1.5 h
	$(PY) tools/measure/signature_keys.py --export --content-depth --cdepth-budget 3 \
	  --names-file $$($(PY) -c "from scmd.common.paths import load_host_config; print(load_host_config().data_root + '/shards/corpus_v2/decls.txt')")

signature-tokens: ## what each encoding costs against the pad already in a slot. CPU, ~80 s
	$(PY) tools/measure/signature_tokens.py

signature-ranking: ## typed vs lexical vs hybrid premise ranking. CPU, ~12 min. THREE STEPS:
	$(PY) tools/measure/signature_ranking.py --emit-query-names /tmp/scmd_qnames.txt
	$(PY) tools/measure/signature_keys.py --names-file /tmp/scmd_qnames.txt --query-targets
	$(PY) tools/measure/signature_ranking.py

signature-modelview: ## the same arms in the information state the MODEL is in. CPU, ~13 min
	$(PY) tools/measure/signature_ranking.py --modelview

signature-match: ## a real DiscrTree + getMatch, the exact? query. Lean, ~30 s
	$(PY) tools/measure/signature_match.py

# WITHDRAWN 2026-08-17 (maintainer): heterogeneous slot widths buy a constant factor and need a
# capacity rule they do not have. Kept runnable because its leakage measurement is evidence anyone
# revisiting packing will want, but nothing is built on it.
slot-buckets: ## [withdrawn] were heterogeneous slot widths worth building? CPU, ~15 s
	$(PY) tools/measure/slot_buckets.py

hypo-joint: ## S7b: do K premises from K different files elaborate in ONE scope? Lean, ~2 min
	$(PY) -m scmd.lean.cli hypo-joint -k $(or $(K),64) --groups $(or $(GROUPS),50) \
	  --write $$($(PY) -m scmd.data.cli data-path hyp --file joint.json)

hyp-gate: ## S7b: bank coverage, the rung mix, and the Lp a binder rendering implies. CPU
	$(PY) -m scmd.data.cli --pure hyp-gate \
	  --records $$($(PY) -m scmd.lean.cli corpus-path extract --file records.jsonl) \
	  --joint $$($(PY) -m scmd.data.cli data-path hyp --file joint.json)

hypo-fixtures: ## S7b: emit tests/fixtures/hypo_sample.jsonl (the cpu tier's committed renderings)
	$(PY) -m scmd.lean.cli hypo-fixtures

# GAP-M2-008. The substrate's decisive measurement: the gold proofs re-elaborated hypothesis-style,
# in the declaration's own context (the scope S3's oracle measured at 1.000), slot binders from the
# verified bank, occurrences rewritten to neutral names. The three targets are the pre-registered
# protocol IN ORDER; the gate binds on the largest population measured at claim time, and a FAILING
# exit here is the `[S7b]` fork clause firing — stop, the substrate decision is the maintainer's.
goldhyp-oracle: ## S7b: GAP-M2-008 shakeout — the 200-row gold-oracle fixture, control arm on. Lean
	$(PY) -m scmd.data.cli goldhyp --fixture

goldhyp-sample: ## S7b: GAP-M2-008 stratified sample. N=1500, WORKERS=16, resumable
	$(PY) -m scmd.data.cli goldhyp --sample $(or $(N),1500) -w $(or $(WORKERS),16)

goldhyp: ## S7b: GAP-M2-008 full pass over every eligible target. WORKERS=16, resumable, hours
	$(PY) -m scmd.data.cli goldhyp -w $(or $(WORKERS),16)

report-S7b: ## S7b's evidence chain: the hypothesis gate, the suite, the report
	$(MAKE) report STAGE=S7b MODULE=M2 TIERS=unit,cpu,lean,measure \
	  MEASUREMENTS=$$($(PY) -m scmd.data.cli data-path hyp --file measurements.json) \
	  GAPS=reports/gaps/S7b.json

# `gpu24` IS IN THIS LIST BECAUSE `[S27].required_tiers = ["all"]`, which `tools/scoreboard.py`
# expands to {unit, cpu, lean, gpu, gpu24, measure}. It shipped without it, so this target emitted
# INCOMPLETE BY CONSTRUCTION -- the stage could never gain a row however well its 26 measurements
# read. Same shape as WR-115 one layer down: the machinery that turns a pass into a row could not.
report-S27: ## S27's evidence chain: the suite and the report. The queue's s27-emit job runs first
	$(MAKE) report STAGE=S27 MODULE=runs TIERS=unit,cpu,lean,gpu,gpu24,measure \
	  MEASUREMENTS=$$($(PY) -m scmd.report.cli data-path --stage S27 --file measurements.json) \
	  GAPS=reports/gaps/S27.json

# No `GAPS=`: `reports/gaps/S29.json` does not exist, and `cmd_emit`'s ledger refusal fires only
# when one does. If S29 ever gains a ledger, this target gains the flag in the same commit --
# passing nothing against an existing ledger is what that refusal is there to catch.
report-S29: ## S29's evidence chain: the suite and the report. The queue's s29-emit job runs first
	$(MAKE) report STAGE=S29 MODULE=runs TIERS=unit,cpu,lean,gpu,gpu24,measure \
	  MEASUREMENTS=$$($(PY) -m scmd.report.cli data-path --stage S29 --file measurements.json)

# S30/S31 — the WL-channel campaign. Same rule as S29: no `GAPS=` until a ledger exists, and the
# recipe may only merge measurements and emit (WR-45); every producer runs in the stage's queue.
s30-tok-measure: ## [S30]: the sig artifact's roundtrip/alignment/balance rows. CPU, ~10 min
	$(PY) -m scmd.tok.cli s30-measure --pure

s30-measure: ## [S30]: aggregate all five producers into the stage's rows (runs the model instruments inline)
	$(PY) -m scmd.report.cli s30-gate

report-S30: ## S30's evidence chain: the suite and the report. The queue's s30-emit job runs first
	$(MAKE) report STAGE=S30 MODULE=runs TIERS=unit,cpu,lean,gpu,gpu24,measure \
	  MEASUREMENTS=$$($(PY) -m scmd.report.cli data-path --stage S30 --file measurements.json)

s33-measure: ## [S33]: the content-depth family's rows (shard rows, screen, twin deltas)
	$(PY) -m scmd.report.cli s33-gate

report-S33: ## S33's evidence chain. No gpu/gpu24: node1 has no card and the arms draw on a borrowed one
	$(MAKE) report STAGE=S33 MODULE=runs TIERS=unit,cpu,lean,measure \
	  MEASUREMENTS=$$($(PY) -m scmd.report.cli data-path --stage S33 --file measurements.json)

s34-measure: ## [S34]: the dual-key readout rows (marker survival, structural, screen, twin deltas)
	$(PY) -m scmd.report.cli s34-gate

s34-survival: ## [S34]'s precondition: per-SLOT <sig> marker survival over every built sig shard
	$(PY) tools/measure/sig_marker_survival.py

report-S34: ## S34's evidence chain. Same tier list as S33, and for the same reason
	$(MAKE) report STAGE=S34 MODULE=runs TIERS=unit,cpu,measure \
	  MEASUREMENTS=$$($(PY) -m scmd.report.cli data-path --stage S34 --file measurements.json)

s37-measure: ## [S37]: the twelve-arm pilot screen's rows (validity + the per-arm deltas)
	$(PY) -m scmd.report.cli s37-gate

report-S37: ## S37's evidence chain. No gpu24: two of three seeds ran on borrowed 5080s
	$(MAKE) report STAGE=S37 MODULE=runs TIERS=unit,cpu,measure \
	  MEASUREMENTS=$$($(PY) -m scmd.report.cli data-path --stage S37 --file measurements.json)

s38-measure: ## [S38]: the attribution campaign's rows (the §9 ablations, the |BASE| dose curve)
	$(PY) -m scmd.report.cli s38-gate

report-S38: ## S38's evidence chain. No gpu24: every draw is node1's but no throughput row is claimed
	$(MAKE) report STAGE=S38 MODULE=runs TIERS=unit,cpu,measure \
	  MEASUREMENTS=$$($(PY) -m scmd.report.cli data-path --stage S38 --file measurements.json)

report-S31: ## S31's evidence chain: the suite and the report. The queue's s31-emit job runs first
	$(MAKE) report STAGE=S31 MODULE=runs TIERS=unit,cpu,lean,gpu,gpu24,measure \
	  MEASUREMENTS=$$($(PY) -m scmd.report.cli data-path --stage S31 --file measurements.json)

# ══ NEGATION AS A REGULARISER — priced before it is launched ══════════════════════════════════════
# `khalil2025not`'s perturbation, applied to the question the paper did NOT ask: does perturb-then-
# finetune MITIGATE OVERFITTING in a data-scarce regime? Three rungs, cheapest first, and the order
# is the point: `neg-screen` is 25 s and rules out the arms that are exact no-ops in a bias-free
# transformer; `neg-c1` ranks what is left by how far it moves held-out loss; `neg-branch` forks a
# real trajectory. NONE is a gate — no `config/gates.toml` threshold is read or written.
# See `doc/negation-restart.md`.
neg-screen: ## negation stage 0: exact identities + logit movement. RUN=<id> for trained weights
	$(PY) tools/measure/negation_probe.py screen \
	  $(if $(RUN),--run $(RUN) --config $(or $(CONFIG),configs/pilot40m.toml) --device cpu,\
	  --tier $(or $(TIER),pilot))

neg-c1: ## negation stage 1: the held-out loss jump per arm. RUN=<id> [LIMIT=2000] [DRAWS=4]. gpu
	@test -n "$(RUN)" || (echo "usage: make neg-c1 RUN=s17-pilot40m-ar CONFIG=configs/ar40m.toml"; exit 2)
	$(PY) tools/measure/negation_probe.py c1 --run $(RUN) \
	  --config $(or $(CONFIG),configs/pilot40m.toml) \
	  --limit $(or $(LIMIT),2000) --draws $(or $(DRAWS),4)

neg-seed: ## write a negated seed ckpt at step 0. FROM=<run> ARM=<arm> RUN=<new id> [DRY=1]
	@test -n "$(FROM)$(ARM)$(RUN)" || (echo "usage: make neg-seed FROM=<run> ARM=<arm> RUN=<new>"; exit 2)
	$(PY) tools/measure/negate_ckpt.py --from-run $(FROM) --spec $(ARM) \
	  --config $(or $(CONFIG),configs/pilot40m.toml) --run-id $(RUN) $(if $(DRY),--dry-run)

neg-branch: ## fork a trajectory mid-run. FROM=<run> AT=<step> RUN=<new> [ARM=<arm>|NULL=1] [DRY=1]
	@test -n "$(FROM)" || (echo "usage: make neg-branch FROM=s17-pilot40m-ar AT=21104 RUN=<new> [ARM=enc0-ff-f1|NULL=1]"; exit 2)
	@test -n "$(AT)"   || (echo "usage: make neg-branch FROM=s17-pilot40m-ar AT=21104 RUN=<new> [ARM=enc0-ff-f1|NULL=1]"; exit 2)
	@test -n "$(RUN)"  || (echo "usage: make neg-branch FROM=s17-pilot40m-ar AT=21104 RUN=<new> [ARM=enc0-ff-f1|NULL=1]"; exit 2)
	$(PY) tools/measure/negate_ckpt.py --from-run $(FROM) --from-step $(AT) \
	  --preserve-step --keep-optimizer --from raw \
	  $(if $(NULL),--no-negate,--spec $(or $(ARM),enc0-ff-f1)) \
	  --config $(or $(CONFIG),configs/ar40m-neg-branch.toml) --run-id $(RUN) \
	  $(foreach s,$(SET),--set $(s)) $(if $(DRY),--dry-run)
