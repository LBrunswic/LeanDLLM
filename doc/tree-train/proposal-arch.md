# Proposal: model architecture and encoder/decoder size, paths A (tree) and B (flat)

*Analysis, not evidence.* Written 2026-10-12 on node1, `exp/tree-train` (7c59675 plus an uncommitted
tree). No GPU was used.

- **[m]** is a measurement already on record.
- **[d]** was derived here on the CPU, from `ScmdConfig.expected_params()` or by re-running
  `doc/v5e-review-2026-10-05/geometry/ratio.py` over its 4,000 loads.
- **[est]** is an estimate.

## 1. The tree decoder as a minimal delta on `Scmd`

**Config fields.** All default to off, and at those defaults the golden in
`test_model_v5e_defaults.py` must still hold.

| field | default | meaning |
|---|---|---|
| `tree` | False | The decoder runs over a node canvas. |
| `n_cons` | 0 | Constructor rows: the top-500 kinds, `null/k`, the choice atoms, `⟨other/L⟩` and `⟨dotted/k⟩`. Refused unless `tree` is on. |
| `ln` | 0, meaning `ly` | The node-canvas cap. |
| `tree_pe` | `none` | `preorder` reuses `pos_dec`. `struct` adds depth, child index, parent kind, a path code and slot category. |
| `anc_bias` | False | A per-head bias on ancestor-distance buckets. |

The objective policy π (`frontier`, `extension` or `preorder`) is a **run** key, `[objective]
tree_policy`, declared only in new configs. `preorder` requires `causal = True`, which makes the
arm TreeAr. A non-causal `preorder` is refused, so that K8 means one thing.

**New modules.** Each is built only when `tree` is on, and every name is prefixed `tree_`.

| module | parameters [est] |
|---|---|
| `tree_cons`: n_cons × d, used as the constructor input embedding and as the tied output rows | ≈ 276k at n_cons ≈ 540 |
| `tree_depth`, `tree_child`, `tree_cat` (64, 32 and 8 rows) | 53k |
| `tree_path`: `Linear(8·16 → d)` over stacked one-hot branch choices (`shiv2019treepe`) | 65.5k |
| `tree_anc` (h × 16) and `tree_bal` (the R9 scalar for the constructor block) | 129 |

Parent kind reads `tree_cons[parent]` and adds no parameters. The total is ≈ 0.40M, **0.8% of
47.49M**, and `expected_params()` gains a matching `tree` term.

**Init pairing: two traps in the current code.**

- **The init generator also feeds the R9 calibration.** `_init_parameters` draws from one generator
  in sorted-name order (`scmd/model/scmd.py:804`), then hands that same generator to
  `_calibrate_pointer` (:814).
  - `tree_*` sorts last, so the existing draws would survive. The calibration batch, and with it
    the solved balance, would not.
  - **Rule:** skip `tree_*` in the loop. After calibration, initialise `tree_*` from
    `derive(init_seed, "tree")`, then solve `tree_bal`.
- **`pos_dec.weight` sorts between `nf.*` and `ptr.*`** (verified on `MICRO_V5E`). Dropping it in
  tree mode would shift every `ptr.*` draw.
  - **Rule:** always build it. It is the PE under `preorder` and is gradient-free under `struct`.
  - So the first build sets `ln = ly = 512`. Trees have 21 nodes at p50 and 440 at p99 [m], so
    about 99% fit [est]; C1 measures this.

**Test:** at equal `init_seed`, the shared parameters of the flat and tree models are bitwise equal,
and so is `ptr.balance`.

**The output block.** Logits are laid out as `[vocab V_out | pointers K | constructors]`, and
`TreeLayout.col(id, K)` maps an id to its column. Constructors use their own table: growing the
tied `encoder.emb` would change the encoder's draw. Each hole's category masks the illegal columns
to −∞, in training and in sampling:

| hole category | legal columns |
|---|---|
| node | constructors |
| local leaf | local rows |
| global leaf | pointer, core, `⟨self⟩` |
| literal or field | tokens |

The C4 identity test must use the same mask.

**The AR controls.**

- **TreeAr** is the tree model with `causal = True`. It adds no parameters.
- **Flat AR** is `PILOT_V5E.matched_ar()`, at 47,488,513 parameters [d]. It is refused today:
  `check_objective_knobs` rejects the v5e configs' `eos_terminator` and `pad_weight` on the AR arm
  (`run.py:705` here, :694 at 7c59675). Meanwhile `ArObjective` scores the whole `<pad>` tail at
  weight 1 (`objective.py:616`), and under bucketed canvases the length of that tail is arbitrary.

**The ruling the flat AR needs:**

| option | what it does | cost |
|---|---|---|
| (a) **mirror** *(recommended)* | Scores `<eos>` at 1 and pads at `pad_weight` with the same `pad_norm`. | None: the scored set is identical, which is the docstring's own argument. |
| (b) natural AR | Scores up to `<eos>` and no pads. | It departs from the matched-task rule. |
| (c) status quo | Uses an AR config that drops the knobs. | The pair is unmatched. |

**RULED 2026-10-13 (the maintainer): (b) natural AR**, not the recommended mirror. The cost in the
table stands and is accepted: the AR arm is scored on proof + `<eos>` only, while the diffusion arm
also scores the pad tail at `pad_weight`. Built as `objective.ar_scoring = "natural"`
(`configs/ar40m-v5e.toml`); `matched_pair_diff` against X-066 names the objective fields rather than
hiding them.

## 2. The encoder/decoder ladder

Wall-days are scaled linearly in GFLOP from the measured 2+9 runs [m]: 694–913 ms/step, which is
2.03–2.11 days on a 4090 and 2.21–2.67 days on a 5080 (post-mortem §6). That is an upper bound if
part of each step is fixed overhead; effective throughput is ≈ 25 of 161 TFLOP/s [d]. The draw-cost
column is ≈ n_dec/9.

| rung | parameters [d] | GFLOP/ex [d] | encoder share | days, 4090 | days, 5080 | draw cost |
|---|---:|---:|---:|---:|---:|---:|
| **2+9** (shipped) | 47,488,513 | 270.9 | 0.537 | 2.03–2.11 [m] | 2.21–2.67 [m] | 1.00 |
| 4+7 | 45,389,313 | 388.5 (1.43×) | 0.748 | 2.91–3.03 | 3.17–3.83 | 0.78 |
| 6+5 | 43,290,113 | 506.1 (1.87×) | 0.862 | 3.79–3.94 | 4.13–4.99 | 0.56 |
| 3+4 (iso-compute) | 29,649,409 | 274.2 (1.01×) | 0.795 | 2.05–2.14 | 2.24–2.70 | 0.44 |

**Measured 2026-10-13 [m]** (node1's 4090, `plan/queue/2026-10-13-node1-flat-preflights.toml` at `bc173f3`,
400 optimizer steps each at the shipped micro 8 × accum 8, compiled; ms/step is the median of steps
201–400, days are that × 252,300 steps, so a projection [d] from a short run, not a full-run figure):

| rung | peak VRAM | ms/step (p90) | days, 4090 [d] | host PSS |
|---|---:|---:|---:|---:|
| 4+7 | 11.52 GB | 772.5 (926.5) | 2.26 | 4.38 GB |
| 6+5 | 14.04 GB | 892.4 (1,147.4) | 2.61 | 3.87 GB |
| 3+4 | 8.30 GB | 633.1 (770.4) | 1.85 | 3.86 GB |
| X-074 flat AR (2+9, causal, natural) | 9.00 GB | 693.3 (856.0) | 2.02 | 4.25 GB |

Every rung fits the 24 GB card at micro 8, so no micro/accum re-cut is needed. The linear-in-GFLOP column
above overstates the encoder-heavy rungs by 25–34%: 6+5 costs 1.29× the 2+9's measured 694 ms, not 1.87×.
That is the fixed-overhead caveat the scaling note states, and it makes 6+5 ~2.6 days, not ~3.9.

**Corrections to the shared context [d]:**

- **4+7 and 6+5 are not iso-parameter.** They have 4.4% and 8.8% fewer parameters than 2+9. The
  exact iso-parameter swap is 6+6, at 44,070,912 against 44,071,936 body parameters, and the
  2026-10-05 ruling excluded it.
- **3+4 has 29.65M parameters, not ≈ 22M.**
- **The tree canvas does not lower the layer-cost ratio to 3.5–4×.** With buckets, at Ln = 1.3–1.6×
  Ly a decoder layer costs 14.5–15.0 GFLOP, so the ratio is **5.0–4.8×**. The memory read (3,685
  tokens) is 93% of a decoder layer's cost and does not scale with the canvas. A 2+9 tree step costs
  **1.02–1.04×** a flat one.

**Sampling.**

- **The encoder runs once per draw.** It costs 24.2 GFLOP forward per layer, and the K/V projection
  costs 3.9 GFLOP per decoder layer, paid once under `--shared-memory`.
- **Each decoder step costs 8.2 GFLOP per layer at canvas 512** (1.0 at canvas 64).
- **So decoder steps are ≥ 96% of a 32-step draw and 99.8% of a 512-step sequential draw [d].**
  - 6+5 cuts a sequential draw by **44%**, and 3+4 by 56%.
  - Measured [m]: sequential costs 2.70 s against 0.19 s per draw, and early exit divides it by
    5.2–6.4×.
- **A tree sampler takes at least depth steps** (10 at p50 [m]) when it fills the frontier in
  parallel, and about 1.29× flat-sequential when it fills sequentially [est]. Both scale with
  n_dec.

**The question and its horizon.** At fixed data and **e100**: does moving depth to the encoder
change complement pass@32, with the gold-slot-rank guard reported beside it, by enough to justify
the sampling saving?

- **3+4 asks a different question:** at 2+9's compute, is one encoder layer worth five decoder
  layers? Its parameter count also changes.
- **e16 and e50 are report-only.** A ranking has inverted between e50 and e100 before
  (`doc/lr-review-2026-09-20.md` §5), and capacity acts under repetition.

**Do not screen at `micro_v5e`.**

- At d256 the cost ratio between encoder and decoder layers differs.
- At e16, pass@32 is .019–.028 with standard error ≈ 0.005 [d], which is about the size of the
  differences between rungs.
- The inversion risk above applies.
- Use micro only as a smoke (build, step, full-shape memory pre-flight).

**6+5 contradicts the 2026-10-05 ruling** ("encoder-heavy shapes are out"). The new fact since that
ruling is the sequential sampler's 15–18× decoder cost. Run 6+5 only if the ruling is reopened
**and** 4+7 is not worse than 2+9.

**RULED 2026-10-13 (the maintainer): the 2026-10-05 ruling is reopened and 6+5 runs NOW**, beside
4+7 and 3+4, not gated on 4+7's reading. Tier `pilot_v5e_e6d5`, `configs/pilot40m-v5e-e6d5.toml`.

## 3. Seed hygiene

`run.init_seed_from_run` already sits **uncommitted** here (C0).

- It is declared at `run.py:155-159`, `:471-473` and `:609`.
- It is wired at `:2286-2290`, where `build(tier, init_seed=spec.seed)` runs only when the flag is
  on.
- The default, False, is today's behaviour bit for bit.

What this proposal adds:

1. **Every new campaign declares it `true`.** The scorer gets a `distinct_init` validity row, read
   from the run manifest, which refuses seeds that share an `init_seed`.
2. **`init_seed` is recorded in the manifest and in the checkpoint.**
3. **The R9 file is per run,** because `init_seed` also seeds the calibration.
4. **Arms at the same seed share their init** for every common parameter, by §1's rule. Rungs
   cannot be paired, because their shapes differ. That keeps [S43f] `none` valid as the 2+9
   comparator, but its seed spread excludes init variance and so **understates** run-to-run
   variance.

## 4. Open questions

1. Which flat-AR option, (a), (b) or (c)? **Ruled 2026-10-13: (b) natural AR** (§1).
2. Is 6+5 admissible under the 2026-10-05 ruling? **Ruled 2026-10-13: reopened, runs now** (§2).
3. What do C1's Ln and `n_cons` come to? If p99 > 512, either the `preorder` PE is capped or the
   init pairing is lost.
4. What does `anc_bias` cost? It moves attention off flash SDPA, and that is unmeasured.
5. What is the VRAM of the encoder-heavy rungs? 2+9 peaked at 7.40 GB on a 5080 [m].
6. Is the gold-slot-rank guard report-only or gating?

## 5. Experiment arms

Every arm runs two seeds with distinct init, is drawn within one card class, and is read at
complement pass@32 at e100.

| arm | knob | comparator | code |
|---|---|---|---|
| L1 (X-074a) | 4+7 | [S43f] `none` s1/s2, same card class | config plus tier |
| L2 (X-074b) | 3+4 (iso-compute) | same | config plus tier |
| L3 (X-074c) | 6+5 | same | config plus tier; gated on Q2 and L1 |
| T-AR (X-067) | `causal` on the tree model | X-066, same seeds and card | C3–C5 |
| F-AR (X-073) | `causal` on the flat model | a 2+9 `none` rerun with distinct init | ruling Q1 |

X-066 stays at 2+9, so that tree-versus-flat is not confounded with shape. The tree goes onto a
ladder winner only after both have read. `tree_pe` and `anc_bias` (X-069) belong to the graph
block.

## 6. Costs and kill conditions

Card-days for 2 seeds, 4090 / 5080 [est]. Draws are priced at the 32-step rate: about 15
card-hours per run, from 88 over six runs [m], scaled by draw cost. Sequential or AR draws multiply
the draw term by about 2.3–3.5×.

| arm | 4090 | 5080 |
|---|---|---|
| L1 | 6.8–7.0 | 7.3–8.6 |
| L2 | 4.7–4.8 | 5.0–6.0 |
| L3 | 8.3–8.6 | 9.0–10.7 |
| T-AR | 5.4–5.6 (7.1–8.7 at the AR draw rate) | 5.8–6.8 (7.4–9.9 at the AR draw rate) |
| F-AR | 5.3–5.5 + AR draws | 5.7–6.6 + AR draws |

The flat ladder L1 + L2 costs **≈ 11.5–14.6 card-days**.

**Kill and refusal conditions:**

- **Merge refusal.**
  - Any inert hash moves on `micro_v5e` or `pilot_v5e`.
  - Or the flat and tree models are not bitwise equal at equal `init_seed`.
- **Launch refusal.**
  - Arms paired across card classes.
  - Seeds that share an `init_seed`.
  - A `population_sha` mismatch.
  - No per-run R9 file.
  - `ln > ly` under `preorder`.
- **Re-price.** After 2,000 steps, ms/step falls outside 0.8–1.2× of the prediction: re-derive the
  queue timeout (post-mortem defect #3).
- **Stop for cost** (an inversion risk accepted in advance). At e50, the rung trails 2+9 by more
  than 0.03 on pass@32. That is 5× [S43f]'s e50 seed spread of 0.006 [m], and three quarters of the
  +0.040 gained from e50 to e100. The stop is never applied before e50.
