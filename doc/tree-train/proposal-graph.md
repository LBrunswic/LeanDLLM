# Proposal — graph embedding: (i) tree structure in the decoder, (ii) the signature-graph channel

*Analysis, not evidence.* node1, 2026-10-12, `exp/tree-train`. No new measurements; **[est]** = my estimate.

## 1. Design (i): proof-tree structure as the decoder sees it

**Seam.** `Scmd.decoder_input` (`scmd/model/scmd.py:1088-1114`) builds
`emb(tok) + pos_dec(arange(Ly))` plus the pointer input. `DecoderLayer.forward`
(`layers.py:442-459`) hard-codes `key_padding_mask=None` on self-attention, because flat `<pad>` is
predicted. No layer takes an attention bias.

**Path A.** A node's structural features are fixed once its parent is expanded (arity and `null/k`
list lengths are chosen there), and later expansions never change them. A pre-order index does
change, since every insertion shifts the nodes after it. Modules are top-level, prefixed `tree_`,
and built only when their knob is on.

| module | what | params at d=512 |
|---|---|---|
| `tree_depth` | `Embedding(65, d)`; measured depth max is 64 (spec §4.1) | 33,280 |
| `tree_child` | `Embedding(33, d)`: child index 0…31 plus an overflow bucket (max arity is not measured) | 16,896 |
| `tree_parent` | the parent's constructor id read through the existing `emb` table, which `TreeLayout` gives a row per constructor | 0. A separate table would be 264,192 at `n_cons` = 500 |
| `tree_slot` | `Embedding(32, d)` over the hole's legality category (the number of categories is to be measured) | 16,384 |
| `tree_path` | `Linear(72, d)` over the branch choices of the last 8 ancestors, 8 buckets plus overflow each | 36,864 |
| **total** | | **103,424 (0.22% of 47,488,513)** |

- **Path code.** After `shiv2019treepe` (*"positional encoding scheme to represent node positions
  within trees"*). The note does not quote the paper's parameterisation, so the windowed one-hot
  is my design.
- **Comparator, `tree_pe = "preorder"`.** `pos_dec` indexed by pre-order index in the *partial*
  tree (a frontier hole counts as one node). 0 params.
- **Tree-mode masks.**
  - Self-attention gets `self_mask` (`(B, Ln)` bool): unused canvas rows are padding, not targets.
  - Cross-attention `q_len` is `Ln` (`encode(q_len=…)` already accepts it).
  - The flat path must still pass `None`, **not** an all-True mask. A bool mask can change the SDPA
    backend, which would break the bitwise fixtures.
- **`tree_anc_bias` (optional).**
  - It adds a per-head additive bias `b[layer, head, r(i,j)]`, zero-initialised, over 24
    relations: self, parent, child, ancestor 2–8, descendant 2–8, ancestor >8, descendant >8,
    earlier sibling, later sibling, tactic-chain predecessor, other. That is 24 × 8 × 9 = **1,728
    params**.
  - Clipping the distance follows `shaw2018relative`: *"for k ≥ 2, there does not appear to be
    much variation in BLEU scores"*.
  - Cost: a float bias rules out the flash kernel; `press2022alibi` calls the T5 bias
    *"considerably slower than the sinusoidal approach"*. Relations are int8 `(B, Ln, Ln)`, ~2 MB
    per micro-batch **[est]**, built in collate from parent pointers.
- **Binder back-edges (deferred).** `kogkalidis2024quill`: *"substituting the de Bruijn index with
  a pointer to the node introducing the referent."* A `tree_bind_q`/`tree_bind_k` head over canvas
  states (524,288 params) with a scope mask (term binders: subtree; tactic binders: later
  siblings). Gated on spec §1.5's unmeasured binder census.

**Path B (flat), structure without a tree.** Depth tags or tactic-span ids from the *stored gold*
trees are **not a fair control**: at a masked position they reveal the gold proof's nesting and its
tactic count and lengths, which the sampler cannot know. The tree path's features are legitimate
only because a frontier hole's features are fixed by a parent the model already chose. The fair
counterpart is the **l1 parse state** (`scmd/model/syntax.py`, open holes after each token). It is
computable only over a revealed **prefix**, so only under X-070's block-AR masking and the
sequential sampler: `tree_l1_depth`, `Embedding(33, d)`, 16,896 params, 0 off the prefix.

**Keeping it inert.**

- `_init_parameters` (`scmd.py:795-814`) draws N(0,σ) for every dim ≥ 2 parameter in sorted name
  order from one generator, and **R9 calibration reuses it** (:814). `tree_*` sorts last, so
  existing draws are kept, but any new draw would shift the calibration batch. New modules are
  therefore excluded from the loop and zero-initialised; an embedding still gets a gradient at
  step 1.
- Fixtures: knob off, the plan's hashes (logits, loss, sampler output, RNG, `state_dict` keys,
  `n_params`) are unchanged on `micro_v5e`/`pilot_v5e`; knob on, existing parameters equal the flat
  model's bitwise, and permuting canvas storage permutes the logits (fp32 rel err < 1e-5, [S9]).

## 2. Design (ii): the premise/target signature-graph channel (encoder, both paths)

**What is measured, and the lesson.**

- **[S30] micro.** Best representation arm `tele-bag`: +0.0074/+0.0071 MRR, then a four-seed mean
  of **−0.0094** (t = −0.81; between-seed sd 3.7× the within-run CI,
  `doc/s30-telebag-four-seeds-2026-09-03.md`). `gnnlib`, which *overwrites* `pooled`, flipped sign
  (`doc/s30-screen-2026-08-31.md`).
- **[S34] dual readout** (separately pooled half into the key): **+0.078/+0.115 MRR** at micro
  (`doc/ceiling-review-2026-09.md:144-145`); a null payload gained nothing (:157). At pilot:
  aggregate pass@32 −0.032/−0.011, complement 3/0/0 and 4/1/5, underpowered
  (`doc/s34-pilot-promotion-2026-09-03.md`).
- **Lesson:** content must reach the pointer logit through its own readout, not be mixed into
  `pooled`.

**The v5e refusal** (`scmd.py:389-393`: `dual_key`/`sig_bag`/`gnn_mp` read the padded layout, and
`slot_adj` is v2 `depgraph` data) **stays**. This is a new knob, `sgraph`, requiring `index_pool`.

**The graph, with no new data.**

In v5e a shown constant is written as its slot's index token `η`, and
`SetEncoder._index_positions` already builds `match` `(B, L, K)`. Reshaping its premise half to
`(B, K, Lp, K)` and taking `.any(2)` gives `A_text[i, j]` (slot i's stream names slot j; diagonal
zeroed); `at_t.any(1)` gives target→j. Being a function of the input, it adds no tell. The
alternative, `A_kernel`, comes from the view's `universe/trefs` restricted to shown rows and adds
implicit references the print omits.

**What it adds.** Late anchoring (`encoder.py:579-585`) already puts `slot_in(pooled_j)` at each
`η_j` in the memory, so the decoder sees `A_text`; the pointer key does not (`pooled` precedes
anchoring). The channel adds a **route to the key**, not information.

**Module `sgraph_*`.** The readout is added to the key only. `mem`, `pooled` and `ptr_in` are
untouched.

```
m_j   = LN( W_in · mean_{i→j} p_i + W_out · mean_{j→i} p_i + [t→j]·u )
key_j = ptr_k(p_j) + W_key · m_j          # W_key zero-initialised
```

`p` is `pooled` (`pool_own`); means exclude pad slots; slot permutation conjugates the adjacency,
so the channel is equivariant (fp64 test). It is the dual-key form (a linear map on `[p ; m]` is a
sum of two), keeps `PointerHead`'s shapes, and with `W_key = 0` leaves logits and R9 bitwise
unchanged at init.

| params | count |
|---|---|
| `sgraph_in`, `sgraph_out`, `sgraph_key` (each d×d) | 786,432 |
| `sgraph_tgt` (d) + `sgraph_norm` (2d) | 1,536 |
| **total** | **787,968 (1.66%)**; [S34]'s dual added 524,800 (1.11%) |

Compute: three d×d projections over K = 128 slots plus two `(K,K)@(K,d)` products, ≈0.24 GFLOP
per example **[est]**, against 72.7 for one encoder layer (context note).

**Honest prior: low.** Every pilot-scale reading is null or underpowered; `A_text` adds no
information; v5e failures are dominated by syntax (X-064); and pointer headroom on v5e is
unmeasured. My judgement: rank it below the sampler and order arms.

## 3. Open questions

1. What is the held-out teacher-forced pointer top-1/MRR on [S43f] `none` e100? If it is high, (ii)
   has nothing to gain on its only surface.
2. Within-example AUC of the degree features under `A_text` and `A_kernel`: gold vs distractor, and
   BASE vs context. Roles deliberately hide context status (`roles.py:1-3`), and context rows are
   dealt from D1 lists (`cutoff.py`), so in-degree may reveal it. The bound is the view's 0.55.
3. Edge overlap between `A_text` and `A_kernel`. Only the difference can carry new information.
4. Canvas `Ln` p99, the maximum child index, and the number of slot categories (these size
   `tree_child` and `tree_slot`).
5. ms/step with `tree_anc_bias` against without it, on the card.
6. Literature gaps, absent from `references/`: Graphormer-style spatial-encoding bias (Ying et al.
   2021); Code Transformer (Zügner et al. 2021); GREAT (Hellendoorn et al. 2020); positional
   schemes for insertion-grown canvases (Insertion Transformer, Stern et al. 2019; Levenshtein
   Transformer, Gu et al. 2019). None is cited here.

## 4. Experiment arms (one knob each)

| arm | knob | comparator | overlaps |
|---|---|---|---|
| **G1** (X-069a) | `tree_pe`: struct vs preorder | the same tree pilot with `tree_pe="preorder"` | X-066 *is* the struct arm (shared, not re-run). **Preorder PE ≠ π = preorder (X-067)**: do not cross them |
| **G2** (X-069b) | + `tree_anc_bias` | G1's struct arm (= X-066) | needs question 5 first |
| **G3** | + `tree_l1_depth` (path B) | X-070 (block-AR) without it | valid only under prefix masking |
| **G4** (X-075a) | `sgraph` on `A_text`, flat | [S43f] `none` seed 1 e100. Its init is paired only because `init_seed` = 0, the new modules are zero-init and data RNG is untouched. A second seed needs a fresh pair with `init_seed` ≠ 0 | ptraux (+0.32 micro MRR, [S30]) would swamp it; never stack them |
| **G5** (X-075b) | `sgraph` on the tree path | X-066 | only after X-066 and G4 |
| **G6** | `A_kernel` vs `A_text` | G4 | only if G4 is positive and question 2 passes |

Binder back-edges have no arm until the spec §1.5 census exists.

## 5. Costs and kill conditions

**Costs.**

- A flat pilot arm takes **2.03–2.67 card-days** per 100 epochs ([S43f], `plan/SCHEDULE.toml`).
- A tree arm takes **2.3–3.4 days [est]**. Derivation:
  - per example, 2×72.7 + 9×13.9 = 270.5 GFLOP, of which the decoder is 46%;
  - scaling the decoder by `Ln/Ly` = 1.3–1.6 gives 1.14–1.28×;
  - attention's quadratic term is ignored, so this is a lower bound.
- Per arm, two seeds:

  | arm | card-days |
  |---|---|
  | G1, preorder arm | 4.6–6.8 |
  | G2 | 4.6–6.8, plus the unmeasured bias overhead |
  | G3 | 4.1–5.3 |
  | G4 | 2.0–2.7 for one seed |

- Every arm also needs an [S43f]-protocol evaluation, priced in the sampler block.
- Pre-checks are cheap: questions 2–4 CPU-only, question 1 one held-out pass, question 5 minutes
  on a card.

**Refusals (pre-launch).**

- With the knob off, any fixture hash differs.
- `sgraph` on: step-0 logits not bitwise equal to the comparator's. `tree_anc_bias` on: not within
  1e-6 (a float bias changes the SDPA backend).
- A permutation test fails.
- An adjacency source has a tell AUC > 0.55; that source is refused.
- `tree_anc_bias` costs > 1.15× ms/step (proposed bound); it then needs a ruling.
- Cross-card draws, a shared `init_seed` across seeds of one arm, or a `population_sha` mismatch.

**Kills (in-run, proposed).**

- `‖W_key·m‖ / ‖ptr_k(p)‖` < 0.01 at epoch 10. The channel is being routed around:
  `zhang2026graphtokeneval` finds graph tokens that *"receive attention across LLM layers"* while
  *"their utilization varies"*. Stop the arm, which saves about 90% of its cost.
- Question 1's pointer top-1 ≥ 0.9 (proposed): do not launch G4.

**Reading.** Read paired complement pass@32 over the 881 targets, across seeds with distinct inits,
with between-seed variance as the error term rather than within-run bootstrap ([S30]'s 3.7×). Two
seeds whose signs disagree are a null, not a screen pass.
