# P14 — caveats

What will bite, in the order it will.

## 1. The truncated schedule — GAP-RUNS-019, and it has already bitten three times

`total_steps = steps_per_epoch × epochs` (`scmd/train/run.py:415`); `--steps` sets only how many
steps run (`run.py:1330`). Nothing joins them, so a 4,000-step arm of a 100-epoch config completes
**1.5%** of its cosine. Measured in the store: `sweep-lr-lr1e3` ends at 9.9986e-4 against a peak of
1e-3.

**It is not a bug in `--steps`.** Decoupling is correct for `--resume`, which runs a slice of a
longer schedule. Redefining the flag would silently redefine S16, which passes `--steps 60280`. The
fix is a new key.

**Three artifacts are affected and all three are kept**: `$data_root/data/sweeps/lr.json`,
`.../warmup.json/warmup.json` (note the directory bug, §4) and S16's smoke arms. They are the
evidence for `doc/training-retrospective.md` §5; deleting them leaves the finding as prose.

## 2. MICRO cannot rank depth against width, and the reason is in its own comment

The 16,384-token vocabulary is fixed by the data contract, so shrinking `d` shrinks the body
quadratically and the embedding only linearly: **MICRO puts 39.0% of its parameters in the embedding
against the pilot's 17.8%** (`configs/micro.toml`, asserted in `tests/unit/test_micro_tier.py`).
That is `zhao2026mobilellmr1`'s confound reproduced inside this project's own design, and it distorts
exactly the axis it would be used to rank.

**MICRO can rank** body-local, direction-preserving changes: activation / GLU at iso-parameters, FFN
multiplier, norm placement, positional scheme (F-12), weight reuse and recursion (F-19's
first-ranked family), cross-attention K/V caching. **It cannot rank depth-vs-width.** F-9's
encoder-deep arm runs at pilot width or not at all.

## 3. Architecture axes are not in the config, and choosing how to reach them is a real decision

`d`, `n_enc`, `n_dec`, `h` live in `scmd.model.scmd.TIERS`, not in any TOML — `tools/sweep.py`'s
`BATCHES` comment says so and excludes them deliberately. Two routes: new `TIERS` entries
(permanent, hashed, heavier) or `tools/measure/arch_bench.py`'s `Variant` mechanism, which already
patches `FeedForward.__init__` for fractional widths and carries the right doctrine — *if a variant
using it wins, the knob becomes a real config field in the commit that adopts it, not before*.
`arch_bench.py --tier` currently accepts only `pilot`/`main`. **TO-PLAN §4 calls this "the item's
first design decision" and it still is.**

## 4. Two `tools/sweep.py` bugs that will cost a batch if unfixed

- **`--out` is treated as a directory.** `out_dir.mkdir()` on a path ending `.json` is how
  `$data_root/data/sweeps/warmup.json/` became a *directory* containing `warmup.json`.
- **Run ids are hardcoded** `f"sweep-{batch}-{arm}"`. Changing `configs/micro.toml` moves its
  `config_hash`, so reopening `sweep-lr-lr3e4` raises `ProvenanceDrift`. A `--tag` is needed, and the
  old artifacts must not be overwritten.

## 5. The paired estimator is wired now — but not for the two committed batches

**Repaired 2026-08-09.** `tools/measure/heldout_loss.py` persists the per-chunk vector per
population, and `tools/sweep.py` pairs every arm against the best one, reporting
`Δ / se_delta / z / pairing_gain` and naming any arm with `|z| < 2` as **unresolved at this budget**
per `objective.md` clause 2.

Why it matters, on synthetic vectors with a realistic between-chunk spread: a delta of **0.004** that
an unpaired SE of **0.0210** leaves indistinguishable from zero is resolved at **z = 88**, a
**465×** gain. That is the `warmup` batch's exact situation — spread 0.0169 inside `se_unpaired`
0.0210.

**What it does NOT fix.** The two 2026-08-09 artifacts were written before the persistence change,
so they carry no per-chunk vectors and **cannot be paired post hoc** — the sd of a difference is not
recoverable from two marginal sds. `_pair_against_best` says so per arm rather than inventing a
number. Those batches need re-running anyway for GAP-RUNS-013, so nothing is lost.

Note also that the committed batches scored `--limit 4096` of the 24,029 held-out rows, not all of
them — cheap enough to rank, and not the full-curve population.

## 6. `overfit_batch`'s lesson: the full budget is always spent

`scmd.model.sample.overfit_batch` is `[S10]`'s gate and its docstring already records the trap:
stopping at the crossing makes the reported loss always land just under the bar (0.0470 / 0.0480 /
0.0491 over three seeds — a measurement of the stopping rule, not of the model). **Any score in this
phase must have the same property**: fixed budget, read at the end, never early-stopped on the
quantity being reported.

## 7. The laptop is the host, and it is thermally real

Measured while the committed batches ran: ~35 min per 4,000-step micro arm; mean 0.55 s/step rising
to ~0.76 s after ~2,500 steps at 87 °C under the software power cap. Budget from the *late* rate, not
the early one. And node1's micro-tier step time is **unmeasured** — scaling the pilot's 459 ms by the
21.3% FLOP share suggests ~100 ms/step, but small-GEMM efficiency loss makes 150–200 ms likelier.
**Do not budget from that number without measuring it.**

## 8. The C2 miniature needs a corpus subsample, and the blocker is now half-gone

`configs/micro.toml`'s own comment: a faithful miniature holds ~100 passes over a corpus scaled to
the model, which needs a subsample; `shard_identity` refuses `n != spec.n_examples`; and the schema
key was blocked because `config_hash` is in `IMMUTABLE_PROVENANCE` and moving `ar40m.toml`'s hash
while that arm trained would break `--resume`. **The arm has finished**, and an `_OPTIONAL` key
declared in `micro.toml` alone moves no existing hash — so the remaining work is
`shard_identity` comparing against `min(n, subsample_n)` and folding the subsample and its seed into
the identity dict, so a re-partition is visible rather than silent.

**Held-out comparability is preserved for free**: a subsample shrinks only the train side; the
complement stays the same 24,029 rows under the same `design_sha`.

## 9. `MATCHED_FIELDS` can make a correct answer unusable

`weight_decay` is graded **contradicted** because `xu2026dataconstrained` measures the
AR-vs-diffusion verdict *inverting* when it is tuned per arm — and R4's matched-pair rule forbids
varying it per arm. A correct sweep result on that axis is then a pre-registration question, not a
tuning one. Know which axes this covers before spending nights on them.

## 10. Two hyperparameters cannot be reached at all until the plumbing lands

`betas` and `eps` are hardcoded at `scmd/train/loop.py:274-275` and absent from `_SCHEMA`
(`scmd/train/run.py:106-119`) — unreachable from TOML *and* from `--set`. And there is no
`nn.Dropout` anywhere in `scmd/`, so the axis `xue2023repeat` measures at **+1.2 under repetition**
does not exist as a feature. Both are Stage 0 work, and neither is a sweep until then.
