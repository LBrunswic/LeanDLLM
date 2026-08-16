# P11 — caveats

Numbered, each with mechanism, cost and rule. Primary sources named per entry.

**1 · A v3 figure quoted beside a v2 figure is a gate violation, not a footnote.**
`AMBIENT_VERSION` 1 → 2 changes `A`, which changes which dependencies exist, which changes the
task. `[S21]`'s ambient block states it as a gate and `scmd/common/ids.py` folds the version into
`corpus_id` so the incomparability is mechanical. This includes the S17 arms: nothing this phase
measures "beats" or "loses to" anything trained on `9831f3a0501bc66a`. Rule: every S22 number is
reported with its `corpus_id`, and no sentence compares across ambient versions.
(Source: `config/gates.toml` `[S21.thresholds]`; `scmd/lean/ambient.py`.)

**2 · The throughput pins do not exist yet, on purpose — do not start without them.**
`[S22.thresholds]` deliberately omits the run-shape rows; the S21e freeze commit adds them with
the derivation shown, `[S18]`-style, because a bigger corpus lowers `epochs_per_day` against a
±10–15% band (the GAP-RUNS-004 coupling, seen in the other direction when the hold-out made the
epoch smaller). Starting the run before the freeze commit lands them means running against no
band, which is how a 20% regression ships unnoticed for four days.
(Source: `[S21.thresholds]`'s closing block; pre-registration table rows 13–14.)

**3 · The realised two-source pilot shard SHRANK, and the repair is S21e's, not this phase's.**
corpus_v3_pilot is 192,272 examples against v2's 192,836 — the widened boundary made ~4,286
Batteries-declared names premises whose types the 74 CoreM-floor files cannot render, so whole
blocks drop while `sufficiency_frac` still reads 1.0. The "+60%" in the decision's framing is
S19's projection over all 78 admitted sources (a lexical declaration-head **floor** of +68.9%),
not a property of the pilot shard. If S21d/S21e land a shard that is not meaningfully larger
than v2, the expectation this phase tests is weakened and the report must say so rather than
quietly proceed. (Source: `plan/P10-corpus/caveats.md` §17; `reports/S19-M2-dataset.md`.)

**"Meaningfully larger" now has a number and a consequence, and this phase no longer has to enforce
it (2026-08-11).** `[S21.thresholds].yield_refuse_below = 1.25` REFUSES the freeze below 1.25 ×
corpus_v2's 192,836, so a shard that is not materially bigger never reaches `ambient_version = 2`
and `[S22].do_not_proceed_if` stops this phase at its first clause. The disclosure obligation in the
sentence above is unchanged and still binds in the middle band (1.25–1.50), where the freeze
proceeds and the report states the shortfall.

**And the pilot's shrink is the WORST case, not a per-source rate** — the correction that arrived
with the ladder. mathlib rows were lost because a mathlib block can cite a Batteries name, which it
can do only because batteries is one of mathlib's own dependencies; **just 2 of the 77 admitted
sources are** (batteries, aesop), and every other is downstream and cannot take mathlib rows away.
Do not read −564 as something that happens 77 times. (Source: `plan/P10-corpus/caveats.md` §17.)

**4 · pass@32 needs draws, and draws need the sampling budget priced before launch.**
The pass@256 study cost 3.4 h sampling + 19 min verification for 200 targets × 256 draws × 2
variants on node1. At n = 32 the eval is cheap; what is not cheap is re-drawing because the
protocol was under-specified. Rule: seed, temperature, steps, target set and n are written into
the queue header before the run, `stageA-names.jsonl`-style — the draw is an input.
(Source: `doc/pass256-audit.md`; the gold-oracle draw lesson, `CLAUDE.md`.)

**5 · The ambient floor must be re-measured under ambient v2 before it is quoted.**
GAP-M7-007's 53/200 was measured with mathlib's ambient set. The eval environment does not
change (caveat 1 is about training), but the floor decomposition (reachable vs hard strata) is
part of the headline's honest reading and carries over only after the same 15-tactic battery is
re-run against the same 200 targets — cheap, deterministic, and the stratum sizes may not move
at all; the point is to measure rather than inherit.
(Source: `tests/fixtures/ambient_baseline.json`; `doc/pass1-audit.md`.)

**6 · One card, three claimants.** P11's run, P12's S24 smoke, and S18 all need the GPU; the
flock refuses concurrency rather than queueing it. Priority order is 2026-08-11's: P11 first,
S18 last, S24 slotted at a boundary. S23 (CPU) and Track B REPL work coexist with the run —
that is what S12's core split was designed for. (Source: `plan/plan.md`'s decision section;
`scmd/pm/supervisor.py`'s one-at-a-time rule.)

## Do / don't, condensed

| do | don't |
|---|---|
| wait for the S21e freeze commit's throughput rows | start against no band |
| report every figure with its `corpus_id` | compare v3 to v2, ever |
| pre-register the draw (seed, n, T, steps, targets) in the queue header | re-draw after seeing a number |
| re-measure the ambient floor under the frozen corpus | inherit 53/200 |
| land F-17 (`resolve_device`) before launch | trust a silent CPU fallback for a multi-day run |
