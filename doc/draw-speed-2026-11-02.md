# Faster draws — perf/draw-speed (2026-11-02)

> The record behind branch `perf/draw-speed` (cut from `v6/xhost-arm-card` @ 7d78979). Leo asked why the
> v6 draws use the GPU poorly and to implement the fixes. Nothing here moves a `config/gates.toml`
> threshold or edits an `[m]` figure. Two SAMPLER pins are added to the unsigned `[S50b]` draft stanza by
> Leo's ruling.

## 1 · Why the cards were busy and the draws slow

`nvidia-smi` read 93–100% on every drawing card. That number only says a kernel was running. Two
things made most of that work useless.

**Runaway rows.** The l1seq draw commits one position per step. A batch of 32 runs until its last row
is done (`--compact` drops finished rows from the decoder, but every step still pays its fixed
costs). The per-record fields of node1's A1 [S50] 1x read (153,760 candidates, torch 2.10,
`/data/scmd/scratch/v6/science/xhost/a1-torch210-assembled/draws.jsonl`), joined to its verdicts
(`a1-1x-torch210/verdicts/a1/seed1/epoch30/mathlib.jsonl`), give [m]:

| proof length | candidates | decoder row-steps | accepted draws |
|---|---|---|---|
| < 32 tokens | 62.1% | 5.8% | 28,116 |
| ≥ 256 tokens | 25.5% | **88.0%** | 11 (one target, also solved by a short draw) |

- 38.7% of A1's batches ran all 512 steps, and those batches carried 87% of all batch-steps.
- The pattern holds on the other reads checked:
  - A0's partial 1x (28,316 records): 95% of row-steps in rows past 256 steps.
  - X-066's flat control at epoch 100 (v5e family): 84%. Capping it at 128 or 256 loses 1 of
    327 solved targets.
- Gold proofs (v5e fit) are 14 / 80 / 353 tokens at p50 / p90 / p99.

**FP32.** `scmd.eval.smoke.load_eval_model` builds the draw model in strict fp32 eager: no autocast, no
TF32, no compile. Training runs bf16 + compile. About two thirds of a step's FLOPs are
cross-attention over the packed memory (~9k keys for the mean K≈62 target, ~19k at K=128) [d].

## 2 · What was measured before building (hyperlolipop, ≤ 5 s GPU bursts — Leo's rule)

Pilot_v6 geometry (d 512, 9 decoder layers, Ly 512, C 3,188), random weights. Timing does not
depend on the values. **Ratios only:** a laptop part carries no throughput claim. Script:
`/tmp/drawbench/drawbench.py` on node1.

| `SharedMemDecoder.decode` | fp32 | TF32 | bf16 autocast |
|---|---|---|---|
| B=32, ~9k keys | 391.5 ms | 361.4 ms | **95.2 ms (4.1×)** |
| B=32, ~19k keys | 755.5 ms | — | **163.0 ms (4.6×)** |
| B=8 / B=1, ~9k keys | 101.4 / 16.8 ms | — | 23.6 / 7.1 ms |

| per call on the full (B·Ly, C) canvas | ms |
|---|---|
| `torch.multinomial(p, 1)` | 3.20 |
| the exponential race `argmax(p / Exp(1))` | 2.01 |
| an early-exit burn call (`multinomial` on a dummy) | 3.18 |
| the burn as a Philox offset jump | 0.01 |
| the sampler's post-decode logic per step (with the l1 grammar) | 13.8 |

A cost model of A1's trajectories (its 21.75M row-steps, 1.09M batch-steps and 1.37M burn calls,
weighted by the per-operation costs above) gives these speed-ups [d]:
- exact fixes alone: 1.02×;
- cap at 256: 1.8×; cap at 128: 3.0×;
- bf16: 3.2×;
- bf16 + exact fixes + cap 256: **6.0×**.

## 3 · What changed

### 3a · Exact fixes: on by default, bit for bit what they replace

- **`_categorical` is the exponential race.** ATen's `multinomial(p, 1)` runs
  `q = empty_like(p).exponential_(1, gen); div_out(q, p, q); argmax(q)`, after two `.item()`
  validity checks. Spelled out, the same kernels give the same ids and the same generator state.
  The check is kept:
  - immediate where a caller needs it (`settle`, AR, DV): one sync instead of two;
  - deferred on the ConfidenceSampler path: OR-ed on the device and raised at the end of the
    trajectory with `multinomial`'s message.
- **`_burn_draws`** replaces the three early-exit replay loops (flat, AR, DV).
  - CUDA: one Philox offset jump. The step per call is measured on a clone of the generator, once per
    (device, shape, dtype). It depends on the card's SM count, so it is never hard-coded.
  - CPU: the same `exponential_` calls `multinomial` made.
- **Host syncs.** The step's counters accumulate on the device and are read once at the end. The
  three control-flow reads (anything masked, all done, any done) are one `.tolist()`. Two guards
  that were the identity when false are gone.
- **`settle` is skipped when every row takes at most one position (l1seq, before its final step).**
  A row's one take was drawn from logits masked against this very canvas by the same rule
  `legal_at` checks, so it is legal. `settle` would neither re-draw nor touch the generator.
  `test_model_sample_race.py::test_one_take_is_always_legal_against_the_mask_it_was_drawn_from`
  checks the lemma on every (canvas, position, id) of real trajectories.

### 3b · `--precision bf16` (opt-in protocol knob)

- `DrawConfig.precision` (`v5e_draw.precision_context`) runs `sampler.sample` under CUDA bf16
  autocast. That covers the encoder, the shared-memory K/V projection and every decoder step. The
  sampler's arithmetic stays fp32: ConfidenceSampler upcasts the logits.
- **It is a different sample.** It is recorded in the manifest's `sampler` block, so
  `sampler_signature` never pairs it with an fp32 job.
- Refused with `--sampler ar/tree/dv`, with the text controls, and off CUDA.

### 3c · `--abort-after-step P` (opt-in protocol knob, exact censoring)

- **The rule.** `SamplerConfig.abort_after_step`: a row not DONE (in early exit's sense) by step P is
  aborted, and the batch ends there through early exit's own exit and replay.
- **Why it is exact censoring.** In early exit's regime every row with anything masked commits
  exactly one position per step, `settle` never re-draws, and every step's draw has the full shape.
  So up to P the trajectory is the uncapped one, and the full loop would have made exactly
  `min(max_row_masked, steps − P)` more draws. Kept rows and the generator are therefore bitwise
  the uncapped job's. Aborted rows are the uncapped job's rows whose done step exceeds P.
- Requires `--early-exit`. Refused at T > 0 with an `eos_mode`.
- **How an aborted row is recorded.** `aborted: true`, `text: null`,
  `decode_error: "aborted_at_step_P"`. It is never verified, `join` scores it as a failure, and the
  manifest counts it in `n_aborted`, not in `decode_errors`.
- **`done_step`** (the step each row became done) is recorded on non-default jobs with `--record-ids`.
  That makes a read re-cappable at any P' later. Uncapped fp32 records keep their exact bytes.

### 3d · Scorer, contract, emitter, `[S50b]`

- **Scorer.**
  - `STANZA_SAMPLER_KEYS` gains `draw_precision` and `sampler_abort_after_step`;
    `SAMPLER_ENTRY_DEFAULTS` gains their defaults.
  - Only declared pins are checked, so `[S50]` (which declares neither) reads every existing job as
    before: `l1seq/steps=512/T=0.7`, `confidence/steps=32/T=0.7`.
  - Pinned by `test_eval_v5e_draw_precision_abort.py`, at the V6b specialist's request.
- **Contract (M4).** An aborted draw is its own category, `aborted`, reported on capped jobs.
  - It is counted inside `nonterm`.
  - It is never counted in `canvas_fill` or `decode_error`, so `[S50b]`'s M4 does not silently
    change meaning.
- **Emitter.** `tools/v6_draw_queue.py` reads both pins from the stanza (`_speed_flags`) for the l1seq
  family only. Durations use the fp32 rate as a stated UPPER BOUND until measured rates exist.
- **`[S50b]`** pins `draw_precision = "bf16"` and `sampler_abort_after_step = 256`, with the ruling,
  the precondition and the M4 note recorded beside them. `[S50]` is unchanged.

## 4 · Evidence

- **CPU (node1, torch 2.10), unchanged and green:**
  - goldens: `test_flat_inert`, `test_model_sample_ptr_knobs` (l1seq with the grammar; generator
    state pinned);
  - every early-exit generator-state test (flat, AR, DV);
  - `test_stageb_inert` (sha-pinned `draws.jsonl` and manifests);
  - `test_stageb_record_ids`, `test_eval_v5e_draw*`.
- **New, CPU:**
  - `test_model_sample_race.py`: race == multinomial; burn == replays; counters; NaN refusal; the
    settle lemma.
  - `test_model_sample_abort.py`: censoring, generator state, done steps.
  - `test_eval_v5e_draw_precision_abort.py`: CLI, signatures, `[S50]` / `[S50b]` pins, the aborted
    record end to end, contract, emitter.
- **CUDA (hyperlolipop, torch 2.10, `test_model_sample_cuda_rng.py`, gpu tier, one node per burst):**
  - the race == multinomial at the l1seq shape;
  - the offset jump == k replays for k ≤ 465 and B ∈ {32, 16, 1};
  - each sampler's early exit and the cap with a CUDA generator;
  - a bf16 draw with every draw flag;
  - `--oom-halve` under bf16.
- **On node1, real checkpoint, torch 2.11** (queue `2026-11-03-node1-perf-draw-check`, 09:10–10:20Z
  2026-11-03, all 10 jobs ok; outputs under `/data/scmd/scratch/v6/perf-draw/`) [m]:
  - **Byte identity of the exact fixes, A1 1x, 8 targets × 160:** NEW (cc6e919) against the V6b
    specialist's node1 reference (ab54e6e), 1,280 of 1,280 records identical. Both
    `draw_speed_check.py` and the specialist's `a1_identity_compare.py` agree
    (`identity8-specialist-compare.json`).
  - **Byte identity, 40 stratified targets × 32:** OLD vs NEW fp32, 1,280 of 1,280.
  - **Censoring on real draws:** bf16 + cap 256 against bf16 uncapped. 924 kept rows identical,
    356 aborted, 0 mismatches.
  - **Throughput**, same 40 targets × 32 (runaway share 0.266 against the population's 0.257; K 16–118):

    | job | s / candidate | vs OLD |
    |---|---|---|
    | OLD (ab54e6e, fp32) | 0.8522 | 1.00× |
    | NEW fp32 (the exact fixes alone) | 0.8165 | 1.04× |
    | NEW `--precision bf16` | 0.2836 | **3.01×** |
    | NEW `--abort-after-step 256` | 0.4774 | **1.79×** (359 of 1,280 aborted) |
    | NEW bf16 + cap 256 ([S50b]'s pins) | 0.1807 | **4.72×** (356 aborted) |

    The cap alone matches the model (1.79× against 1.8× [d]), and so does bf16 (3.0× against 3.2×).
    Together they fall short of the modelled 6.0×, because the per-step sampling work is fixed and
    weighs more once the decoder is 3× faster. These are the `RATES` entries `l1seq_bf16`,
    `l1seq_abort` and `l1seq_bf16_abort` in `tools/v6_draw_queue.py`. They err long for a full
    read: this sample drew one batch per target, and its OLD rate is 1.39× the campaign-scale l1seq
    source.
- **The bf16 control, read 2026-11-04** (REPORT-ONLY; queue `2026-11-03-node1-perf-draw-bf16-control`:
  drawn 10:19–19:25Z, verified by 23:19Z; read by `/data/scmd/scratch/v6/perf-draw/control-read/control_read.json`)
  [m]. A1 1x, mathlib × 160 (961 targets), bf16, UNcapped, torch 2.11, node1, cc6e919. The reference
  is the A1 [S50] 1x headline in fp32 (`s50_v1/draws/a1/…`, sha256 6b3b58df…, the same bytes at torch
  2.10 and 2.11) with its campaign verdicts. The CIs are paired target bootstraps by the scorer's own
  `bootstrap_means` / `ci_of` / `p_two_sided`: 10,000 resamples, seed 20261004, 95%.

  | pass@k (Codex estimator, n = 160) | fp32 | bf16 | bf16 − fp32 [CI95] | p |
  |---|---|---|---|---|
  | 1 | 0.18308 | 0.18293 | −0.00015 [−0.00137, +0.00092] | 0.84 |
  | 8 | 0.24329 | 0.24280 | −0.00049 [−0.00252, +0.00131] | 0.63 |
  | 32 | 0.28331 | 0.28286 | −0.00045 [−0.00314, +0.00221] | 0.74 |
  | 128 | 0.32536 | 0.32431 | −0.00105 [−0.00651, +0.00433] | 0.71 |

  - **Independently reproduced** by the V6b specialist's from-scratch
    `/data/scmd/scratch/v6/science/bf16-xcheck/xcheck.py`, which shares no code with this read or
    with `v5e_score`'s bootstrap. It joins on (target, proof_sha, base) with 0 unmatched draws, and its
    point estimates are identical. Its CIs (own RNG) differ by bootstrap noise only: pass@32
    [−0.00312, +0.00224], pass@128 [−0.00670, +0.00447]. This is equivalence of the distribution, not
    identity of the draws: at the same seeds, bf16 changes the trajectories.
  - **The precision term is indistinguishable from zero at every k.** At pass@32 its CI half-width is
    0.0027, a seventh of `[S50b]`'s `min_abs_gain` (0.02).
  - Solved targets: 319 fp32 against 317 bf16 (313 both, 6 fp32 only, 4 bf16 only).
  - Per-draw rates match:

    | | fp32 | bf16 |
    |---|---|---|
    | accepted draws | 28,150 | 28,127 |
    | `<eos>` rate | 0.9014 | 0.9027 |
    | non-termination | 0.0986 | 0.0973 |
    | draws with an interior `<pad>` | 0.21% | 0.20% |
    | mean `n_real` | 140.6 | 140.5 |
    | unverified | 6 | 5 |
    | decode errors | 0 | 0 |

  - **The cap at 256, read exactly from `done_step` on these bf16 draws:**
    - 26.2% of draws aborted (40,242, of which 14,967 never finished at all).
    - 11 of 28,127 accepted draws lost (0.04%), all on one target, `Turing.ListBlank.append_mk`. Its
      only accepted bf16 draws are the long ones, so it is lost: 317 → 316 solved targets.
    - pass@k cost: pass@1 −0.00007, pass@8 −0.00046, pass@32 −0.00096 [−0.00288, 0], pass@128 −0.00104.
  - **Speed on the full slice:** 0.2129 s/candidate (wall 32,733 s) against the old code's fp32
    0.7444 on the same 153,760 candidates: **3.50×** uncapped. With the cap, the 40 × 32 ratio
    (bf16 + cap / bf16 = 0.637) puts a full `[S50b]`-style read at ~0.136 s/candidate, ~5.5× [d].

- **`[S50b]`'s bridge reference, re-drawn under bf16 + cap 256** (Leo's ruling 2026-11-04: re-draw, not
  `--no-bridge`) [m].
  - **The job.** The fp32 reference's own job: v5e `none`, s43f-none-s1 step 252,300 = epoch 100, test1000
    (sha 6d09b412…) × 160, l1seq 512 / T 0.7, plus `--precision bf16 --abort-after-step 256
    --record-ids`.
  - **Where and when.** ws-rtx4090, torch 2.11, frozen archive of f66fed1. The manifest's
    `code_git_sha` reads `unknown` because the archive has no `.git`; its `CODE_SHA` file says f66fed1.
    Drawn 21:35Z 4 Nov – ~01:36Z 5 Nov.
  - **Speed:** 0.0904 s/candidate. The same card drew fp32 l1seq jobs at 0.428 (SCHEDULE.toml), so
    ~4.7× [d, different jobs].
  - **Aborted by the cap:** 26,392 (16.5%).
  - **Verification.** node1, `--citations off` like the fp32 reference: 133,608 verified candidates,
    43,257 distinct, 731 accepted, 0 decode errors.
  - **Output:** `/data/scmd/scratch/v6/bridge-ref/none-l1seq-bf16cap256-s1-e100.per_target.jsonl`.
    Its sampler signature is `l1seq/steps=512/T=0.7/abort_after_step=256/precision=bf16`, 119 floor
    targets as before. This is `BRIDGE_REFERENCE_FAST`, `[S50b]`'s default bridge, and the emitter
    resolves it.
  - **Verifier drift, the V6b specialist's control:** today's v5e-verify (`--citations off`, the
    re-draw's argv and checkout) on a seeded 100-target subset of the fp32 reference's own draws
    agrees with its original verdicts on 6,672 of 6,672 distinct keys. That is 64 accepted, 0
    disagreements of any class, 0 accepted flips. So the two references differ ONLY by precision and
    cap.
  - **The paired read** (REPORT-ONLY; `tools/measure/bridge_pair_read.py`,
    `/data/scmd/scratch/v6/bridge-ref/pair-read/bridge_pair.json`). bf16 + cap minus fp32 on v5e
    `none`, 1,000 targets, the scorer's bootstrap:

    | pass@k | fp32 | bf16 + cap | delta [CI95] | p |
    |---|---|---|---|---|
    | 1 | 0.21037 | 0.21026 | −0.00011 [−0.00101, +0.00077] | 0.83 |
    | 8 | 0.25796 | 0.25740 | −0.00055 [−0.00234, +0.00122] | 0.56 |
    | 32 | 0.29263 | 0.29198 | −0.00065 [−0.00374, +0.00250] | 0.69 |
    | 128 | 0.33149 | 0.33014 | −0.00135 [−0.00708, +0.00432] | 0.65 |

    Solved targets 338 vs 336 (7 fp32-only, 5 bf16 + cap-only); accepted draws 33,659 vs 33,641.
  - **What it means.** This is a second checkpoint (v5e `none`, epoch 100) on the full test1000,
    beside A1's control. It shows the two pins together, at the read's own metric, indistinguishable
    from zero. At pass@32 the shift is −0.0007, against the bridge's 0.02 tolerance.

## 5 · What is not claimed

- **The bf16 + cap speed-up on a full read is derived, not measured** (~5.5× [d]): the full slice was
  drawn uncapped (3.50× [m]), and the cap's ratio comes from the 40 × 32 sample.
- **The AR and DV paths are proven bit-identical at unit level only.** Neither arm has a real draw to
  byte-compare against; the tree sampler is untouched.
- **bf16's effect is measured on ONE checkpoint and slice** (A1 1x, mathlib): indistinguishable from
  zero there. Another arm or epoch is not covered. `config/gates.toml` records that argmax agreement
  is not exact in general (`bf16_argmax_agree` 0.995469, GAP-M3-003), so bf16 draws remain a different
  sample, never paired with fp32 ones.
- **The cap makes gold proofs longer than 256 tokens undrawable** (~1–3% of the v5e fit).
- **The cap cannot be applied exactly to already-drawn arms.** Records before this branch keep only
  the batch's `steps_taken`, not each row's done step. At P = 128, 15.6% of A1's rows are ambiguous,
  including 439 accepted draws. That is why the ruling adopts both knobs at a read boundary, `[S50b]`.
- **The bridge question is settled** (Leo, 2026-11-04: re-draw). `[S50b]`'s reference is the bf16 + cap re-draw
  above. Its pairing keeps `[S50]`'s disclosed citations asymmetry: arm on, reference off.
