# P12 — rl · M9 `scmd.rl`

**This document is authoritative.** It is the plan text S23/S24 are audited against.

> **Objective.** The denoising strategy is **trainable against Lean's verifiable reward**: an
> environment whose fixed policy reproduces `ConfidenceSampler` exactly, a reward adapter that
> agrees with S3's gold oracle, a shallow-CNN policy baseline, and **both** trainers —
> GRPO-style group-relative and GFN trajectory-balance — behind one policy interface; then a
> policy-only smoke finetune on the pilot checkpoint with its pass@32 delta pre-registered.
>
> **Stages:** S23 (module), S24 (smoke finetune) · **Depends on:** P4, P5, P7 + the
> `s17-pilot40m-scmd` terminal checkpoint · **State:** not started · **Priority 2** of the
> 2026-08-11 executive decision.

## What this phase is for

The 2026-08-11 decision's point 5, in the maintainer's words: the sampler is very naive, and
because Lean provides a **verifiable reward**, the denoising strategy — or the whole model — can
be finetuned with GRPO-style RL or GFN objectives. The environment spec is the maintainer's,
verbatim: **observable = logits/probabilities; action = token to demask/remask.** The module
must support a **simple trainable denoising policy — say, a shallow CNN on logits with
max-pooling.**

The mechanism already has a name in the curated literature: DDPD (`liu2025ddpd`) factors
generation into a *planner* (which position to work on) and a *denoiser* (what to write there),
and observes that masked diffusion is the **fixed-planner special case**. SCMD's
`ConfidenceSampler` IS that fixed planner — confidence-argmax with a per-step quota. This phase
makes the planner a policy.

## Module contract — M9 `scmd/rl/`

**Owns:**
- **The environment**: a wrapper around the `ConfidenceSampler.sample()` seam. State =
  per-position logits/probabilities from `model.decode`, the mask state, and the step index;
  action = the take/remask decision per position (today: `_topk_mask` over confidence — the
  fixed policy; under M9: the policy's output). `StepRecord`'s docstring says "nothing the trace
  records feeds back into the sampling decision" — M9 is exactly that wire, flipped, behind an
  interface.
- **The policy interface + baseline**: policy(observable) → per-position action scores. The
  baseline is the decision's shallow CNN on logits with max-pooling; anything larger is a later
  decision measured against it.
- **Two trainers, one interface** (decision 2026-08-11: both from day one): a **GRPO-style**
  group-relative policy gradient — n draws per target form the group, the verified binary reward
  centred within the group, no value network; and a **GFN trajectory-balance** objective over
  denoising orders — the trajectory is the demask/remask sequence, terminal reward the verified
  verdict. One rollout format feeds both.
- **The reward adapter**: offline via the pooled verifier (`tools/measure/verify_pool.py` —
  8 workers on node1, the S15 figure), online via the `VerifyFn` seam (`scmd/eval/harness.py`'s
  `lean_verifier`). The adapter returns the S3 verifier's verdict, nothing softer; shaped or
  partial rewards are a later stage's pre-registered decision, not a default.
- **Both finetuning depths**: policy-only (model frozen) and whole-model. S24 runs policy-only.

**Must NOT own:**
- **Sampler knobs.** `SamplerConfig` and its semantics stay in `scmd/model/sample.py`;
  experiment combinations stay in `scmd/eval/variants.py` (that file's header carries the design
  rule: knobs there, combinations here — R4's critical-path table must not grow unregistered
  rows, and retirement did not retire the rule).
- **Lean.** M9 never spawns `lake`/`lean`/`repl` — rewards arrive through M1's pool or the
  injected `VerifyFn`, the same seam M7 uses (`nearmiss.py` precedent: ask `scmd.lean.pool` for
  sessions, never spawn).
- **Anything a gate reads**, until a stage emits it: like M8, M9 writes no gate input except
  through its own `[S23]`/`[S24]` reports.

**Import direction:** M9 imports M3 (model, sampler), M5 (trainer, checkpoints, metric store)
and M7's interfaces; nothing imports M9.

## Deliverables

| stage | item | what closes it |
|---|---|---|
| S23 | env | `rl.env_parity_frac` = 1.0 — the env under the fixed confidence-policy reproduces `ConfidenceSampler`'s trajectory id-for-id over the committed sampler fixtures, both schedule domains (the DDPD fixed-planner identity as a test) |
| S23 | reward adapter | `rl.reward_oracle_agreement` = 1.0 over the 200-target gold-oracle fixture (S15's repaired set) |
| S23 | policy baseline | the shallow CNN, param count and forward overhead report-only |
| S23 | both trainers | unit/cpu-tier tested on synthetic rewards; a real-source seam test per the S16 dtype lesson (one test must cross the synthetic/real boundary) |
| S24 | the smoke finetune | policy-only on `s17-pilot40m-scmd` step 263,800; `rl.policy_pass32_delta_pp` measured on the 200 pinned targets under the pre-registered protocol in `[S24.thresholds]` — no success bar, the DELTA is the deliverable whichever sign it lands |

## Decisions already taken

- **Both trainers from day one** (maintainer, 2026-08-11) — the interface is proven general
  immediately rather than retrofitted.
- **Policy-only first** (S24): the pretrained model is the asset; a whole-model finetune is
  decided against S24's measured delta, not before it.
- **No success bar on the delta**: pre-registered in `[S24.thresholds]` — a negative delta on an
  honest protocol is the result "the naive sampler is not the bottleneck", worth exactly as much
  as a positive one.
- **RL-finetuned figures are a new method class.** They are never quoted as the pretrained
  model's numbers; every figure names its policy and trainer. (The R4 matched-pair rule is moot
  post-retirement, but its point — a sampler change is a method change — survives it.)
