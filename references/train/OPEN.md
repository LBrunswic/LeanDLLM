# Training knowledge base — open questions

What this pass could not settle, in the order a stage is likely to hit it. Same rule as the other
three ledgers: **unresolved is a result, an absent row is not.** A question is closed by being
ANSWERED IN PLACE — a `> **ANSWERED …**` block above the original text — never by deleting the row.

---

## T-1. Six fixtures carry this project's training evidence and NOTHING writes them

`heldout_curves.json`, `r4_pilot_arm_comparison.json`, `pass1_host_reproducibility.json`,
`corpus_shape.json`, `ambient_baseline.json`, `holdout_contamination.json`. Each is read by a unit
test that recomputes its claims; `grep -rn` over `tools/ scmd/ Makefile` finds **no producer for any
of them**. They were copied in by hand.

`train_probes.py` narrows this rather than closing it: the probes now DIGEST those bytes, so a
silent edit is visible. What is still missing is the path from `$data_root` to the fixture — the
step that would let someone regenerate one from the run that produced it.

**How to settle:** an emitter per fixture under `tools/measure/`, or an explicit note in each saying
which command produced it and on which host. Until then `references/STATUS.md` grades every training
claim **A**, not **M**, and that grade is accurate.

## T-2. Does the 7.375 pp arm gap survive repair of GAP-M3-005?

**The cheapest high-value measurement in the project: one re-sample, no retrain.** 194 of 800 SCMD
draws are dead before Lean by construction and none succeeds; the AR arm has zero. On this draw, if
those scored at the arm's own unspliced rate the gap closes by roughly half.

**Consumer: R4.** **How to settle:** it is `plan/P8-gate/sampler-screen.md`'s Stage 2, already
pre-registered — this row exists so the training KB records that its own headline is provisional on
a decoder fix, not so that P10 takes the work.

## T-3. `[S17]`'s six required measurements have no implementation

Named in [measurement-inventory](notes/measurement-inventory.md). Priced at a day of CPU work by
`plan/TO-PLAN.md` §7. **The critical path**, and nothing in this KB substitutes for it: a KB records
what happened, and a gate decides.

## T-4. No hyperparameter on this corpus has ever been chosen by a search

The register's column 5 is empty almost everywhere. **What is the smallest search that would change a
shipped value?** `smith2017lrrange`'s range test is the cheapest candidate — minutes, one arm — and
it bears on the 2–10× peak-LR discrepancy `references/INDEX.md`'s coverage matrix records.

**Consumer:** `tools/sweep.py`, `plan/P10-tuning/`. **Blocked until 2026-08-09** by GAP-RUNS-013 and
by four axes being unreachable from any config; both are now repaired, so this is runnable.

## T-5. The AR arm's best-epoch checkpoint covers MORE theorems and scores LOWER

Epoch 8: 0.15375, **47 targets ever solved**, 2.62 successes per solved target. Epoch 100: 0.18125,
**41 targets**, 3.54 per target. Paired ep8-vs-ep100 is b = 16 / c = 10, p = 0.3269 — not
distinguishable, so neither is "better".

**pass@1 at n = 4 conflates coverage with consistency**, and across one arm's own checkpoints they
move in opposite directions. Scoring artefact or a real length effect? Unsettled, and it bears on
which checkpoint R4 should read.

## T-6. Is `p_tac = 0.5` supported by anything?

Specified at 0.5, ships at **0.0** because `collate` emits no `spans` (GAP-M5-007), so it has never
run at its specified value. `references/OPEN.md` **R-4**: no external support and no internal
measurement — the rarest combination in the library.

## T-7. No protocol exists for sweeping sampler hyperparameters under a verified-pass@1 objective

The MECHANISM literature is rich (Tier G.3: steps, temperature, remasking, ordering) and Tier G.5
covers the statistics. What is missing is a joint protocol. `plan/P8-gate/sampler-screen.md` is the
first one this project has written; whether it generalises past F1/F2/F3 is open.

Note the standing trap: **T = 0.7 has never been swept in either direction**, it is a pre-registered
protocol constant, and moving it after seeing a pass@k is WR-20's move. A sweep must be declared as
its own report-only measurement first — and it must run on BOTH arms or it unmatches the pair.

## T-8. What does cross-host nondeterminism bound, and is it enough for a cross-host R4?

A byte-identical checkpoint scored on two hosts disagrees on **11 of 200 targets**; the headline moves
0.375 pp; the McNemar null control is p = 0.5488 (GAP-M7-008, `pass1_host_reproducibility.json`).

**Extended to LOSS, 2026-08-09, and this half is new.** Nothing had measured cross-host
nondeterminism on the held-out loss — only on pass@1. Building
`tests/unit/test_measure_train_kb.py` measured it as a side effect: under an **identical
`design_sha`** (same 24,029 rows, same corruptions drawn once, same deterministic t-grid), the same
checkpoint scored on `hyperlolipop` and on `node1` differs by **~7e-7 relative** — 0.5000669600 vs
0.500066588 at epoch 1, and the same order at epochs 2 and 3, which are the only three the laptop
holds.

**That is small in the direction that matters**: ~300× below the late-window slope
[learning-curves](notes/learning-curves.md) argues from (1.2447e-04 per epoch), so no conclusion in
this KB is exposed to it. It is now an asserted property rather than a footnote —
`test_cross_host_disagreement_stays_far_below_what_the_kb_argues_from` keeps two orders of margin,
and goes red if the curve ever starts measuring the host.

Small against a 7.375 pp gap — and **the draw path is unseeded**, so this bounds one realisation
rather than the mechanism. If R4's campaign ever splits across hosts it needs an answer, and the
cheap fix (a seeded, device-routed generator on the draw path) is already named in
`plan/TO-PLAN.md` §2's follow-ups.

---

## Deliberately NOT in this KB

- **The card.** `references/gpu/` owns it, including the 2026-08-07 fault (finding 24, G-11).
  [run-mechanics](notes/run-mechanics.md) links it and does not restate it.
- **The sampler axis.** `plan/P8-gate/sampler-screen.md` pre-registered it first and owns F1/F2/F3.
- **The literature.** `references/` owns every external claim; a note here cites a bib key.
