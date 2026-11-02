---
title: "Porting LeanDLLM to Lean 4 under LeanPrince2 — preliminary feasibility"
date: 2026-10-23
---

# Porting LeanDLLM to Lean 4 under LeanPrince2 — preliminary feasibility

2026-10-23 · desk analysis, written from node1. Nothing was executed on hyperlolipop: its trees were only read over
ssh. Scope as the maintainer set it: **Lean-native only**, so the model and training code is assessed as running in
Lean (LeanPTX/LeanML), not as an external torch process.

## Verdict

**About three quarters of the project ports and one quarter does not, today.**

- **Ports: ~51k of the 68.4k Python lines.** This is the logic, data plumbing, Lean interaction, reporting and
  orchestration. It is ordinary Lean 4 programming and costs months. The Lean-interaction layer gets *simpler*,
  because a Lean program reads the environment in-process and needs no REPL.
- **Does not port: the GPU numeric core, ~17k lines** (`scmd/model`, `scmd/train`, `scmd/rl`, part of
  `scmd/eval`). It cannot be Lean-native at anything close to the current speed, because the building blocks do
  not exist:
  - no tensor type and no autodiff;
  - no certified bf16 GEMM;
  - no backward passes outside the MLP family;
  - no Lean program has ever trained a model on a GPU.
- **On present kernels the pilot slows down at least 2.8× [d]**, probably 4–8× [d], before any of the missing
  kernels are written. Derivation in §4.
- **A Lean-native port starts a new measured lineage.** Every `[m]` throughput, VRAM and loss figure, every
  checkpoint and every random stream belongs to torch 2.10.0+cu128 and CPython's MT19937. Unless each one is
  reproduced bit-exactly, none of them carries over.

LeanPrince2's structure fits LeanDLLM's governance unusually well. Much of what `gates.toml`, `scoreboard.py` and
the gap ledgers enforce by convention is a type or a theorem in its Core (§1). The recommended order follows
LeanPrince2's own principle 6:

1. Port the governance onto the Core first.
2. Then port the modules that run on CPU.
3. Reach the GPU core only through an explicit go/no-go gate (§7).

## 1. LeanPrince2 is a structure, not a library

LeanPrince2 (`hyperlolipop:~/LeanPrince2`) is a 269-line trusted Core (`Core/Core.lean`) plus one client: a GPU at
the granularity of one certified LeanPTX kernel launch. The Core imports nothing but the prelude and has no `axiom`,
`sorry` or `native_decide`. The principles are stated in `~/lp-core-spike/print/doc.md` (2026-10-18):

1. Laws below, proof above. Every failure lands on one named layer.
2. The observable is the stimulus actually received. It is bytes until something parses it.
3. Intent and its model have the same structure as an observable and its actuator model.
4. The trusted core is a small pure Lean language. Roles, stages, hooks and dashboards are its clients.
5. A requirement is an observable from the human that becomes a pressure on the internal model.
6. Development is two kinds of work. First build the actuator and observable surface and record its link. Then
   resolve the pressures with the actuators that exist.

Its six declarations map onto LeanDLLM's existing machinery almost one for one:

| Core declaration | What it already is in LeanDLLM |
|---|---|
| `Surface`, `External` (state never inspected, `step` a `Prop`) | Each machine is a separate External: node1's 4090, each fleet card, and the laptop GPU. The GPU knowledge base's "transfer" failure (a laptop figure read as a node1 figure) becomes a type distinction. Mathlib at a pin, `$data_root`, `origin` and the maintainer (channel `words`) are Externals too |
| `Actuator.admits : Input → Bool` | Pre-launch refusals: `check_shard_vocab_contract` (GAP-RUNS-016), the `Host:` trailer check, the 23.5 GB card floor in `conftest.py`, `ablate.DepsRemoved(acknowledged=True)` |
| `Observable.read : ByteArray → Option Obs` | Metric-store rows, eval JSONL and `reports/*.json`, i.e. every `[m]` figure |
| `Model` (`predict`, `next`, `near`) | `spec/SCMDContracts.lean`: 2,520 lines, no imports, no axioms, written in the Core's style. Also the throughput laws behind every `[d]` and the ±15% / ±10% bands in `gates.toml` |
| `Link E m D R`, `link_sound` | The claim that a pinned figure transfers to a new run on the same External, as a premise rather than an assumption |
| `Pressure` (`source`, `domain`, `goal`) | Each `[Sx]` table in `config/gates.toml` (5,145 lines, 91 tables): its `required_measurements` and thresholds are the goal, and its pre-registration-table row is the `source` |
| `status`, `status_refuted_sticky` | `tools/scoreboard.py:131-190`: green / INCOMPLETE / RED map to corroborated / untested / refuted. Stickiness is the WR-20 rule ("picking the metric after seeing it disagree") as a theorem: no amount of re-running clears a refutation |
| `Tier`, `effectiveTier` | How strong a stage claim is. This is **not** the test tiers `unit/cpu/lean/gpu/gpu24/measure`; those say which External was observed |
| `Layer`, `blame` | The gap ledgers `reports/gaps/*.json`, `xfail(strict)` GAP ids and WORK_REVIEW findings, each naming a layer |
| append-only log | The rule "never alter an `[m]` figure". LP2 keeps it only by convention (one directory per run, nothing sealed), and lists sealing as an open question |
| clients (principle 4) | `scmd/pm`, `scmd/report`, `.githooks/commit-msg`, `scoreboard.py`, the 920-line Makefile |

Two consequences matter for feasibility.

- **The structure costs nothing at runtime.** It is a typing discipline over plans and logs, and it can be adopted
  before a single line of numeric code moves.
- **It does not make the GPU port any easier.** In LeanPrince2 the training run is still an External with a model
  and a link. A Lean-native run differs only in what sits behind the actuator: a LeanPTX kernel plan instead of a
  torch process.

## 2. What there is to port

Measured with `wc -l` over this worktree at `1edcc2a`:

- `scmd/` holds 68,449 lines in 13 modules.
- `tests/` holds 62,116 lines (241 unit and 12 integration files), and `tools/` 41,441.
- The test suite is part of the port. Without it, nothing can show parity.

| Module | Lines | Class | Ports? | What is hard |
|---|---|---|---|---|
| `common` | 2,079 | logic | yes | Host-config resolution is OS glue; the constants are already mirrored in `spec/SCMDContracts.lean:57-119` |
| `data` | 12,439 | logic (~90%), Lean (`nearmiss.py`) | yes | uint16 shards read via numpy memmap, so Lean needs an mmap FFI or buffered reads; a 3,149-line CLI; frozen random draws (§5) |
| `lean` | 12,268 | Lean interaction | yes, and gets simpler | A threaded REPL pool (`pool.py`) becomes in-process `Lean.Environment`, and `scmdb` already does this from `.olean`. Cost: one binary per Lean pin (§3) |
| `tok` | 4,180 | logic | yes | Encode and decode are already stdlib (`pure.py`, 263 lines). HF BPE **training** (`train_bpe.py:205`) must be reimplemented; the artifacts themselves are JSON inputs |
| `eval` | 7,923 | logic + GPU + Lean | split | The statistics port directly: `pass_at_k_exact` (`passk.py:181`), `mcnemar_exact` (`verdict.py:67`), `wilson_paired_ci_pp` (`verdict.py:266`). The harness needs model forward passes |
| `report` | 7,277 | reporting | yes | 14 modules use sqlite3 and Lean has no binding: either FFI, or replace the store with an append-only log. There is also a stdlib HTTP server |
| `pm` | 2,484 | orchestration | yes | Process supervision through `IO.Process` |
| `db` | 1,380 | logic | yes | It already shells out to `psql` |
| `bench`, `cloud` | 1,916 | orchestration | yes | Wrappers around ssh and gcloud |
| `model` | 7,051 | GPU | **no (today)** | §4 |
| `train` | 8,108 | GPU + orchestration | **no (today)** | §4. `metrics.py` (1,922 lines, sqlite) ports, as in `report` |
| `rl` | 1,344 | GPU | **no (today)** | Policy-gradient autograd |

**Missing infrastructure on the CPU side.** These are the gaps to plan for. None of them blocks the port.

| Need | In Lean 4 today (checked in `~/.elan/toolchains/*v4.31.0*`, `*v4.34.1*`) | Cost |
|---|---|---|
| TOML (`gates.toml`, configs) | `Lake.Toml` ships with the toolchain | low |
| JSON (shards' manifests, reports, every log) | `Lean.Data.Json`, but it needs `import Lean`. **This conflicts with LP2's rule that only `Observable.lean` imports Lean** | a ruling |
| Regular expressions (17 modules use `re`) | none in core or Batteries | hand-written parsers per site |
| sqlite (14 modules) | none | FFI, or the append-only log LP2 prefers |
| mmap of multi-GB shards | none | small C FFI |
| Exact rationals (pass@k returns `Fraction`) | `Rat` in Batteries | low |

## 3. The Lean-interaction layer is the one place Lean wins outright

`scmd/lean` is 12,268 lines whose job is to drive Lean from outside. It manages a REPL subprocess pool, timeouts,
JSON infotree parsing and memory admission gates. A Lean program does the same work from inside:

- **There is precedent.** `~/scmd-bench-constitution`'s `scmdb` reads proof terms straight from `.olean` through a
  `lake exe` that links only `Lean`. It kernel-rechecks every proof, and its README reports a warm build of 20,728
  rows in ~160 s.
- **Verification becomes a kernel call.** `verify.py`'s `closed ∧ admissible ∧ axioms_ok` becomes `addDecl` plus a
  `collectAxioms` walk in-process. There is no REPL wire format to parse.

Two costs do not go away:

- **One binary per Lean pin.** A program that imports `Lean` is compiled against exactly one toolchain:
  - corpus_v2 is at v4.31.0;
  - LeanPrince2 and LeanPTX are at v4.34.1;
  - the FLT and Navier–Stokes corpora span 4.33.1–4.34.

  A multi-pin project becomes several builds of the same Lean source, plus a protocol between them. That
  protocol is itself an Actuator/Observable pair in Core terms.
- **The memory lesson still holds.** A verification worker that retains every header environment exhausts 94 GB
  with 16 workers (CLAUDE.md, S15 close). In-process elaboration retains environments the same way.

## 4. The GPU core, Lean-native

**What SCMD's training step needs, against what exists.** Sources: `~/LeanPTX/certified/`, `~/LeanPTX/docs/`,
`~/LeanML`.

| Needed | Exists in Lean | Notes |
|---|---|---|
| Matmul fwd/bwd | fp32 certified (`matmul_db`, `matmulNT_db`) | 0.63–0.66× cuBLAS SGEMM at ≥1024³, 0.43× at 1024×64×1024 (`DESIGN.md:270-277`) |
| bf16 tensor-core GEMM | **no** | only attention uses `mma.m16n8k16` |
| Attention fwd (set encoder; cross-attention with a padding/`BlockMask`) | fp32 flash certified, no mask; bf16 `_fx_p3` **not certified** | bf16 reaches 0.79–0.95× FA2 wall-clock on the laptop (`BENCHMARKS.md:84-85`) |
| Attention bwd | **no** | |
| Embedding, LayerNorm, pointer head, `1/t`-weighted masked CE with logsumexp | **no** | softmax and reductions exist as forward kernels |
| Dropout and its RNG | **no** | |
| AdamW | yes (fp32 kernel) | |
| Muon (Newton–Schulz) | **no** | it is matmuls, so it is reachable once GEMM is |
| EMA, bf16 autocast with fp32 masters | **no** | |
| Reverse-mode AD | **no** | LeanML writes backward passes by hand per fused block |
| An end-to-end GPU training step | **never executed** | LeanML maps an MNIST MLP step to "31 launches of 12 blocks", but no run exists in its history |
| An end-to-end training run of any kind | CPU only | MNIST 784-128-128-10 at 97.88%, by Rust generated from Lean. "Compiled Lean being infeasible at that size" (`~/LeanML/tests/claims/train-runs.txt:20`) |

### Throughput derivation [d]

Every input is a measured figure; the arithmetic is the derivation.

- **Inputs:**
  - **torch, as run.** The pilot arm sustained MFU **0.569** [m] on node1, over 33.67 h for 100 epochs (CLAUDE.md,
    2026-08-07). On the 161 TFLOPS bf16 denominator that is **≈ 92 TFLOP/s achieved** [d].
  - **The fp32 ceiling on node1.** A plain fp32 matmul on node1 gets **50.02 TFLOP/s** [m]
    (`references/gpu/notes/precision.md:95`). LeanPTX's certified `matmul_db` reaches **0.63–0.66×** of cuBLAS
    SGEMM. So a certified fp32 GEMM on node1 gets **≈ 31–33 TFLOP/s** [d]. That number transfers a ratio measured
    on one 4090 to another, which the GPU knowledge base allows for ratios and not for absolute figures.
  - **Attention.** Certified fp32 flash is 8.5–9.5 TFLOP/s at N=4096 on the laptop and 9–18 on the desktop at
    N=1024. That is 5–6× below bf16 FA2 at the same shapes (`BENCHMARKS.md:36-45, 173-178`).
- **Lower bound.** Suppose every FLOP ran at the certified-GEMM rate: 92 / 33 ≈ **2.8×**. The 1.40-day pilot
  becomes **≥ 3.9 days** [d].
- **Plausible range.** Attention runs at about a third of the GEMM rate. Elementwise kernels are memory-bound at
  0.84–0.91 of DRAM peak, but fp32 doubles their bytes. Launch counts grow when nothing is fused. Together these
  put the step at **4–8×** [d]: **6–11 days** per pilot arm.
  - This is a judgement range, not a measurement.
  - It ignores the kernels that do not exist yet.
- **Memory, by inference.** fp32 activations double the bf16 footprint. The pilot peaks at 20.289 GB at
  micro-batch 32 in bf16 [m], so fp32 would need micro-batch ≤ 16 plus accumulation. That is the configuration in
  which GAP-M5-006 measured a 10.485 GB peak.
- **What would close the gap.** A certified bf16 GEMM plus a certified bf16 attention backward. LeanPTX's bf16
  forward flash already sits at FA2 parity per clock. Nothing for the backward or the GEMM is designed yet.

**The upside is real.** Bit-exact, interleaving-independent kernels make three things a theorem rather than a
measurement:

- bitwise resume (`train.resume_bitwise`);
- cross-host reproducibility;
- determinism of the matched-arm comparison.

## 5. Continuity: what a Lean-native port invalidates

| Coupling | Where | Options |
|---|---|---|
| CPython MT19937 plus `random.sample`/`shuffle` | 12 `random.Random` sites. They feed splits, distractor draws and the gold-oracle draw | Reimplement MT19937 and CPython's `sample` algorithm bit-exactly (moderate, testable against fixtures), or re-freeze every draw as a new version. CLAUDE.md's rule that "the draw is an INPUT" (`gold-fixtures --names-from`) makes the first option cheap where it applies |
| torch RNG (Philox/MT) for noise masks | 28 `torch.Generator` and 31 `torch.randint` sites | Cannot be reproduced in practice. New runs, new lineage |
| `.pt` pickled checkpoints | `scmd/train/ckpt.py` | Convert once with a Python tool, or start over |
| `corpus_id` and evidence-id hashing | `scmd/common/ids.py` | Port bit-exactly; it is hashing over canonical JSON |
| Every `[m]` throughput, VRAM, MFU and loss pin | `schemas.MEASURED`, `gates.toml` | Re-measured as new rows, because no `[m]` figure is ever edited. `[S16]`/`[S18]`-style bands must be re-pinned under the new program |

## 6. Where the Core itself is not yet enough

LeanPrince2's doc.md already lists four open questions:

- composing tolerances along a plan;
- domains that depend on state;
- sealing the log;
- whether `Pressure.goal` should be a closed combinator language.

LeanDLLM adds four more:

1. **Statistical links.** `near` is a per-instruction `Bool`. LeanDLLM's verdicts are statistics over batches:
   pass@k with Wilson intervals, McNemar p-values, ±15% bands over bucketed series. The CLAUDE.md lesson "a
   per-step ratio of a rare class is noise" says these must not be judged per step. They fit only if one
   instruction is a whole evaluation or a whole bucket. That is a modelling choice the Core should name.
2. **Multi-day single instructions.** A training run is one input whose observable is a 263,800-step series.
   `replay` classifies it once, so the "nothing read `ptr_frac_gold`" failure (GAP-RUNS-016) needs the pressure to
   name the series, not just its endpoint.
3. **Concurrent Externals.** Up to seven fleet cards run at once. Each is its own External with its own log, so the Core can
   handle this, but only with a cross-External ordering for the ledger.
4. **Cross-pin models**, from §3.

## 7. Maturity, and a phased path

**The parts the port would stand on are young.**

| Project | State, read 2026-10-23 |
|---|---|
| LeanPrince2 | **No commits**; 17 untracked entries; Core 269 lines, dated 2026-10-18/19 |
| LeanPTX | 846 commits, head `7701cbeb` (2026-10-17). Its fp32 certified kernels are solid. The bf16 B5–B6 proofs are in progress. The node1 timing run failed after 2 of 28 cases on a harness bug, and its desktop FA2 rows are flagged unusable |
| LeanML | 509 commits, head `353db35` (2026-10-17). It has never trained on a GPU, and full-size training does not run even on CPU in compiled Lean |
| Prior study | `~/E2E_CERTIFICATION_ENGINE_FEASIBILITY.md` (2026-10-02): a ~10:1 proof-to-code ratio, 3–6 person-months for a first certificate, and advice against "a float-exact training loop" |

**Phases.** The person-month ranges are judgement, not measurement. Each gate is checkable.

| Phase | Work | Rough cost | Exit gate |
|---|---|---|---|
| **L0** | Commit and pin the LeanPrince2 Core in its own repo; settle the `import Lean` ruling (§2) | days | Core builds, `#print axioms` clean, pin recorded |
| **L1** | Governance as a Core client: `gates.toml` → `Pressure`s, `reports/*.json` → `Observation`s, scoreboard → `status`/`effectiveTier`, gap ledgers → `blame` | 1–2 PM | Re-derives every committed stage's status exactly as `scoreboard.py verify` does |
| **L2** | `common`, `data`, `tok`, the eval statistics, `report`, `pm`, `db`, `bench`, `cloud`, with a byte-parity harness against the Python outputs | 4–8 PM | Byte-identical shards (`corpus_id` equal) for corpus_v2, or a declared new version per §5 |
| **L3** | `scmd/lean` replaced in-process, on the scmdb precedent | 2–4 PM | Gold oracle 1.000 and S15's figures re-measured through the Lean verifier |
| **L4** | The GPU core | open-ended; 12+ PM if pursued | **Go/no-go**: (i) LeanML/LeanPTX run one end-to-end GPU training step of any model; (ii) a certified bf16 GEMM exists; (iii) a measured node1 pilot step within a pre-registered factor of 225.533 ms |

Until L4 passes, a Lean port is "Lean everywhere except the training step". In LeanPrince2 that is principle 6
read literally: the surface is built and the link recorded first, and the kernels come in as solutions when they
exist.

## 8. Decisions for the maintainer

1. **Must the `[m]` lineage continue?** If yes, L2 is bounded by bit-exact RNG and hashing, and L4 cannot run
   before the evaluation programme ends. If no, every pinned band is re-measured.
2. **Which Lean pin is the port's home?** It is v4.34.1 if LeanPTX and LeanPrince2 set it, but the corpus is at
   v4.31.0.
3. **Does the trusted core admit `import Lean`** for JSON and environment reading, or does that stay confined to
   one Observable module per client?
4. **Do the statistical gates belong in the Core** (a batch-`near` shape) or in a client?
5. **Is L4's go/no-go factor** 1.5×, 2× or something else? The project's own rule says to fix it before the first
   measurement.

## Sources

Read for this analysis, all read-only:

- this repo: `scmd/` (line counts), `spec/SCMDContracts.lean`, `tools/scoreboard.py:131-190`, `config/gates.toml`,
  `references/gpu/notes/precision.md:80-100`, `doc/pm-dashboard.md:64-90`, `CLAUDE.md`
- hyperlolipop:
  - `~/LeanPrince2/{README.md, Core/Core.lean, LP2/*}`
  - `~/lp-core-spike/print/doc.md`
  - `~/LeanPTX/docs/{BENCHMARKS.md, DESIGN.md}`
  - `~/LeanML/tests/claims/train-runs.txt`
- node1: `~/E2E_CERTIFICATION_ENGINE_FEASIBILITY.md`, `~/scmd-bench-constitution/README`, `~/flash-bench`,
  `~/.elan/toolchains/`
