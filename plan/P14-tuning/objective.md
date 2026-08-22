# P14 — hyperparameter and architecture tuning

**The phase that answers "which value" from this corpus instead of from the literature.**
`tools/sweep.py`'s own docstring states the situation it exists to end: *"'which architecture' has
been answered from the literature (Tier G, 206 entries) and never from this corpus."*

## What this phase owns

`tools/sweep.py` · `configs/micro.toml` · the `_OPTIONAL` schema surface in `scmd/train/run.py` ·
the search tier's use of `tools/measure/arch_bench.py`'s `Variant` mechanism · this directory.

## What it must not own, and why each is a refusal rather than an omission

- **Any block or row in `config/gates.toml`.** A sweep RANKS; it cannot satisfy a
  `required_measurement`. `configs/micro.toml` runs at the `micro` tier, which
  `config/hosts/node1.toml:51` does **not** allow — the tier is structurally ungateable, and that is
  the mechanism, not a promise. An empty `git diff config/gates.toml` across this phase is one of
  its own checks.
- **`configs/pilot40m.toml` and `configs/ar40m.toml`, including `ckpt.retain`.** They are the
  finished arms' provenance; `config_hash` is in `IMMUTABLE_PROVENANCE` and
  `tests/fixtures/r4_prereg.json` describes them. Nothing here moves either file while R4 is
  undecided.
- **The sampler axis.** `plan/P8-gate/sampler-screen.md` pre-registered it on 2026-08-09 and owns
  F1/F2/F3, the failure buckets and the promotion rules. P10 cites it and does not restate it. Where
  the two could collide — a sampler variant changing a held-out number this phase ranks on — P8's
  screen wins, because its rule was committed first.

## The axis grouping, and why the first sweep batch was mis-specified

**An axis is rankable by a short equal-step screen only if its effect lives in the transient.**

| group | axes | short screen? | why |
|---|---|---|---|
| early / middle | peak LR, warmup, β₂, ε, `clip_norm` | **yes**, once the schedule completes | the effect *is* the transient |
| late / repetition | weight decay, dropout, EMA decay, schedule shape, epochs | **no** | wd anneals with the cosine (F-8); EMA's ~1,000-step horizon is shorter than the 2,638-step epoch (F-6); dropout's sign flips *under repetition* (F-1, `xue2023repeat`) |

`BATCHES["wd"]` sits in the second group and was written as a short screen. At 4,000 steps of a
263,800-step coupled cosine, weight decay has done essentially nothing. **That batch cannot answer
its own question at its own budget** — the single most important structural correction this phase
makes.

## The prerequisite, and it is not optional

**GAP-RUNS-019.** `total_steps = steps_per_epoch × epochs` is a config property
(`scmd/train/run.py:415`) that `--steps` never touches (`run.py:1330`), so every arm of both
committed sweep batches ended at **≥ 99.98% of its peak LR** and S16's 3e-4-vs-6e-4 smoke has the
same defect. Until `optim.schedule_total_steps` exists, **no batch on the LR, warmup or schedule
axes can be interpreted**, and the two committed rankings are retired as inputs to any decision.
Reading: `doc/training-retrospective.md` §5.

## The selection rule

**Committed here before any batch it governs runs.** `tools/sweep.py` sha256s this file and stamps
`selection_rule_sha` into every artifact, so pre-registration is a property of the record rather than
of the order someone remembers doing things — the mechanism `plan/P8-gate/sampler-screen.md` uses,
and the hole WR-71 records in R4's own pre-registration, which holds by timestamp only.

1. **Held-out NELBO may SHORTLIST. It may never CHOOSE.** `tay2022scale`'s inversion — a 143M
   encoder-scaled model beating a 223M one downstream *on the worse pre-training loss* — is why.
   This is F-4.
2. **A Δ smaller than the measured seed-noise floor is not a ranking.** It is reported as
   "unresolved at this budget", and the batch either grows seeds or is abandoned. The floor is
   measured before any batch is read, by three identical-config arms at seeds 0/1/2.
   `wang2026blockwise` reports frequent optimisation failures at 4M–134M — MICRO's band — on 8 seeds.
3. **The two estimators never share an axis.** `mdlm_selfnorm_tgrid_v1` and `ar_nll_allpos_v1` are
   different estimands; every comparison is *within* one arm type.
4. **pass@1 is unavailable at MICRO and that is where the phase's real cost lives.** The ambient
   zero-parameter floor is 0.2650 and the 47.2M pilot scores 0.10750, so an 11.1M model's pass@1
   measures `by aesop`. The terminal objective is structurally out of reach at the search tier, which
   makes the shortlist→confirm boundary — one pilot-tier run per promoted candidate — the expensive
   step, not the sweep.
5. **Choosing a configuration after seeing which wins is fine. Choosing a THRESHOLD that way is
   WR-20's move and is refused.**
6. **A pilot-tier confirmation is read on the ambient-decomposed slice** (`doc/pass1-audit.md`:
   0.34434 on the 53 floor-reachable targets against 0.01701 on the other 147). A 2 pp margin against
   a 26.5 pp floor is not the same instrument as a 2 pp margin against zero.

## Order

0. Plumbing — `_OPTIONAL`, `schedule_total_steps`, `betas`/`eps`, `dropout_dec`, paired ranking,
   the `--out` and run-id bugs. CPU, no GPU.
1. **The seed-noise floor.** Nothing below is interpretable without it.
2. The screen, schedule-complete: LR (extended upward — the previous winner was at the grid edge)
   and warmup × β₂ **together**, because `ma2021warmup`'s rule couples them and sweeping them
   separately is what produced the 50× inconsistency.
3. The faithful C2 miniature — the late/repetition axes, which need a corpus subsample so that ~100
   passes over a scaled corpus is the regime being measured.
4. Architecture, and only after the optimizer is settled: ranking architectures under a mis-tuned
   optimizer ranks the optimizer.

## Host

**Laptop-only for stages 0–4**, by construction: `micro` is in `config/hosts/hyperlolipop.toml:61`'s
`tiers_allowed` and not in node1's. This phase therefore does **not** contend with node1's hardware
diagnosis (`plan/TO-PLAN.md` §5) or with the `s17-gate` build (§7). Its pilot-tier confirmation does,
and waits for both.
