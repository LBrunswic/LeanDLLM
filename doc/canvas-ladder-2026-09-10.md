# The decoder canvas: what the `<pad>` tail costs, and the ladder that prices moving it

**2026-09-10, node1 + hyperlolipop.** Pre-flight for corpus_v5 (`plan/P13-corpus-v5/`, uncommitted).
Nothing here is a gated measurement: `tools/measure/pad_share.py` writes no `measurements.json` and
satisfies no `required_measurement`, and the ladder's arms are ranked against each other.

## 1 · Why the canvas is suddenly a live question

corpus_v5's candidate source is `anthropics/fermats-last-theorem` — 29,511 `P2M/Sol` files,
882,277,860 bytes, one `theorem solution` per file over a cascade of ~21 helper lemmas. Measured
through ms16k on a seed-0 200-file sample, against a mathlib control run through the same script
(173 files; its statement mean 34.0 lands on corpus_v2's committed 32.5, which is what makes the
comparison readable):

| ms16k tokens, `theorem`/`lemma` | mathlib | FLT `P2M/Sol` |
|---|---:|---:|
| statement mean / median | 34.0 / 30 | **122.4 / 53** |
| proof mean / median | 40.9 / 15 | **206.3 / 56** |
| fits `LT = 128` | 99.72% | 86.43% |
| fits `LY = 384` | 98.95% | 88.65% |
| joint | 98.68% | **81.50%** |

And the population carrying the machine-checked sufficiency guarantee is worse served than the
average: **30.0%** of `theorem solution` statements fit `LT = 128` (mean 638.8, median 218), 52.0% of
their proofs fit `LY = 384`, **22.0% jointly**. `LT` — not `LY` — is the binding budget there, which
no document in `plan/P13-corpus-v5/` mentions.

So corpus_v5 needs the geometry to move, and **nothing in this repo says whether the geometry is a
free parameter.** `scmd/data/build.py:23` drops an over-budget example rather than truncating it
("truncating would emit an example whose sufficiency guarantee is false"), so every budget is a door,
not a degradation — and the doors have never been opened or closed on purpose.

## 2 · What the tail costs, measured on the trained pilot

`tools/measure/pad_share.py` reproduces `MdlmObjective.terms` exactly — same `draw`, same
`_gather_masked`, same `_ce_from_gathered`, same `1/t` weights, imported rather than
re-implemented — and splits the flat per-position vectors on `batch["proof_mask"]`. Over
`s17-pilot40m-scmd` (R4's SCMD arm), 2,000 held-out rows x 4 stratified `t` midpoints **[m]**:

| step | epoch | held-out loss as reported | content | `<pad>` tail | tail's share of loss mass |
|---:|---:|---:|---:|---:|---:|
| 2,638 | 1 | 0.506700 | 5.756638 | 0.004103 | 0.74% |
| 26,380 | 10 | 0.294603 | 3.338508 | 0.003197 | 0.99% |
| 263,800 | 100 | 0.242469 | 2.742020 | 0.003177 | 1.20% |

**91.26% of scored positions are the tail** (corpus_v2's mean proof is 25.6 tokens in a 384 canvas;
median 11). Three readings:

- **The tail is solved in epoch 1 and never revisited.** 0.004103 → 0.003197 → 0.003177: between
  epoch 10 and epoch 100 — 90 epochs, ~3.5 GPU-days — it improves by 2e-05, while occupying 91% of
  the decoder's scored positions at every step.
- **Every held-out number this project reports is diluted ~11.5x.** A content-only delta of 0.010
  reaches the headline as 0.00087 — against the `arch` batch's measured seed floor of 0.00037 union.
  The metric is not wrong, but its resolution on the quantity anyone cares about is 11.5x worse than
  it needs to be, and switching a ranking to the content term costs nothing.
- **It is not waste, and that is the point of the ladder.** The tail is how LENGTH is expressed:
  `ArObjective` scores it deliberately ("the model learns to place `<eos>`") and
  `tools/measure/pad_confidence.py` derives a per-position pad confidence above ~0.999 as the
  condition for a proof to terminate at all — against a measured mean CE of 0.003177, i.e. p ~ 0.997.
  Packing or shortening the canvas ablates a real mechanism.

## 3 · The ladder, pre-registered before it runs

Four arms at the **pilot** tier on corpus_v2, equal optimizer-step budget, the only field that moves
being the decoder canvas (`ly`):

| arm | model tier | `ly` | params | x-attn cost | decoder self-attn |
|---|---|---:|---:|---:|---:|
| c384 (control) | `pilot` | 384 | 47.216M | 1.000x | 1.000x |
| c192 | `pilot_c192` | 192 | 47.117M | 0.500x | 0.250x |
| c128 | `pilot_c128` | 128 | 47.085M | 0.333x | 0.111x |
| c96 | `pilot_c96` | 96 | 47.068M | 0.167x | 0.028x |

**The population is held fixed and the canvas varies** — `data.max_proof_tokens = 96` on every arm,
so all four train on the same **160,038** rows (94.81% of corpus_v2's three-way train-side
intersection). A ladder whose arms filtered by their own canvas would measure the corpus.
Parameter count moves with `ly` (`pos_dec` is `d x ly`): a **0.31% span** against a 4x span in
canvas, disclosed rather than corrected, because matching it would need width to move and that is a
second axis.

**The metric is content-only held-out loss**, scored over held-out rows restricted to the same
`<= 96` population (`heldout_design(..., keep=...)`), because a canvas that does not exist cannot be
scored on and the tail is not the question.

**The reading rule, fixed now:**

- The `arch` batch's control arms measured a seed spread of **0.00037 union**, which is
  **0.0043 in content terms** at the 11.5x dilution. A content-loss difference below that is not
  read as a difference, in either direction.
- **If c96 matches c384 on content within the floor**, the canvas is a free parameter over this
  range: shortening it is 6x cheaper cross-attention and 36x cheaper decoder self-attention for
  nothing, and — the conclusion that matters for corpus_v5 — *lengthening* it is a cost question
  rather than a semantics question. Termination must then be checked separately
  (`pad_confidence.py` on each arm), because content loss cannot see it.
- **If content loss degrades monotonically with the canvas**, the tail is load-bearing beyond
  termination, packing inherits an objective change rather than a throughput change, and item 1 of
  the 2026-09-09 ranking is repriced into item 2's class.
- **If it degrades non-monotonically**, the ladder has measured noise it cannot resolve and the
  answer is more seeds, not a story.

**What is NOT claimed.** Nothing here transfers to FLT-shaped data by measurement: corpus_v2's
content share is 8.7% and FLT's is 20.9%, so the tail's contribution there is *bounded* by what this
measures, not equal to it. And a ladder run downward does not establish that the same seam runs
upward — `LY = 1024` has its own memory and attention costs, and `LT` is untouched here.

## 4 · The seam, and one defect it exposed

The canvas comes from the model tier (`TIERS[model_tier].ly`), derived at `ShardSource.from_host`
exactly as the S30 channels are — never a second config key. The population is a declared **data**
decision (`data.max_proof_tokens`, `_OPTIONAL`, default 0 = inert). Keeping them apart is what makes
the ladder a ladder.

`collate` **truncated the proof silently** at `ly` (`scmd/data/dataset.py`, `list(a.proof)[:ly]`) —
the exact cut `build.py` drops examples to avoid, one layer down where no builder rule could see it.
It never fired, because `ly` had always arrived as the shard's own geometry; it would have fired on
the first arm of this ladder and manufactured false-guarantee examples. It now refuses, and the
`test_a_sequence_longer_than_its_budget_is_truncated_not_overflowed` contract is replaced by
`test_a_proof_or_target_longer_than_its_budget_is_REFUSED_not_truncated`. The premise slot still
truncates: `Lp` is a pre-registered budget and `premise_len` records what was kept.

`scmd/train/run.py:1274` cited `test_the_identity_count_is_the_universe_the_loop_will_train_on` as
the reason the identity's count and the loop's universe "cannot disagree". **That test did not
exist** — a grep over the tree returned the comment and nothing else. It exists now
(`tests/unit/test_train_proof_cap.py`), and it is load-bearing here, because the cap is applied by
two separate code paths reading two different files.
