# P12 — grounding

**Whitepaper.** §6 (the reverse process the env wraps; the sampler this phase makes trainable),
§9 (verification semantics the reward inherits), §10 R5 (generation-order risk — the axis a
trained planner directly addresses), §11 (the Lean-reward finetuning step this phase is the
first concrete instance of — `plan/plan.md` Track B's "post-P9 finetuning" pointer, arriving
early because the reward needs no substrate fork: it verifies in the true prefix environment,
exactly as R4's arms did).

**Decision.** `plan/plan.md`, "The 2026-08-11 executive decision — R4 retired, method-first",
point 5 and priority 2. Environment spec and baseline policy are the maintainer's, verbatim, in
`P12-rl/objective.md`.

**References already curated** (keys in `references/scmd.bib`; notes in `references/notes/`):

| key | why here |
|---|---|
| `liu2025ddpd` | THE mechanism: planner/denoiser factorisation; masked diffusion = fixed planner (Remark 3.2). `[S23]`'s parity gate is this identity as a test |
| `peng2025pathplanning` | P2 — the general unmask+remask family; the shipped sampler is its remasking-disabled special case (`doc/techreport/sections/04-objective.tex`) |
| `wang2025remdm` | remasking diffusion — the action space's other half |
| `frkovic2026remasking` | the negative control: preservation bias (caveat 1) |
| `olausson2026twotemperatures` | confidence ordering maximises pass@1, flattens pass@k — the fixed planner's known failure mode, i.e. what a trained planner has room to beat at pass@32 |
| `schiff2025guidance` | guidance mechanisms on the same seam |
| `nie2025llada` / `wu2025fastdllm` | sampling schedules and parallel decoding context |
| `zhong2026parallelism` | AFP/τ — order statistics for reading what a trained planner changes |
| `ren2025deepseekproverv2` | RL on verifiable proof rewards at scale — the precedent lane |

**Owed to `references/` by this phase's first commit** (citation hygiene: archived PDF, verbatim
quotes in a note, `scmd.bib` + INDEX rows — the maintainer's four citations from the decision):

| arXiv id | cited for |
|---|---|
| 2602.23783 | lightweight sampler improvement (decision point 5, first link) |
| 2512.09106 | lightweight sampler improvement (second link) |
| 2604.08564 | lightweight sampler improvement (third link) |
| 2508.15487 | sampler-aware training |

GRPO itself has no archived note — the two prior mentions in the tree are rejections from the
pretraining tier (`references/.staging/`), which rejected it as a pretraining *objective*, not
as a finetuning method; the S23 commit that implements the trainer adds the proper source.
GFN/GFlowNet: zero prior art in the tree — the trajectory-balance source lands with the
implementation.

**Code seams already in hand.**
- `scmd/model/sample.py` — `ConfidenceSampler.sample()` (the loop), `_quota`, `_topk_mask`,
  `StepRecord` (the read-only trace M9 flips), `masked_logits`, `preservation_bias`.
- `scmd/eval/variants.py` — the knobs/combinations design rule M9 must respect.
- `scmd/model/repair.py` — verifier-guided remasking (`RepairLoop`), unwired (GAP-M7-004): the
  one existing remask mechanism; M9's env subsumes its span-remask as an action pattern.
- `scmd/train/loop.py` — `Trainer` with `LossFn`/`MakeBatch` Protocols (a trainer plugs in
  without touching the class); `scmd/train/ckpt.py` — resumable load of `s17-pilot40m-scmd`.
- `tools/measure/verify_pool.py` — the pooled reward engine (196× inline; 8-worker cap).
- `scmd/eval/harness.py` — `VerifyFn` / `lean_verifier` (online reward seam), `EvalHarness`
  (the before/after pass@32 measurement path), `scmd/eval/passk.py`.
- Fixtures: sampler traces (parity), the 200-target gold-oracle set (reward agreement),
  `stageA-names.jsonl` (S24's targets), `tests/fixtures/ambient_baseline.json` (strata).

**Gap ledger.** None open against this phase at creation. GAP-M7-004 (repair unwired) is
adjacent and stays M7's; GAP-M3-005 (the pad-commit decoder defect) directly shapes what a
trained policy can exploit — its disclosure counters are already pre-registered in
`[S17.thresholds]` and the S24 report reads them.

**Re-derivation.** S23's rows re-derive from fixtures on any host (`unit`/`cpu` tiers, no Lean,
no GPU); S24's need node1. Until the reports exist the phase carries no `[m]` figure.
