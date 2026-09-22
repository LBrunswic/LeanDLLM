# pass@k by |deps| — the stratification the project did not have

**2026-09-12, node1.** A read-only join of three artifacts already on disk: `s29_v1/verdicts.jsonl`
(102,400 per-draw verdicts, main-150M, 200 pinned `file`-split targets, 256 draws × 2 variants),
`s29_v1/gold-control.json` (the sufficiency control), and `deps_v3/deps.jsonl` (|deps| per
declaration). No Lean, no GPU, no new sampling. `pass_at_k` is `scmd.eval.passk`, the Codex
estimator the project already uses.

It exists because the review of 2026-09-12 found that **no measurement anywhere joined verdicts to
dependency counts**. `tools/measure/passk_strata.py` stratifies by ambient reachability;
`tools/measure/corpus_shape.py` computes per-row slot counts; nothing put them together. That gap
is why "the model can only do the simple ones" had been an impression rather than a number.

## The result

Baseline variant, all 200 targets:

| \|deps\| | targets | pass@1 | **pass@32** | ever solved |
|---:|---:|---:|---:|---:|
| **0** | 53 | 0.2783 | **0.4676** | 30 / 53 |
| **1–2** | 92 | 0.0547 | **0.1465** | 17 / 92 |
| **3–8** | 36 | 0.0001 | **0.0035** | 1 / 36 |
| **>8** | 9 | 0.0000 | **0.0000** | **0 / 9** |
| no deps row | 10 | 0.0664 | 0.1000 | 1 / 10 |

**pass@32 falls by two orders of magnitude from zero premises to 3–8, and is exactly zero above
eight.** Not one of the nine targets needing more than eight premises was solved in 2,304 draws.

## What it rules out

**Broken `BASE` is not the cause.** Restricting to the 184 targets that PASS the gold control —
i.e. deleting every target whose recorded `BASE` cannot even admit its own gold proof — moves the
curve almost not at all:

| \|deps\| | pass@32, all | pass@32, gold-control-passing |
|---:|---:|---:|
| 0 | 0.4676 | 0.4766 |
| 1–2 | 0.1465 | 0.1481 |
| 3–8 | 0.0035 | 0.0038 |
| >8 | 0.0000 | 0.0000 |

The hypothesis that the ceiling is *caused* by incomplete dependency extraction predicts that this
filter would lift the curve substantially. It lifts it by 0.9 points at zero deps and 0.2 at 1–2.
**The ceiling is a property of multi-premise selection, not of the corpus's bookkeeping.**

## What it confirms

**The no-deps-row population is genuinely broken.** Of the 10 targets with no `deps_v3` record at
all — GAP-RUNS-009's `instance` population — **9 fail the gold control**. The single survivor has
pass@32 = 1.0. That is a 90% failure rate against 8% for the rest of the sample, and it is the
cleanest available evidence that those rows are an extraction artefact rather than mathematics.

**The solved set is the trivial set.** 30 of the 53 zero-premise targets are ever solved, against
1 of the 45 targets needing three or more. This is the same phenomenon `doc/pass1-audit.md`
reported from the other side — 65.1% of successes in the `rfl` family, 71.1% emitting no pointer
token at all — arriving through a different instrument.

## What it means for corpus_v5

FLT's `theorem solution` targets cite **1.58 local helpers on average** plus a median of 2 `Thm_`
imports, and its ~650,612 local helpers carry a **median of 4** cited premises. On the curve above,
median-4 targets sit in the 3–8 band, where the current model scores **pass@32 = 0.0035**.

So corpus_v5's central population lands in the band the model cannot currently do at all. That is
not an argument against building it — training on a band you cannot do is how you learn to do it,
and this curve is exactly the thing more data might move. It *is* an argument for measuring the
curve again after any v5 arm, because **the headline pass@k is dominated by the zero-premise
stratum and will not show a change in the band that matters.**

Any v5 result should be read on this stratification, not on an aggregate.

## Honest bounds

One checkpoint (main-150M, s29), one sampler variant, 200 targets on the `file` split. The `>8`
band is nine targets, so its 0.0000 is "no successes in 2,304 draws", not a tight bound on a small
rate. The `no deps row` band is ten. `deps_v3` is mathlib+batteries at v4.31 while s29 trained on
`corpus_v2_ms32k`, so |deps| is joined by declaration name across a revision boundary — 190 of 200
matched, and the 10 that did not are reported as their own band rather than dropped.
