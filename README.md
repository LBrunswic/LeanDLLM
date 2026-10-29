# LeanDLLM — SCMD, a set-conditioned masked-diffusion prover for Lean 4

**SCMD** (Set-Conditioned Masked Diffusion) is a from-scratch, Lean-in / Lean-out masked-diffusion
prover. It is given a `TARGET` Lean statement and `BASE`, a set of premise statements carrying a
**sufficiency guarantee**: a proof of `TARGET` exists using only `BASE` plus a frozen ambient theory
`A`. It emits Lean proof source, which is verified by Lean. Training instances are manufactured from
real Lean libraries (mathlib4 first, then a multi-library corpus): a theorem, its source-level
dependencies as `BASE`, and distractor premises.

The project rests on three claims, stated in [`whitepaper.md`](whitepaper.md):

- **C1.** With `BASE` given and sufficient, proving becomes *selection and arrangement over a finite
  presented set*, the regime where discrete diffusion should beat autoregression.
- **C2.** Masked diffusion tolerates ~100 epochs of repeated data where autoregression saturates far
  sooner, so a fixed corpus supports a larger diffusion model.
- **C3.** Masked diffusion makes localised, verifier-guided proof repair native.

**What has been measured against those claims is in [`RESULTS.md`](RESULTS.md).** Read that before
anything else if you want to know where the project stands.

## Status (2026-10-29)

- **R4, the pre-registered kill gate, was retired on 2026-08-11, not passed.**
  - The retirement block above `[S17]` in `config/gates.toml` records what is *not* claimed.
  - Verified **pass@32** on the complement of a zero-parameter tactic floor is the evaluation
    standard.
- **The corpus is a certified database built by the sibling repository scmd-bench.** Training reads
  a *view* of it. Since v5e, constants reach the model as pointers or index tokens, not by name.
  - v5e was the first view to be trained (`[S43e]`/`[S43f]`/`[S43h]`).
  - v6a/v6b is the current one.
- **Generation 1 of the v6 experiments is training.**
  - Arms A0 (X-081) and A1 (X-080) have trained since 2026-10-28.
  - Stage B probe draws (X-090) run beside them.
- **What is on which card, and when it frees,** is in [`doc/orchestrator-deck.md`](doc/orchestrator-deck.md) and
  [`plan/SCHEDULE.toml`](plan/SCHEDULE.toml).
- **Stage status is computed** in [`reports/SCOREBOARD.md`](reports/SCOREBOARD.md). Stages after
  `S43e` have no emitted report yet; RESULTS.md says which results that leaves without a status.

## Repository map

| path | module | what |
|---|---|---|
| `scmd/common/` | M0 | paths, config, frozen schemas, rng, ids, logging. `import scmd` works on a bare interpreter. |
| `scmd/lean/` | M1 | the only module that talks to Lean (REPL driver, extraction, dependency resolution, the verifier). |
| `scmd/tok/` | M4 | tokenizer artifacts, the layout codec, encode/decode, pointer rendering, alignment. |
| `scmd/data/` | M2 | shard schema, splits, distractors, per-epoch assembly, corpus views (v2 … v6), tree data. |
| `scmd/model/` | M3 | architecture, objectives, samplers, repair. Never imports `scmd.lean`. |
| `scmd/train/` | M5 | the training loop, EMA, checkpoints, the metric store, the supervisor. |
| `scmd/report/` | M6 | the dashboard; the same `render()` produces the live page and the committed report. |
| `scmd/eval/` | M7 | pass@k (Codex estimator), the §9 ablations, draw → verify → score pipelines. |
| `scmd/pm/` | M8 | project management: job board, overnight work queue and its supervisor. Writes nothing a gate reads. |
| `scmd/rl/` | M9 | the RL / GFlowNet denoising-policy module (P12). |
| `scmd/bench/` | M10 | the fleet manifest, the experiment object and the promotion rule. |
| `scmd/db/` | M10 | the denoising-state database (Postgres, beside the shard). |
| `scmd/cloud/` | M9c | GCP CPU offload for Lean/REPL work. Imported by nothing else. |
| `config/gates.toml` | — | **pre-registered** required tiers and thresholds per stage. |
| `config/hosts/`, `config/fleet.toml` | — | per-host paths and the hardware manifest. An unknown host is a hard error. |
| `configs/` | — | training configurations (pilot-40M, main-150M, AR baselines, micro tiers, v5e/v6 tiers). |
| `reports/` | — | committed evidence: one `<stage>.json` + rendered `.md` per stage, `SCOREBOARD.md`, `gaps/*.json`. |
| `plan/` | — | the staged plan (`plan.md`, one directory per phase), `EXPERIMENTS.md`, `SCHEDULE.toml`, `queue/`. |
| `doc/` | — | design notes, reviews, post-mortems, campaign write-ups. Each `doc/<review>-<date>/` directory is a self-contained evidence bundle with its own `SHA256SUMS`. |
| `references/` | — | the archived literature behind every external claim (notes, PDFs, BibTeX) plus the Lean and GPU knowledge bases. Read `references/INDEX.md` first. |
| `literature/` | — | lane-specific literature sweeps (e.g. encoder/decoder depth). |
| `spec/` | — | `SCMDContracts.lean`, the module contracts in Lean, with a drift guard. |
| `tests/` | — | the tiered suite (tiers `unit`, `cpu`, `lean`, `gpu`, `gpu24`, `measure`); `tests/compliance/` checks a corpus against its constitution. |
| `tools/` | — | measurement passes, `scoreboard.py` (the single producer of stage evidence), launchers. |
| `whitepaper.md` | — | the design document (v1.1, amended per stage; `[m]` figures are never edited). |

## Getting started (node1)

```bash
git clone /data/git/LeanDLLM.git ~/LeanDLLM-<yourname>     # node1's bare repo is canonical
cd ~/LeanDLLM-<yourname>
git config core.hooksPath .githooks                        # the hooks are the commit contract
conda activate scmd                                        # python 3.13, torch 2.10.0+cu128
export PYTHONHASHSEED=0
make doctor                                                # host config, data_root, REPL pin, mathlib, GPU
make test-fast                                             # unit tier
make test                                                  # unit + cpu (TIERS=unit,cpu)
```

- **Check `hostname` first.** Paths resolve through `config/hosts/<hostname>.toml`; nothing is
  hard-coded. `PYTHONNOUSERSITE=1` is mandatory (the `Makefile` exports it).
- **Data lives outside the repo**, under `$data_root` (`/data/scmd` on node1): corpora, shards, runs,
  checkpoints. It cannot be committed, by construction (`.githooks/pre-commit`).
- **The Lean tier** needs the pinned REPL (`0cc6026`) and a built mathlib; **`gpu24` / `measure`**
  rows may only be attested on node1. `make help` lists every target.
- [`HANDOFF.md`](HANDOFF.md) is the longer orientation (hardware history, data locations, the
  borrowed workstations); [`doc/fleet.md`](doc/fleet.md) is the inventory of the seven GPUs on five
  machines and what each may claim.

## Rules the repository enforces

- **Reports are generated, never written.** `make report STAGE=… MODULE=…` runs the suite and emits
  `reports/<stage>.json` + `.md`; `tools/scoreboard.py verify` re-derives every report and runs in
  `pre-commit`. `status` is computed: `green` needs every tier `gates.toml` declares to have run,
  zero failures, zero XPASS and every capability attestation to validate.
- **Tiers, not skips.** An unselected tier is deselected at collection; a selected tier whose
  dependency is missing is a session error.
- **Commit messages carry trailers** (`Plan item:`, `Tests:`, `Host:`, `Report:`), and the `Host:`
  trailer is checked against `hostname` by `.githooks/commit-msg`.
- **A known gap is recorded as `xfail(strict=True)` with a GAP id**, so fixing it turns the suite red
  and forces the ledger update.
- **Thresholds are pre-registered.** Moving one in `config/gates.toml` needs a commit that says why
  and a row in its PRE-REGISTRATION CHANGES table. No `[m]` (measured) figure is ever edited; a new
  measurement is a new row.

## Ledgers, and which one wins

| for | the authority is | never |
|---|---|---|
| a gate threshold | `config/gates.toml` | a number in a plan document |
| whether a stage is green | `reports/SCOREBOARD.md` (computed) | a status word in prose |
| a measured `[m]` figure | the committed `reports/<stage>-*.json` | a figure quoted elsewhere |
| a gap's state | `reports/gaps/<stage>.json` | a sentence in a plan document |
| what a paper says | `references/notes/<key>.md` (verbatim quote) | a summary anywhere |
| what Lean does | `references/lean/notes/*` + its probe | anything else |
| how a corpus row is constructed | `doc/corpus-constitution.md`, enforced by `tests/compliance/` | a builder default or a review's prose |

The other running records:

- [`plan/EXPERIMENTS.md`](plan/EXPERIMENTS.md): the experiment register. Every row says what it
  asks and whether its code exists (`CODE READY` / `PARTIAL` / `NONE`). It states no results.
- [`plan/SCHEDULE.toml`](plan/SCHEDULE.toml), [`plan/queue/`](plan/queue/) and
  [`doc/orchestrator-deck.md`](doc/orchestrator-deck.md): what is placed on which card, and when.
- [`WORK_REVIEW.md`](WORK_REVIEW.md): the conformity audit of the built work against the plan
  (findings WR-01 … WR-133).
- [`CLAUDE.md`](CLAUDE.md): the long-form briefing, organised by what each stage paid for. Grep it;
  don't read it front to back.

## Branches and remotes

`origin` is the bare repository on node1 (`/data/git/LeanDLLM.git`); **it is canonical**. The GitHub
repository is a private mirror of `main`, pushed by hand. Since 2026-10-29 `main` integrates the
v6 development line (`v6/gen1`, merged together with `v6/place-top`); before that date, `main` carried
the orchestrator's bookkeeping while feature work lived on long-lived branches, so branch-location
notes inside older documents may predate the merge.

## Literature

`references/` holds the archived evidence for every external claim: `INDEX.md` (all entries, tiers
and a coverage-by-claim matrix), per-paper notes with verbatim quotes, the PDFs, `scmd.bib`, the
citation audit `DISCREPANCIES.md`, and `SOLUTIONS.md` (open problems → what already solves them). The
Lean knowledge base (`references/lean/`) pins every behavioural claim with a probe; the GPU knowledge
base (`references/gpu/`) pins node1's card.
