# V-C3a — the premise–premise mention graph as an encoder attention bias: pre-registration (STUB)

**Status: STUB, UNSIGNED.**
- Drafted 2026-10-26 by WP-S2 for the science session.
- Nothing here is a `config/gates.toml` row.
- Every design default is marked **OPEN** and is the maintainer's to rule. A signature may adopt or reject the rules
  below, but never move them after a number exists.
- Register row: **X-091** (CODE PARTIAL).
- Code: branch `v6/wp-s2-mgraph` (cut from `v6/gen1` 40ee9ec; commits 7f8ec4f … 7467c78).

**Motivation.** The science audit (`scmd-science-audit-2026-10-24` §2.2, §2.4, §3.4) found that the v6 view carries
dependency structure only through shared index tokens. Mentions from one slot to another reach the decoder memory
only, with no edges, order or depth.

## 1. Question
Does giving the encoder the premise–premise MENTION GRAPH as structure improve verified proving on v6b? The
comparison is against both (a) A0 and (b) the same block without the graph. The structure is one attention block
over the K pooled slot vectors, whose logits are biased by the directed mention edge type.

## 2. Arms
All arms are on the v6b encode view `corpus_v6b_ml_view` (`view_id 6e3dd3e5…`, 529,986 rows).

| arm | config | model tier | params | what differs from A0 |
|---|---|---|---|---|
| A0 (X-081; s2 = X-089) | `pilot40m-v6-none.toml` | `pilot_v6` | 47,744,513 | — |
| **V-C3a** | `pilot40m-v6-mgraph.toml` | `pilot_v6_mgraph` | 47,876,657 (+132,144, +0.277%) | the block, with the graph bias |
| **twin** (graph-blind) | `pilot40m-v6-mgraph-attend.toml` | `pilot_v6_mgraph_attend` | 47,876,609 (+132,096) | the block, no edge table, no `b_T` |

**Configs.** Each is `include = "pilot40m-v6-none.toml"` plus `run.tier` and `run.model_tier`.
- Against A0, the resolved diff is those two keys, and `matched_pair_diff` reads `model_tier` alone (tested).
- Everything else is A0's:
  - the view, split and population;
  - the schedule (R19): a trunk of 90 epochs (745,380 steps); the 1x read at epoch 30 (step 248,460), branched from
    `step_00231896`; the 3x read at epoch 90;
  - the eval and the checkpoints.

**The block** (`scmd.model.slot_graph.SlotMentionBias`) runs after slot pooling and before late anchoring.
- **Architecture:**
  - pre-LayerNorm;
  - Q/K/V `d -> 64` (8 heads x 8);
  - scores `QKᵀ/√8` + `Embedding(5, 8)[edge type]` + `b_T[h]` on keys the target mentions;
  - padded keys masked;
  - out projection `64 -> d`, zero-initialised;
  - `pooled' = pooled + Δ` on real slots.
- **Where the refined slot vectors go:**
  - the anchors in the target stream and the slot memory;
  - the pointer key;
  - the decoder's `pointer_input` / `core_input`.

**The graph** is read off the model's own index-token match, plus the core-token match under `core_shown`. There is
no batch channel.
- `A[i, j]`: slot i's live tokens name slot j's constant (i != j).
- `T[j]`: the target names slot j.

## 3. Contrasts
1. **V-C3a vs A0** — the arm as built (graph + capacity). PRIMARY.
2. **V-C3a vs twin** — the graph's effect at matched cross-slot capacity. CO-PRIMARY for attribution: a win in (1)
   that does not survive (2) is a capacity effect, and is reported as such.
3. **twin vs A0** — the capacity alone. REPORT-ONLY.

## 4. Seeds and initialisation
**Seeds.** Seeds **s1 and s2** for the arm and the twin, with `run.init_seed_from_run = true` (A0's setting), so each
seed has a distinct init.

**Shared init within one seed.** The arm, the twin and A0 share every common tensor bitwise at init.
- The block is drawn from `derive(init_seed, "mgraph")` after the shared draw and R9's solve. This is tested at the
  small tier. At the pilot, the arm's R9 record equals A0's to 1e-12, and the global RNG ends where A0's does.
- The block's `out` is zero, so **step 0 is A0's function** (tested bitwise in eager fp32).
- Q/K/V are identical in the arm and the twin at one seed.

**Second seeds.** A0's s1 is X-081 and its s2 is X-089. **Two seeds each** for the arm and the twin is the ask,
because the graph effect is expected to be small (§7). Scheduling the second seeds is the second-seed rule's call.

## 5. The read
The read is the measurement contract (WP-S1, merged into `v6/gen1` at e1369bb); it is not restated here. It uses:
- verified pass@32 on the mathlib slice by **gold length** (the contract's bins), read **arm vs twin** as well as
  arm vs A0;
- the **non-gold** stratum;
- **l1seq at Ly**.

The decision rule, the CI method, multiplicity and the population are the contract's. This stub fixes only:
- the three contrasts (§3);
- that contrast (2) is read in every stratum where (1) is;
- the kill rule (§6).

## 6. Proposed kill rule (OPEN)
**The rule.** Stop the arm if `mgraph_out_ratio` (‖Δ‖/‖pooled‖ over the probe batch's real slots) is **< 0.01 at the
first probe read at or after epoch 10**.
- Epoch 10 is step 82,820. With `[eval].every_steps = 5000`, that read is step 85,000.
- Below this threshold the block contributes under 1% of the pointer key's norm, and the run is A0 plus inert
  weights.

**Report-only beside it:**
- `mgraph_bias_ratio`;
- `mgraph_edge_lift` (1.0 = attention ignores the graph);
- `mgraph_edge_density`;
- `mgraph_ex_with_edge`.

The twin is not killed by this rule.

## 7. Unmatched items and measured risks
**Unmatched by design:**
- +132,144 parameters (0.277%).
- The FLOP term: +37.7 MFLOP forward per example at K = 128 under the dense count (+0.0033% of it), or +0.018% at
  real lengths (63 slots x 60 tokens, Ly 64).
- The added cross-slot capacity, which is what the twin prices. The twin has 48 fewer parameters than the arm.

**Measured on the v6b view** (2,000 train rows, seed 1, epoch 0; `tools/measure/v6_mgraph_density.py`):
- every example has an edge;
- 154.26 directed edges per example (median 156), over 63.5 slots;
- density 0.0396 (per-example mean; 0.0342 pooled);
- the target names a slot in 99.45% of examples;
- a gold→gold edge appears in 40.56% of the 1,489 examples with ≥ 2 gold slots.

The view's holes and the assembled ids give the same graph on all 2,000 rows. The model's graph equals both on 256
real rows (measure tier).

**Risk 1 — context-status exposure.** Within an example, a slot's in-degree separates gold from the other slots.
- Gold vs every other slot: AUC **0.174** (0.826 folded; 0.229 pooled). Gold slots are mentioned *less* than context
  slots, which the cutoff deals from the target's and BASE's own dependencies.
- Gold vs distractors only: AUC **0.541** (0.594 pooled), close to chance.
- So the graph hands the block a status tell ("low in-degree ⇒ not context") that A0 can reach only indirectly. A
  gain may then be the block discarding context rather than composing premises.
- Proposed report-only diagnostics:
  - pointer mass on context slots, for the arm vs A0 vs the twin;
  - the gain restricted to examples whose gold slots' in-degree is at or above the context median.

**Risk 2 — the design may be null.** `anchor = "late"` already adds slot j's vector at every position that names j,
in the slot memory the decoder cross-attends to, so a one-hop link is already readable. One block of slot attention
may add nothing the decoder could not assemble itself. A null on (2) is a valid, reportable outcome, and the twin
makes it attributable.

## 8. What the GPU pre-flight must measure (before either arm trains)
1. **ms/step** against A0 on the same card and pre-flight queue. Proposed bar: **≤ 1.02x** A0.
2. **Peak VRAM** with one eval read (the in-loop five-slice eval) **and one mgraph probe read** (64 rows, 16 at a
   time, eager, `no_grad`) inside the measured window.
3. **Recompiles per K bucket** (16 / 32 / 64 / 128). The block adds `(B, K, K)` shapes, and the count must not exceed
   A0's.
4. **Step-0 loss equal to A0's** at the same seed.
   - It is bitwise in eager fp32 by test; under compile + bf16 the pre-flight states the tolerance it measures.
   - The probe's step-0 `mgraph_out_ratio` must be exactly 0.
5. **Bitwise kill-resume on the GPU.** The CPU smoke showed it. The edge-table embedding's CUDA backward is the one
   new op whose determinism only a GPU run can show.

## 9. Defaults OPEN for the maintainer
1. **Edge source:** whole-slot edges (a mention anywhere in the slot stream, companions included, cut at Lp = 256)
   vs own-statement edges (the slot's own view only).
2. **Edge types:** five directed types (none, i->j, j->i, mutual, self) vs an undirected or binary bias.
3. **The target key bias `b_T`** on slots the target mentions.
4. **Core-token edges** under `core_shown`: a slot showing an ambient core constant is a node like any other.
5. **Block size and placement:** d_attn 64 (8 x 8), one block, after pooling and before late anchoring.
6. **The twin's parameters:** the twin **does not build** the edge table and `b_T`. This is the same function as
   freezing them at 0, keeps its checkpoint distinguishable by `tier_of_checkpoint`, and costs 48 parameters.
7. **What the probe reads:** the **raw training weights** (not the EMA), on 64 train rows evenly spaced over the
   universe, at epoch 0, at step 0 and at `[eval].every_steps`.
8. **The kill rule:** its threshold (0.01) and epoch (10).

## 10. Found during the build, recorded here because they bear on the read
- **fp32 losses for an fp64 model.** `MdlmObjective.score_positions` returns per-position losses in fp32 even for an
  fp64 model. The equivariance test therefore computes cross-entropy on the fp64 logits.
- **Thread count is unpinned.** `tools/smoke/v6_micro.py` does not pin torch's thread count. On a loaded node1 that
  moved step time 4–8x with bit-identical losses.
- **GPU determinism is open.** The GPU determinism of the 5-row edge-type embedding's backward is unverified; see
  pre-flight item 5.
