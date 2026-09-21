# [S34]'s three pilot arms, evaluated — and why their aggregate pass@k is the wrong number to read

**2026-09-03 · ws-rtx4090 (draws) + node1 (Lean) · NOT A GATED MEASUREMENT.**
Every figure here is `[m]` on the host named beside it. No `gpu24` attestation, no throughput,
MFU or peak-VRAM claim, and nothing here may be read into `[S9]`/`[S16]` or whitepaper §5.4.

## What ran

`[S34.promotion]` authorised three 100-epoch arms. All three finished on `ws-rtx4090`
(263,800 steps, rc 0, epoch 99):

| run | tier | params | corpus_id | seed |
|---|---|---:|---|---:|
| `s34-pilot-cdepth-tok` | `pilot` | 47,215,617 | `759c40ca…` | 0 |
| `s34-pilot-cdepth-dual` | `pilot_dual` | 47,740,417 | `759c40ca…` | 0 |
| `s34-pilot-d8-dual` | `pilot_dual` | 47,740,417 | `6f051bb6…` | 0 |

`s34-pilot-d8-dual`'s single-stream twin is `s32-d8-screen` (pilot-40M + d8, the run
`[S34.promotion]`'s budget pins were derived from). It already had a 200×64 draw — on
`ws-rtx5080-bottom` — and reading that across hosts is what `[S34]` forbids: *"THE ARMS AND THEIR
TWINS DRAW ON ONE CARD OR THE DELTAS ARE VOID"* (GAP-M7-008 flips 11/200 targets on an identical
checkpoint across hosts). The stanza's own remedy is to re-run the twin on the card, so it was
**re-drawn on `ws-rtx4090`**. The 5080 draw is untouched and is not compared to these.

### The pairs are single-variable contrasts, checked rather than assumed

Within each pair the two arms share `shard`, `tokenizer`, training `seed` (0) and epoch (99), and
differ only in `model_tier`. The dual arms carry exactly **+524,800 parameters (+1.11%)** — the
figure `[S34.promotion]` predicted for the two key projections and the fallback vector. **The dual
arm loses on aggregate while carrying MORE parameters**, which strengthens the negative rather than
explaining it away.

All four draws share one protocol, taken from `draw-s32-d8`'s own provenance rather than chosen:
`--at-step 263800` (`[S34.promotion].pilot_draw_at_step`, pre-registered before any arm drew),
200 targets, 64 draws, `T = 0.7`, 32 steps, `--seed 0 --per-draw-seed` (common random numbers),
variant `baseline`. Verified on node1 at 8 workers — never 16, the S15 cliff — 51,200 verdicts,
**0 verdict conflicts** across all four arms.

### The gold control passes, so none of this is void

`[S34.promotion].gold_control_min = 0.90`: below it *"the eval's decode is not reading that
checkpoint's ids and every number downstream is void"*. All four arms read **0.92**, with
byte-identical breakdowns (368 ok / 24 inadmissible / 6 incorrect / 2 error, of 400). The
identity is the expected signature, not a coincidence: `_GoldSampler` replaces the sampler, so the
control measures the harness and the shard, not the checkpoint.

## The aggregate

| pair | arm | p@1 | p@8 | p@32 | p@n | ever solved |
|---|---|---:|---:|---:|---:|---:|
| cdepth | `-tok` | 0.10859 | 0.14430 | 0.16783 | 0.18000 | 36 |
| cdepth | `-dual` | 0.08656 | 0.12211 | 0.13615 | 0.14500 | 29 |
| d8 | `-tok` (re-draw) | 0.09750 | 0.15408 | 0.18847 | 0.20000 | 40 |
| d8 | `-dual` | 0.09062 | 0.13957 | 0.17788 | 0.20000 | 40 |

Read alone this says: the dual readout does not transfer to pilot scale. That reading is wrong,
and the stratification is what shows it.

## The stratification, which is the finding

`doc/pass1-audit.md` / GAP-M7-007: a ZERO-PARAMETER policy — one tactic word — closes **53 of these
200 targets**, because a one-word tactic is a single atom at a tactic head, `verify.py:536`'s
`_challengeable` defers it, and it reaches the 97,393-lemma default simp set without occupying a
`BASE` slot. Splitting on `tests/fixtures/ambient_baseline.json`'s `reachable_decls`:

| pair | stratum | n | both / tok-only / dual-only | McNemar p | pass@32 tok → dual (Δ) |
|---|---|---:|---|---:|---|
| cdepth | ALL | 200 | 27 / 9 / 2 | 0.065430 | 0.167833 → 0.136149 (−0.031684) |
| cdepth | reachable | 53 | 24 / 9 / 2 | 0.065430 | 0.586182 → 0.466600 (**−0.119582**) |
| cdepth | complement | 147 | 3 / 0 / 0 | 1.000000 | 0.017000 → 0.017006 (+0.000007) |
| d8 | ALL | 200 | 31 / 9 / 9 | 1.000000 | 0.188474 → 0.177877 (−0.010597) |
| d8 | reachable | 53 | 27 / 8 / 4 | 0.387695 | 0.621760 → 0.535453 (**−0.086307**) |
| d8 | complement | 147 | 4 / 1 / 5 | 0.218750 | 0.032255 → 0.048955 (**+0.016700**) |

Three things follow, in order of how much they should change what anyone does next.

**1. The aggregate is measuring ambient-tactic emission, not proving.** On cdepth, *every one* of
the eleven discordant pairs is in the reachable 53; the complement has **zero** discordant pairs and
the two arms solve the same three targets. The aggregate McNemar p (0.065430) is *identical* to the
reachable stratum's — the arithmetic confirming there is nothing else in it.

**2. On d8 the aggregate INVERTS the sign of the proving stratum.** Aggregate: dual worse by
1.06 pp, with discordant cells 9/9 — a perfect tie carrying no information. Complement: dual solves
**9 targets against 5** and is better by 1.67 pp, a ~52% relative gain on the stratum the
pre-registered ranking key lives in. A rule that reads the aggregate would reject an arm its own
proving stratum favours.

**3. Neither arm proves much on the hard stratum.** 3–9 targets of 147, about 2–6%. Whatever the
dual key does, at pilot-40M on these shards it is not visible where proving happens, and the visible
differences are in a stratum a zero-parameter policy already dominates (0.2650 ever-solved against
these arms' 0.145–0.200).

## What this does and does not support

It does **not** support promoting the dual readout on aggregate pass@k, and it does **not** support
rejecting it. The complement results are the right ones to read and they are underpowered: p = 1.000
and 0.219, counts of 3–9 targets, one training seed per arm. The direction is consistent across two
independent shards and channels, which is worth more than either p-value, and it is the opposite of
the aggregate's direction on d8.

The actionable consequence is about the RULE, not the arms: `[S34]`'s promotion criterion is written
against a quantity (`eval.pointer_mrr_delta_*`) and this evaluation reports another (verified
pass@k, the standard since the 2026-08-09 executive decision), and on the latter the aggregate is
not the number to gate on. Stratifying that criterion is a `gates.toml` decision and is deliberately
NOT taken here — proposing it after seeing which way it cuts is the move WR-20 refuses. It is
recorded as a question for the maintainer with the evidence beside it.

## Provenance

Draws `$data_root/data/s35_v1/draw-s34-{cdepth-tok,cdepth-dual,d8-tok-redraw,d8-dual}/` (4090);
verdicts `verdicts-node1.jsonl` beside each (node1, 8 workers); gold controls
`$data_root/data/s35_v1/gold/*.json`. Re-derive the tables with `tools/measure/score_passk.py` and
`tools/measure/passk_strata.py`; the paired cells use `scmd.report.s18.verdict_counts` for the join
and `scmd.eval.verdict.mcnemar_exact` for the test, so no second implementation of either exists.
