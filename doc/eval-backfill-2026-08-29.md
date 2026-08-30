# The evidence backfill — Lean on a second borrowed card, four missing curves, and the depth-8 arm's first verified number

**Measured 2026-08-28/29.** Hosts: `ws-rtx5080-bottom` (draws, held-out scoring, one verification
pass) and `node1` (verification). Every figure below is stamped with the host that produced it.
Nothing here is an `[m] node1` figure, nothing satisfies a `gpu24` attestation, and no wall-clock,
MFU or peak-VRAM number in this document may be quoted as a property of the project's own card.

## Why it exists

node1's GPU is out for repair, and node1 was the only host with Lean. Two things were stuck behind
that:

* **`eval_metric` has zero rows project-wide.** `Runner.fit` has no eval branch, so no validation
  loss has ever been computed in-loop and the only route is scoring stored checkpoints after the
  fact. Two trained models had never been scored at all: `s28-pilot40m-repro` and the three S16 LR
  arms. `grep -rl s28-pilot40m-repro $data_root/data` returned NOTHING before this pass.
* **`s32-d8-screen`** — a complete 100-epoch pilot-40M depth-8 signature arm, the arm the WL-channel
  campaign is about — had a gold control and no verified pass@k of its own. Its queue had two jobs
  and ended at the gold job.

## 1 · Lean on `ws-rtx5080-bottom`

The install was mostly free. That box already carried a prior SCMD deployment whose mathlib and REPL
are node1's **to the byte**: 8,176 `.olean` files with a name+size manifest of
`1870ea66f76527949615fc0fa9daa35d2cc2c01cf9c9675d0a9461143631cda8` on both hosts, and a REPL binary
of `0db3cff86ad773e2d8f21a69e84488ba32a6ea5ff40f0ec2ca8c0081013df059` on both, `.git` clean at
`0cc6026`. Only the 2.8 GB toolchain crossed the wire — and it had to, because the core oleans
(`Init`/`Std`/`Lean`) live inside it and `find /home/jiaming -name Init.olean` returned nothing.

The glibc gap (2.39 against node1's 2.43) does not reach Lean: the toolchain needs at most
`GLIBC_2.29` and the REPL at most `GLIBC_2.17`.

### The acceptance ladder

| rung | what | result |
|---|---|---|
| R0 | byte identity, before install | manifest, REPL sha, revs, toolchain text all identical |
| R1 | `scmd.lean.cli selfcheck` | pins verify; `LEAN_PATH` from lake names mathlib (11 entries, one fewer than node1 — node1's root package also requires SLT) |
| R2 | `selfcheck --with-lean` | 15/15 — `import Mathlib` 11.11 s, false goals refused, `usedConstants` correct, timeout poisons the session (GAP-M1-001) |
| **R3** | regenerate `env_names_v1.tsv` | **`129203d642b449b2ed39ac5e663310f43bf4131417a2b7b9f6c06e124afecc1a`** — node1's exact sha over 536,782 constants, byte-identical, not merely sorted-equal |
| **R4** | `lean-probes` | **52/52 `unchanged`**, exit 0, 17.1 s |
| R5 | `SCMD_TIERS=unit,cpu,lean pytest` | **3,749 passed, 0 failed**, 6 xfailed, 2 skipped, 21m46s |
| **R6** | `s15-gate --with-lean` | **`eval.gold_oracle_pass1` 1.0**, `corrupted_gold_pass1` 0.0, `oracle_render_exact_frac` 1.0, all four failure-class rows 0, `verify_per_s` **29.864** (node1: 30.789; bar 8.0) |

R3 + R4 were the pre-declared go/no-go for "this is node1's Lean". R6 is the separate gate for "this
host may emit a verified number" — the first rung exercising `render → tokenizer round-trip →
verifier → admissibility`, and the bar that once read 0.985 and stopped P8.

**The install is frozen** (`chmod -R a-w`, asserted afterwards by `test -w` because these
directories carry POSIX ACLs) and `$data_root/lean/INSTALL.sha256` records 8,552 files. That file is
load-bearing: `verify_pins` checks the `lean-toolchain` TEXT, a git rev and the REPL's rev, and
hashes nothing — it would not notice a re-provisioned box.

### The campaign-scale confirmation

The 12,800 `s32-d8-screen` candidates were verified **twice**, once on each host:

| | |
|---|---|
| identical `verified` flag | **12,800 / 12,800 = 1.000000** |
| identical status *string* | 12,796 / 12,800 = 0.999687 |
| disagreements | 4, all on ONE declaration (`Finset.truncatedInf_union_left`), all `memory-bound` ↔ `error` |

Those four are two labels for the same infrastructure failure, swapping according to which resource
hit its limit first. **No mathematical verdict differs.** This extends the existing precedent
(5,184 candidates, laptop vs node1, zero disagreements) to 12,800 candidates and a third host.

## 2 · Four held-out curves that did not exist

All four carry the **published `design_sha`** — `11b1b37ac89d3b43…` for the SCMD-estimator arms and
`1a17854012e3cffb…` for the AR arm, the same values `doc/heldout-curves.md`'s s17 curves carry. Same
rows, same chunking, same `t` grid, same epoch, same arm: the *same measurement*, not a similar one.
`[m] ws-rtx5080-bottom`, m = 2 (AR: 1), micro-batch 32, 24,029 held-out rows.

| run | pts | epoch 1 | last | slope /step | t | R² |
|---|---:|---:|---:|---:|---:|---:|
| `s28-pilot40m-repro` | 21 | 0.500424 | 0.257960 (ep21) | −2.679e−06 | −5.50 | 0.614 |
| `s16-scmd-lr3e4` | 16 | 0.297404 | 0.227028 (ep23) | −1.446e−06 | −14.45 | 0.937 |
| `s16-scmd-lr6e4` | 16 | 0.322639 | 0.248540 (ep23) | −1.606e−06 | −19.60 | 0.965 |
| `s16-ar-lr3e4` | 16 | 0.149935 | 0.054584 (ep23) | −1.982e−06 | −14.76 | 0.940 |

> ### ⚠ CORRECTION, 2026-08-30 — three of these four are NOT held-out curves
>
> **`s16-scmd-lr3e4`, `s16-scmd-lr6e4` and `s16-ar-lr3e4` trained on `n_examples = 192836` — the
> WHOLE shard** — while `s28-pilot40m-repro` and `s17-pilot40m-scmd` trained on the 168,807-row
> three-way intersection. Read from each run's own checkpoint meta:
>
> ```
> s16-scmd-lr3e4    192836      s28-pilot40m-repro  168807
> s16-scmd-lr6e4    192836      s17-pilot40m-scmd   168807
> s16-ar-lr3e4      192836      corpus_v2 total     192836
> ```
>
> So the 24,029 rows `heldout_design` scores those three arms on are rows they **trained on**. Their
> curves are training loss over a subset, not held-out loss, and that is also the honest explanation
> for how smoothly they fall (R² 0.94–0.97 with no minimum in sight). The mechanism is GAP-RUNS-004
> — the hold-out was only wired for `[S17]`, at `f7f6a87`, after the S16 arms had run — and it is a
> property of those RUNS, not of this pass or of the tool.
>
> **`s28-pilot40m-repro`'s curve is unaffected and stands**, including the headline of §2: its
> epoch-1 union loss of 0.500424 against the s17 SCMD arm's published 0.500067, both on 168,807-row
> training sets and the same `design_sha`. That comparison was always between the two runs that had
> a hold-out.
>
> The numbers in the table below are not withdrawn — they are what they are, correctly computed —
> but three of the four rows measure a different quantity from the one the heading claims, and any
> reading of them as evidence about generalisation is void.

**The AR arm's numbers are NOT comparable in absolute terms to the three above it** — a different
estimator (`ar_nll_allpos_v1` against `mdlm_selfnorm_tgrid_v1`), as `doc/heldout-curves.md` §1 says
of its own two curves.

**Two readings, and the second bounds the first.**

* `s28-pilot40m-repro` is the corpus_v2 reproduction control, and its epoch-1 union loss of
  **0.500424** sits **0.00036** from the s17 SCMD arm's published **0.500067** at a shared
  `design_sha` — measured on a different host, a different card and a different card
  *architecture*. The control reproduces.
* **Every curve is still falling at its last point.** Best == last on all four, slopes negative at
  t = −5.5 to −19.6. For `s28` that is a statement about the run being cut short at epoch 21 of 100
  — the first fifth of a curve, with no minimum passed. **For the three S16 arms it is not evidence
  of anything**, per the correction above: a training-loss curve on rows the model is fitting falls
  monotonically by construction, and its slope carries no information about generalisation. Anything read off them about late training is
  read off a curve that does not go there.

## 3 · `s32-d8-screen`'s first verified pass@k — and it is a null

200 pinned `stageA` targets × 64 draws per arm, drawn on `ws-rtx5080-bottom` with `--per-draw-seed`,
verified on `node1` at 8 workers. Both arms drawn on the SAME card, because GAP-M7-008 measured 11
of 200 targets flipping on an identical checkpoint across hosts — node1's archived s17 numbers are
not a comparison partner for anything drawn here, which is what the control arm buys.

| | pass@1 | pass@8 | pass@32 | ever-solved | verified |
|---|---:|---:|---:|---:|---:|
| `s32-d8-screen` (depth-8 channel) | 0.100859 | 0.160174 | 0.192021 | 41/200 | 1,291 |
| `s17-pilot40m-scmd` (control) | 0.099844 | 0.143409 | 0.178346 | 40/200 | 1,278 |
| **delta** | **+0.001016** | **+0.016765** | **+0.013674** | +1 | |

**Paired, on ever-solved: 12 targets solved by d8 only, 11 by the control only, 29 by both. Exact
two-sided McNemar p = 1.0000.**

`pass@64` is absent because the estimator REFUSED it: at n = k the estimate degenerates to an
indicator carrying no information about the sampling distribution, and `pass_at_k` raises rather
than returning a number that could be spent as an estimate.

**The reading.** The depth-8 signature channel in its **appended (token-suffix) form**, at 100
epochs and pilot scale, buys nothing that survives a paired test against a same-host control. The
pass@8 and pass@32 deltas are positive and small; the discordant-pair test says nothing at all.

**This agrees with the S34 readout screen rather than contradicting it**, and the two together are
the point. At the micro tier the same appended channel is worth ~0 on held-out pointer MRR
(seed 1: `d8-tok` 0.1685 against a control of 0.1708) while the *same symbols read as their own
pooled vector* are worth +0.052 to +0.066. The pilot-scale pass@k measured here is the appended
form's null at the level that decides things, and it is the strongest argument yet for the readout
change rather than against the channel.

**What this number is not.** It fills no `[S31]` slot — that stanza needs `[S30]` and `[S28]` green
and neither has emitted — and it is report-only by construction, as the d8 screen's own queue header
says. One seed, one geometry, no pre-registered bar.

## Artifacts

| what | where |
|---|---|
| held-out curves | `$data_root/data/heldout_loss/{s28-pilot40m-repro,s16-scmd-lr3e4,s16-scmd-lr6e4,s16-ar-lr3e4}.json` on ws-rtx5080-bottom |
| candidates | `$data_root/data/s35_v1/draw-{s32-d8,s17-control}/screen-scmd-baseline.jsonl` (both hosts) |
| verdicts | `.../verdicts-node1.jsonl`, and `.../draw-s32-d8/verdicts-ws5080.jsonl` for the cross-check |
| install manifest | `/home/jiaming/scmd/lean/INSTALL.sha256` (8,552 files) |
| queues | `plan/queue/2026-08-28-ws5080-eval-backfill.toml`, `plan/queue/2026-08-29-ws5080-draws.toml` |

## What went wrong on the way, because it cost real time

* **The held-out design was 8× too expensive and I first read it as a slow card.** The jobs passed
  neither `--draws` nor `--micro-batch`, taking the tool's defaults (m = 8, mb = 16) against the
  published m = 2 / mb = 32. That is 780 s/checkpoint against 191 s at the published design on the
  same box — and node1 does 139 s, so the card is ~1.4× slower, not 5.6×. It was a *correctness*
  error too: `EvalDesign`'s docstring says "two passes at different `micro_batch` are not the same
  measurement", and at the defaults these curves would have been un-pairable with the ones they
  exist to be read beside.
* **One dead job skipped five others.** `heldout-s28` hit a timeout budgeted from node1's rate, and
  because every later job named it in `after`, `failed_deps` marked them all SKIPPED and the queue
  drained in four minutes. The supervisor runs jobs one at a time regardless, so the edges bought
  ordering that already existed.
* **Two flags the borrowed hosts always need:** `--force-local-gpu` (`sampler_screen` refuses
  `--device cuda` off node1) and `--chunk 8` (the default 16 OOMs a 16 GB card carrying a 3.4 GB
  desktop session). The chunk change is safe for the *result* only because `--per-draw-seed` makes
  draw *d* a function of `(seed, d)` rather than of stream position.

---

## 4 · Postscript — the S34 readout screen completed while this ran, and its rule is decided

> ### ⚠ CORRECTION, 2026-08-29 — the numbers in this section were scored on the wrong shard
>
> **Everything below §4's heading was measured through `configs/micro.toml`**, i.e. on `corpus_v2`
> with the `ms16k` tokenizer, *whatever each arm trained on*. `tools/sweep.py`'s scorers passed only
> the batch `--config` and never forwarded `job["sets"]`, which `_train` applies. The proof is the
> sentence this document and commit `baa0f13` both quoted as a virtue: **one `design_sha`
> (`3c0ee8ea…`) across twelve arms spanning four training shards.** Twelve arms on four shards
> cannot share a design sha unless all were scored on one, and I cited it as evidence they were
> commensurable. It is evidence of the opposite.
>
> For the dual arms it is worse than untidy. `corpus_v2` carries no `▁<sig>`, and 15848 is `▁<sig>`
> under `ms16ks` but an unrelated token under `ms16k` — so **the split was switched off during the
> measurement of the split.** `scmd/train/run.py:912` refuses that pairing at training time; the
> scoring path never reached it.
>
> **Re-scored on each arm's own shard (`dc08662` adds `--set` to both scorers and forwards it), the
> finding survives and d8 becomes the STEADIER arm:**
>
> | contrast | seed 0 | seed 1 | was (flawed) |
> |---|---|---|---|
> | `d8-dual` − `d8-tok` | **+0.077761** [+0.0701, +0.0854] | **+0.086221** [+0.0780, +0.0948] | +0.0828 / +0.0643 |
> | `cdepth-dual` − `cdepth-tok` | **+0.114515** [+0.1058, +0.1234] | **+0.069501** [+0.0623, +0.0769] | +0.1151 / +0.0565 |
>
> Sign agrees, all four CIs exclude zero — `[S34]`'s rule still passes for both arms. d8's spread
> across seeds narrows from 0.019 to 0.008 and its seed-1 value rises; cdepth stays the volatile one
> (spread 0.045). The populations are now four distinct `design_sha` values, one per shard, with
> n_paired 3,080 (d8) and 3,057 (cdepth).
>
> **The channel-content contrast is now unmeasurable as specified, and that is the honest outcome.**
> `cdepthrand-dual` and `cdepth-dual` sit on *different shards*, so `pointer_mrr_delta` REFUSES the
> comparison — "two runs scored under different designs are two different questions and their
> difference is not a delta". The −0.0289 / +0.0368 pair reported below was computed across shards
> on a common wrong population and is **void**. What remains is two independent MRRs
> (`cdepthrand-dual` 0.2296 / 0.2419 against `cdepth-dual` 0.2415 / 0.1943), which still do not
> settle whether the channel carries *which* constants. `eval.pointer_mrr_delta_cdepthranddual` is
> therefore NOT MEASURED and `[S34]` computes INCOMPLETE — the correct state, not a milder pass.
>
> Nothing retrained. The re-scored MRRs are at `$data_root/data/s34_v1/rescore/`, the deltas at
> `.../rescore-delta/`, and the flawed artifacts are kept at `.../superseded-flawed/`.

Both seeds of `[S34]`'s six-arm micro screen finished on `ws-rtx4090`. The decision rule is the
paired bootstrap of `-dual` minus its OWN `-tok` twin, sign required to agree across both seeds
(n = 3,104 held-out declarations scored by both arms; `design_sha 3c0ee8ea…` shared by all twelve):

| contrast | seed 0 | seed 1 | rule |
|---|---|---|---|
| `d8-dual` − `d8-tok` | **+0.0828** [+0.0751, +0.0904] | **+0.0643** [+0.0568, +0.0715] | **sign agrees, both exclude 0 — PASSES** |
| `cdepth-dual` − `cdepth-tok` | **+0.1151** [+0.1063, +0.1239] | **+0.0565** [+0.0498, +0.0631] | **sign agrees, both exclude 0 — PASSES** |
| `cdepthrand-dual` − `cdepth-dual` | −0.0289 [−0.0347, −0.0230] | **+0.0368** [+0.0305, +0.0430] | **SIGN FLIPS — null across seeds** |

**The readout transfers, and by two to three times what the proxy predicted** (+0.028 to +0.034 on
GraphTokennizer's task P). Both dual arms beat their own single-stream twins at both seeds with
intervals excluding zero, which is what `[S34]`'s clause pre-registered as the condition for a
100-epoch slot.

**The channel-content claim does NOT replicate, and that is the honest half.** The proxy's F2 — the
real channel beating its randomised twin, confirmed there at three seeds — comes back **−0.029 at
seed 0 and +0.037 at seed 1** here. The sign flips. So what these six arms establish is that giving
a structural channel its own pooled vector is worth a great deal, and NOT that the channel carries
*which* constants rather than how many atoms. A campaign that quoted only the readout rows would be
quoting the half that replicated.

All nine `[S34]` required measurements now read PASS (`scmd.report.cli s34-gate`,
`$data_root/data/s34_v1/measurements.json`): the marker-survival precondition, the three structural
rows, `screen.arms_complete = 6`, `screen.ranking_emitted`, and the three delta rows report-only.
**No `reports/S34-*.json` is emitted yet**, so there is no computed status and nothing here is a
verdict in the scoreboard's sense — `make report-S34` is what turns a passing gate into a row, and
on node1 it currently trips `test_dry_run_reports_a_missing_shard_instead_of_raising`, which fails
on this host for want of a card (F-17 refuses `--dry-run` when the device resolves to CPU).

**And the pilot-scale pass@k in §3 is the same finding from the other side.** The appended d8
channel at 100 epochs is a null against a same-host control (McNemar p = 1.0000) — while the same
channel read as its own vector is worth +0.064 to +0.083 MRR at the micro tier. The two measurements
disagree about the channel and agree about the readout.


---

## 5 · The attribution control — BRANCH A, at both seeds

`[S34.promotion]`'s stopping rule asked whether the readout gain is *structure* or merely the extra
capacity of a wider pointer key. `micro_null` is `micro_dual` with the split disabled: stream A is
exactly the `-tok` arm's flat masked mean, stream B the learned `no_sig` constant, same shard, same
tokens, same steps, same parameter count, init differing only in R9's two solved scalars.

Paired bootstrap over the 3,080 held-out declarations all three arms share, each scored on its own
shard (`corpus_v2_ms16ks_d8`, `design_sha f4bd63a87fc0`), `[m] ws-rtx5080-bottom` card 0:

| contrast | seed 0 | seed 1 |
|---|---|---|
| `null − tok` — the placebo | +0.001493 **[−0.004595, +0.007504]** | −0.004358 **[−0.009951, +0.001092]** |
| **`dual − null` — the split** | **+0.105119** [+0.095682, +0.114905] | **+0.107933** [+0.098665, +0.117291] |
| `dual − tok` | +0.106611 [+0.098548, +0.114918] | +0.103575 [+0.095107, +0.112379] |

**Branch A on every limb.** `|Δ_null|` is inside the 0.0074 floor at both seeds (0.0015, 0.0044) and
its interval includes zero at both; it is **1.4% and 4.2%** of `Δ_dual` against a 25% bar; and
`Δ_split` keeps its sign with an interval nowhere near zero. Per the rule written before the control
drew, **the batch continues and the headline delta becomes `Δ_split`.**

Two things worth keeping. `Δ_split` is the most stable number this campaign has produced — +0.1051
and +0.1079, a spread of 0.003 across seeds, against `Δ_dual`'s own 0.003 and the screen arms'
0.008. And **the placebo flips sign between seeds** (+0.0015, −0.0044), which is what a null effect
is supposed to look like.

It is also exactly what the algebra demanded: `ptr_k([text_i ; c])` adds `W_B·c` to every slot's
logit alike, so a constant second half cancels in a slot ranking and cannot buy an MRR however many
parameters it costs. The control was worth running because that prediction had never been tested —
had it failed, the finding would have been *"the pointer key is capacity-starved at 2 × 256"*, a
model-width result, and the 101 h batch would have been killed.

## 6 · Three gold controls that were owed

`[m] ws-rtx5080-bottom` card 1, 200 pinned `stageA` targets × 2 draws:

| run | pass@1 | |
|---|---|---|
| `s28-pilot40m-repro` | **0.925** | 370/400 — its first ever |
| `s16-scmd-lr6e4` | **0.925** | 370/400 |
| `s16-ar-lr3e4` | **0.925** | 370/400 |

All three clear `gold_control_min = 0.90`. **They are identical to the candidate, and that is the
instrument working rather than a coincidence**: `--gold-control` replaces the sampler with the gold
proof, so what is measured is the harness — render → tokenizer round-trip → verifier → admissibility
— and not the model. Three different checkpoints, three different arms (one of them AR), one number.

Beside node1's own readings (0.920 for `s32-d8-screen`, 0.915 for `s16-scmd-lr3e4`) this is +2 and
+4 candidates of 400. The gold control draws nothing, so the difference cannot be sampling; it is
the `error`/`memory-bound` classifications, which are timing-dependent infrastructure verdicts. Worth
noting, not worth chasing: the cross-host verification agreement measured on real candidates was
12,800/12,800 on the verified flag.
