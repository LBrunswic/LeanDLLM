# The cross-host control — can a borrowed 4090 carry this campaign's numbers?

**Measured 2026-08-25.** Reference `[m] node1`, candidate `[m] jiaming-US-Desktop-Infinite-RS`,
verification of both on node1. Artifacts:
`$data_root/data/ceiling_v1/xhost-control-pilot-ep88-heldout600.json`, the two screen dirs
`broad/pilot-ep88-heldout600` and `broad/XHOST-pilot-ep88-heldout600`. Reproduce with
`tools/measure/xhost_control.py`.

## Why this exists

node1's RTX 4090 left the bus at 2026-08-24T07:36Z (PCIe AER, Uncorrectable Fatal, root port
`0000:00:01.0`) for the third time in eighteen days and went out for repair. The owed GPU queue
moved to a borrowed desktop 4090. One of its jobs, `bh-pilot-train`, fills the fourth cell of a 2×2
whose other three cells were measured on node1's card:

| pass@32 | heldout600 | train400 |
|---|---|---|
| main-150M @ ep67 | 0.168307 | 0.285558 |
| pilot-40M @ ep88 | 0.163704 | **the borrowed cell** |

Read without a control, that cell confounds *"main memorises more"* with *"a different machine
measured it"*. So an already-measured cell — pilot @ ep88 × heldout600, node1's 0.163704 — was
re-run on the borrowed card into a fresh out-dir, without `--resume`, and compared.

## This is not the first measurement of it — GAP-M7-008 got there first

**Recorded here because the write-up as first committed did not cite it, which was an omission.**
`reports/gaps/S17.json` GAP-M7-008 measured exactly this phenomenon on 2026-08-09, hyperlolipop
against node1, on a checkpoint verified byte-equal by sha256 on both machines: **19 of 200 targets
returned a different success count, 23 of 800 candidates flipped (2.88%), 11 of 200 flipped binary
solved status** — while the headline moved +0.375 pp. Its stated mechanism is the one this document
reaches independently: *"bf16 kernel selection and CUDA RNG stream layout differing between GPU
parts and torch builds; the draw is seeded and IS reproducible on one host."*

What this control adds is **scale and a verified ladder**: 38,400 draws against 800 (48×), pass@k
at six values of `k` with Holm correction rather than a single pass@1, and a same-host determinism
arm that GAP-M7-008 asserted but did not measure. The two agree, including on the reading —
GAP-M7-008's McNemar returns p = 0.5488 for its discordant 4/7, this one p = 0.6776 for 10/13.

The consequence is a live one: `[S31].do_not_proceed_if` cites GAP-M7-008 to require that *"every
S31 arm and the control it is read against draw on node1 or the comparison is void."* That clause
was written while node1 had a card.

## Tier 1: are the candidates the same?

**No. `DIVERGENT` — 16,020 of 38,400 `(decl, draw)` keys identical (0.417187).**

`--per-draw-seed` makes draw *d* a function of `(seed, d)` rather than of stream position, so the
same `(decl, draw)` on two machines is the same *intended* draw and a difference is the machine.
58.3% of trajectories differ.

**But every distributional statistic agrees to ~1%**, which is the finding rather than a footnote:

| statistic | node1 | borrowed | Δ |
|---|---|---|---|
| `dead_frac` | 0.248724 | 0.245729 | −1.20% |
| `distinct_frac` | 0.622682 | 0.618672 | −0.64% |
| `median_len` | 86.0 | 85.0 | −1.16% |
| `splice_frac` | 0.085990 | 0.087057 | +1.24% |
| bucket P8 (holds every success) | 24,822 | 25,072 | +1.01% |
| `n_render_errors` | 0 | 0 | — |
| `n_pad_interior` | 39,513 | 41,311 | **+4.55%** |

That is the signature of float differences amplifying through a 32-step iterative sampler — one
flipped argmax early cascades through every later step — not of a different model. **It remains a
hypothesis; tier 1 cannot establish it**, which is why the tool refuses to clear the 2×2 on it.

## Tier 2: do the verified numbers agree?

Both candidate sets verified on node1 (Lean and mathlib are intact here; only the card is gone),
8 workers, 38,400 verdicts each, 0 failed jobs. Paired over the 600 shared targets, bootstrapped
**over targets** (64 draws of one theorem are 64 looks at one problem), Holm-corrected across the
six `k`:

| k | node1 | borrowed | Δ | CI95 | p_raw | p_Holm |
|---|---|---|---|---|---|---|
| 1 | 0.08734 | 0.09417 | +0.00682 | [+0.00120, +0.01305] | 0.0184 | 0.0920 |
| 2 | 0.10194 | 0.11043 | +0.00849 | [+0.00186, +0.01609] | 0.0124 | 0.0744 |
| 4 | 0.11696 | 0.12513 | +0.00817 | [+0.00099, +0.01631] | 0.0264 | 0.1056 |
| 8 | 0.13278 | 0.13913 | +0.00635 | [−0.00193, +0.01535] | 0.1388 | 0.4164 |
| 16 | 0.14852 | 0.15313 | +0.00461 | [−0.00542, +0.01490] | 0.3656 | 0.7312 |
| **32** | **0.16370** | **0.16759** | **+0.00388** | **[−0.00828, +0.01603]** | **0.5274** | **0.7312** |

`solved` (any of 64 draws verified): 107 vs 110, discordant 10/13, **McNemar exact p = 0.6776**.

**Nothing survives Holm at 0.05.** Uncorrected, k = 1, 2, 4 exclude zero; six values of `k` on one
pair of runs is six chances to find a difference, and reporting whichever clears 0.05 is the error
the correction exists to prevent.

## What may and may not be concluded

**May.** At k = 32 — the project's own evaluation standard since the 2026-08-11 executive decision —
the hosts are not distinguishable: Δ = +0.00388, p = 0.53, CI [−0.008, +0.016]. The 2×2's own
effect, main's memorisation gap, is **+0.117251** — about **7× the CI's upper bound**. A host
uncertainty of ±0.012 does not threaten an effect of 0.117, so **the fourth cell may be read beside
its three node1-measured siblings**, with this control's numbers recorded next to it.

**May not.** That the hosts are *identical*. Two things point the other way and are recorded rather
than smoothed over:

1. **All six deltas share a sign** (borrowed > node1), shrinking monotonically with `k`. The six
   statistics are nested on the same draws, so this is emphatically *not* six independent
   confirmations and no test is run on it — but noise has no reason to be one-sided, and a
   +4.55% shift in `n_pad_interior` is a mechanism-shaped difference rather than a symmetric one.
2. **The control is underpowered for an effect this size.** At n = 600 targets the CI half-width is
   ~0.012, and the candidate effect is ~0.007. This experiment cannot resolve it.

So the honest statement is: **no host effect is demonstrated, one is not excluded at low `k`, and
at the `k` this project evaluates on the question does not bind.** Anything read at pass@1 across
these two hosts should carry this paragraph.

## The control this control was missing — now run, and it changes the attribution

Nothing above established that **one host reproduces itself**. If the sampler were nondeterministic
run-to-run, the cross-host divergence would stop being about hosts at all and the 2×2's existing
cells would already carry that variance. node1 cannot be asked — its card is gone — so the borrowed
host was asked instead: `le-pilot-best` run twice, identical argv, identical seeds, identical
commit, same card, outputs kept side by side as `MANUALRUN-` and `RERUN-logit-error-s17-ep88.json`.

**The two files are not byte-identical, and that is a red herring.** `cmp` says they differ; a
field-by-field walk says **exactly one scalar differs, and it is `wall_s` — 1123.3 s against
1124.2 s (+0.08%)**. Every measured quantity — every `A` mean, every CI bound, every
`A/(A+I)` ratio, the calibration block, `n_contexts`, `n_pairs` — is identical.

So on a fixed host the pipeline is **deterministic**, and the conclusion is:

> The 58.3% trajectory divergence in tier 1 is attributable to the **host**, not to run-to-run
> noise. Two 4090s on different drivers select different kernels; the reduction order changes; an
> argmax flips at a near-tie; a 32-step sampler amplifies it. And tier 2 says that host effect does
> not move verified pass@32 detectably.

**The one gap left, stated rather than glossed.** The determinism control ran `logit_error.py`, not
`sampler_screen.py` — the tool whose trajectories tier 1 compared. Both drive the same sampler
through `sampler_for`, and `logit_error` builds its 1,600 contexts from real `sample()` calls whose
statistics reproduce exactly, so a nondeterministic sampler is hard to reconcile with this result.
But the batch shapes differ (`--chunk 8` over 200 targets vs 600), and a different shape can select
a different kernel. Same-host determinism for `sampler_screen` specifically is **inferred, not
measured**. Measuring it costs one more screen re-run on the borrowed card if anyone wants it
closed.
