# P9 — main run · runs

> **Objective.** Train and evaluate main-150M, and report pass@1 against the 43.0% LeanHammer
> calibration line **with both of §9's qualifications attached**.
>
> **Stage:** S18 · **Depends on:** ~~P8 **passed** — no exceptions~~ **REPLACED**: the 2026-08-11
> executive decision retiring R4 (`config/gates.toml` pre-registration row 16) and the 2026-08-12
> sequencing reversal (row 18) authorised the run · **State:** the RUN IS COMPLETE — `s18-main150m`,
> 2026-08-12 17:00 → 2026-08-16 12:59:47 UTC on node1, 100 epochs / 263,800 steps, terminal
> checkpoint step 263,800; its **evaluation campaign is in flight** (pre-registered at
> `tests/fixtures/main150m_eval_prereg.json`, queue `plan/queue/2026-08-16-node1-main150m-eval.toml`)
> and **the S18 report is owed** — no `reports/S18-*.json` yet, so nothing here is a computed verdict

This was the 3.96-day spend (2.4 days was its `Lp = 32` figure). It was written to exist only if R4
passed; R4 was retired instead, and the run went first on the card while P10's corpus_v3 freeze
stayed CPU/REPL work (row 18). Two of the three measurement limbs were read before the spend and
passed; the third — `peak_vram_gb_max` — **fired at step 2 and the row ships RED by decision**
(GAP-RUNS-015, `reports/gaps/S18.json`): the pin derived a training peak from a bench that never
allocates optimizer state, and the bar is not moved after the run it governs.

---

## S18 — main-150M, 100 epochs, EMA, full eval

**Builds.** Nothing. This is a run, and its deliverable is a report.

**Exit criteria.**

- **25.28 epochs/day ± 10%** — re-pinned three times; the third (2026-08-05) is GAP-RUNS-004's
  hold-out shrinking the epoch to 168,807 rows, not a throughput change. The escape clause on the
  original pin ("*or the
  re-measured value if `Lp` moved, which it has*") fired and P4 took it on 2026-08-03 (41.9 → 16.2);
  then on 2026-08-04 the adopted stack (`[perf].compile_model` + `[perf].flex_cross_attention`,
  1.370× on this tier) took it to **22.13**, `[d]` from S9's 161.995 ms at micro-8. Was 41.9 at
  `Lp = 32`.
- **4.52 days wall clock.** *(6.19 days was this tier's unoptimised `Lp = 80` figure; 2.39 days was
  its `Lp = 32` figure and is now **pilot-40M's** at `Lp = 80` — the same number one tier down. Do
  not read any of the three off an older sentence without its `Lp` and its stack.)*
- VRAM within the re-pinned cap (**13.870**, was 14.863 unoptimised), **at micro-batch 8** — 16 and
  32 both OOM'd at P4, and `configs/main150m.toml` moved to 8 × 8 for the same 64 effective on
  2026-08-04 (WORK_REVIEW WR-61). The adopted stack returned 0.90 GB but the split is unchanged:
  timing at the ladder's free micro-16 would pin a configuration nothing runs.
- pass@1 reported against the **43.0%** LeanHammer calibration line, **carrying §9's two
  qualifications**.

---

## The two qualifications, and why they are not optional

**43.0% is an upper bound, not a realised score.** Quoting it as a target implies a comparison that
was never made.

**Its premises are kernel-level; ours are source-level.** The gap between those is not a detail —
`references/lean/notes/sufficiency-source-vs-kernel.md` measures it: a `simp` proof whose source
names **zero** premises consumes **16** constants, and the default simp set is **97,393 lemmas**,
27% of the premise universe, reachable by one admissible token without occupying a `BASE` slot. That
is **R7**, and it means the two numbers are counting different things.

A report that puts our pass@1 next to 43.0% without both sentences is making a comparison the
evidence does not support.

---

## What "done" means for this phase

The run finishing is not the deliverable. The deliverable is:

- a committed `reports/S18-*.{json,md}` re-deriving at `EXIT=0`;
- the full `n = 64` campaign across all three splits;
- the five §9 ablations, each run on both arms and reported as pairs;
- the frozen dashboard for the run (`freeze()` → `report.html` + `report.md` + `manifest.json` +
  `metrics-summary.csv`), verified by re-render-and-diff;
- the whitepaper's remaining v1.2 amendments that ride with a measurement this run produces.

---

## Before starting: the preflight chain

Every link runs before any GPU time is spent, and `scmd.eval.cli oracle` is the load-bearing one.

```bash
python -m scmd.lean.cli selfcheck --with-lean
python -m scmd.tok.cli verify --holdout
python -m scmd.data.cli stats --shards $SCMD_DATA/shards/<corpus_id>
python -m scmd.model.cli invariance --tier pilot --dtype fp64,fp32,bf16
python -m scmd.eval.cli oracle --n 200                 # must be 1.000
python -m scmd.train.run --config configs/smoke.toml --steps 200
python -m scmd.report.cli freeze --run <run_id> && python -m scmd.report.cli verify reports/runs/<run_id>
```

**Live** (`ssh -N -L 8787:127.0.0.1:8787 node1`): watch `tok/s` and `mfu` against §5.4's reference
line, `vram_peak_gb`, `grad_norm` past warm-up, `loss_by_t[0]`, and `ptr_frac_pred` vs
`ptr_frac_gold`.

> A run whose MFU sits below the `[m]` reference line is an **environment** problem, and finding that
> in hour 1 rather than hour 21 is the entire point of drawing the line.

---

## S30/S31 addendum (2026-08-21): what the campaign must leave behind

Whichever way the measurements land, the campaign's deliverable is four paired measurements on one
host against one same-code control: control vs telescope-channel arm vs library-graph arm vs the
combination, each with held-out pointer MRR (the mechanism key, powered) and verified pass@k (the
adoption key, its MDE stated in `[S31]`'s clause rather than implied). A refuted transfer — every
channel arm's MRR delta ≤ 0 at the screen — is a valid terminal state: [S31] does not start and
the negative is the report. What this phase must NOT do: move any frozen artifact, draw a
target-row dependency edge, or compare an arm drawn off-node1 against one drawn on it
(GAP-M7-008).
