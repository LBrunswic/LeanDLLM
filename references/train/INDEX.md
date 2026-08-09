# Training knowledge base — what THIS corpus and THIS model actually do

`references/gpu/` pins the **card**. `references/lean/` pins the **toolchain**. `references/` pins
the **literature**. Until 2026-08-09 nothing pinned the run — which is why `tools/sweep.py`'s own
docstring could say that *"'which architecture' has been answered from the literature (Tier G, 206
entries) and never from this corpus."*

**Its scope is the RUN, not the module.** The name echoes `scmd/train/` = M5, and that is slightly
wrong: this KB spans M2 (the corpus), M5 (the loop) and M7 (evaluation). Read it as "everything a
training run turns out to be", not as documentation for one package.

**This is the place to look before re-deriving something a run already cost.** Not a tutorial: a note
is written only when something in this repo needs it, and every note names that consumer on a
`**Consumer:**` line that `tests/unit/test_train_kb.py` requires.

## How a claim is pinned — three layers, split by cost

The other two measured KBs get byte-stability for free: a Lean probe re-elaborates in seconds, a GPU
probe re-runs in minutes. **A training observation costs GPU-hours and is not reproducible across
hosts at all.** So the axis is split, and only the cheap layer is a probe.

| layer | evidence | property |
|---|---|---|
| **1 — derived probe** | `tools/measure/train_probes.py` recomputes a statistic from a FROZEN input, digested by sha256 into the fixture | byte-stable **conditional on the input digests**, which live in the fixture beside the observations |
| **2 — draw** | a training run, a pass@1 campaign, a throughput pass — a row in `draws` carrying host, commit, config digest, seed, torch, driver, idle attestation, GPU-hours | not re-runnable; replaced by **arguing from ratios and within-arm comparisons**, and by keeping a superseded draw beside its successor |
| **3 — external** | the literature, cited by bib key | `references/` owns it; a note here never restates a paper |

**Conditional stability is the honest replacement for the unconditional kind**, and it keeps the
doctrine intact: if a digest moves, that is a fact about an artifact having been re-measured, and
recording it needs `--force`. The Lean KB's rule reads across unchanged — *a diff is a fact about the
world having changed, not a stale fixture.*

**Registry: 6 probes.** Derived from `tools/measure/train_probes.py` by `tests/unit/test_kb_status.py`
rather than read from this line.

```bash
make train-probes                                              # recompute; refuses a silent change
make train-probes-force                                        # record a change deliberately
SCMD_TIERS=unit    python -m pytest tests/unit/test_train_kb.py          # consistency, no GPU
SCMD_TIERS=measure python -m pytest tests/unit/test_measure_train_kb.py  # against $data_root
```

**Nothing here can satisfy a `required_measurement`.** `scmd/model/cli.py throughput` and the stage
measurement passes remain the only programs that can, exactly as `gpu_probes.py` and `arch_bench.py`
cannot. `train_probes` appears nowhere in `config/gates.toml`, and a test asserts it.

## The notes

| note | what it pins | probes |
|---|---|---|
| [learning-curves](notes/learning-curves.md) | **C2 measured** — both arms past their optimum, in opposite degrees; the 14.68× degradation ratio | `TL-*` |
| [arm-comparison](notes/arm-comparison.md) | the first internally-matched pass@1, and its decoding-vs-proving decomposition | `TV-pilot-arm-gap` |
| [pass1](notes/pass1.md) | the ambient floor that beats both arms, and why **C1's regime may not be what is measured** | `TV-ambient-floor-beats-both-arms` |
| [run-mechanics](notes/run-mechanics.md) | what `retain = 16` destroyed, and what a fault costs beyond the work lost | `TR-retain-destroyed-a-curve` |
| [hyperparameters](notes/hyperparameters.md) | **THE REGISTER** — every shipped value on five axes, of which only the first is its value | — |
| [corpus](notes/corpus.md) | what the model is actually shown: the split intersection, the zero-gold third, the `<pad>` fraction | — |
| [sampling-defects](notes/sampling-defects.md) | the one number this KB needs from the sampler axis, which is P8's | — |
| [measurement-inventory](notes/measurement-inventory.md) | what is declared and not computed — `[S17]`'s six unimplemented rows | — |

## The findings

Facts nothing in the repo recorded before, each with its probe or its pointer.

1. **Both arms were past their optimum at epoch 100, in opposite degrees** — SCMD by +0.71%, AR by
   **+108.49%**. Training loss was still falling on both, which is precisely why reading it was
   misleading: `doc/review-2026-08-08.md` §3 concluded "under-trained" from three training-set
   signals, and the held-out curve reverses it.
2. **C2 has a number for the first time: 14.68×** on the late-window degradation rate, ≥10× on useful
   epochs. Stated as a within-arm ratio because the two estimators are different estimands.
3. **`ckpt.retain = 16` destroyed epochs 17–84 on both arms** — 68 of 100 — and 14.2% of SCMD's total
   descent happened inside that hole with no witness.
4. **A zero-parameter policy scores 2.465× the 47.2M arm.** Admissible by construction through
   `verify.py:536`'s `_challengeable`, so it is a code path rather than an accident.
5. **Most of the SCMD arm's successes are not selection.** 50 of 83 verified draws are `rfl`, 55 are
   `zero_gold`, and 59 cite no `BASE` name at all — which is why `references/STATUS.md` grades C1
   literature-only.
6. **No hyperparameter in this project has ever been chosen by a search on this corpus**, and four
   were unreachable from any config until 2026-08-09.

## Its own failure mode

The Lean KB's is **staleness** (Lean moves). The GPU KB's is **transfer** (a laptop figure reads as a
node1 one). This one's is **provenance decay**: every observation is derived from an artifact that a
retrain, a prune or a `$data_root` cleanup can destroy, and `TR-retain-destroyed-a-curve` is that
happening once already. The digests in the fixture are the guard — they turn "this number came from
somewhere" into "this number came from these bytes".

`OPEN.md` carries what this pass could not settle.
