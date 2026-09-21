# P13 — masking: objective and module contract

**What this phase is for.** §6's tactic-granular masking is a shipped, S10-gated mechanism that no
run has ever exercised, because the corpus drops the spans it needs (GAP-M5-007,
`reports/gaps/S12.json` — the authority for the gap's state). When this phase ends:

1. **A spans-bearing shard exists and is proven equivalent where it overlaps the old one** — the
   sixth ragged array (`spans.u16`/`spans.off`) rides beside the five existing arrays with
   `SHARD_SCHEMA` unchanged, and a rebuild of corpus_v2's inputs re-derives the five legacy arrays
   sha-identical while adding the sixth (`v2_array_identity`). corpus_v2 itself is never written
   to.
2. **`p_tac > 0` trains against real spans through the real path** — `ShardReader → ScmdDataset →
   collate → batch_spans → MdlmObjective.draw`, with `[S10]`'s atomicity bound re-measured over
   corpus spans rather than synthetic ones (the S16 seam lesson).
3. **Every frozen base tactic is a single token in NEW tokenizer artifacts** (`ms16kt`, `ms32kt`),
   built by merge-splice completion, with ms16k/ms32k byte-frozen — their tokenizer_ids are
   provenance for corpus_v1/v2, the S21c pilot corpus and the s17 checkpoints.
4. **The `p_tac` value S22 adopts is a measured decision** — three pre-registered one-epoch arms
   price the knob; the adoption is the maintainer's recorded call, not a default. `noise.P_TAC =
   0.5` is supported by no source (whitepaper correction 2026-08-03; `leang2026pythagoras` trains
   at 1.0).

**Why both tracks** (maintainer decisions, 2026-08-11, AskUserQuestion in the planning session):
the gap's blocker is the spans, not the tokenizer — 73 of the 83 frozen base tactics were already
single tokens in ms16k when this phase was planned (session measurement; the S26 report is the
evidence) and span masking masks whole spans regardless of keyword tokenization. The maintainer
chose to fix the spans AND complete the vocabulary, the latter as new artifact keys.

## Stages

| stage | module | deliverable |
|---|---|---|
| **S25** | M2 (with an M4 mapping commit and an M5 smoke half) | `gold_labels_with_spans` (the coordinate mapping, factored from `gold_labels`' own cut/shift arithmetic), the sixth shard array, capability-gated `collate` spans, the `spans-audit` subcommand, the corpus_v2s rebuild with its five-array identity proof, and the three-arm `p_tac` smoke |
| **S26** | M4 | `scmd/tok/complete.py` (merge-splice), the `complete_with` trainer hook (train at V−B, splice to exactly V, fixed-point), the `ms16kt`/`ms32kt` artifacts + CARDs, and the re-measured S5-hazard rows (alignment AND separability) |

## Module contract

**S25 owns**: the span coordinate mapping in `scmd/tok/align.py` (M4 file, M2 consumer — the
mapping lives beside `gold_labels` because it IS `gold_labels`' arithmetic, one definition);
`Example.spans` and the sixth array in `scmd/data/shard.py`; the `collate` key; `BuildStats` span
counters; `spans-audit`. **Must not own**: any change to `scmd/model/*` — `corrupt`, `atomic_units`,
`tactic_atomic_frac`, `batch_spans` and the `ObjectiveError` refusal are complete and S10-gated;
a change there is a different stage. **Must not change**: `SHARD_SCHEMA`, `corpus_id`'s inputs
(`build_config_of` gains no key), any byte of the corpus_v2 directory, `[S21]`'s stanza or P10's
documents (the concurrent session's surface).

**S26 owns**: `scmd/tok/complete.py`, the trainer hook, the two new `ARTIFACTS` entries, the new
artifacts + CARDs. **Must not own**: the completion tactic list's semantics — the list is pinned in
M4 and cross-checked by a test against `scmd.lean.ambient`'s digest-frozen sets (M4 does not import
M1; the test imports both). **Must not change**: one byte of `ms16k/` or `ms32k/` (gated:
`frozen_artifacts_unchanged`), `VOCAB_SIZES`, the special-token layout, `scmd/eval/gate.py`'s
`TOKENIZER_KEY` pin (correct for every v2-keyed measurement; the v3-era counterpart is S22's own
work).

## Decisions already taken, and where they are recorded

- Spans ship as **token-index pairs over the final label sequence** (what `corrupt` masks), sorted,
  unmerged — merging is `atomic_units`' job at train time, and `[S10]`'s gate is defined over
  original spans. Recorded in `[S25.thresholds]`'s header comment.
- The `collate` key is **capability, not content**: a reader without the arrays ships no key (the
  objective's refusal stays live for corpus_v2); a spans-bearing reader ships a possibly-empty list
  per row. Recorded in the same comment.
- **`corpus_id` does not move for spans** — they are a derived view of already-folded inputs; the
  discriminator across a future span-algorithm change is `shard_manifest_sha`. Maintainer-flagged
  in the planning session; ratification is the S25 report's sign-off.
- The completion mechanism is **merge-splice, not `added_tokens`** — the `added_tokens` route
  collides with pointer id V, is invisible to the pure path and to `check_vocab_layout`. Recorded
  in `[S26.thresholds]`'s header comment with the prototype's figures.
- **R1 (`DepsRemoved`) arms train token-wise** — the ablation rewrites the proof sequence, so
  spans cannot survive it; `spans=()` with the fact in its docstring. A §9 comparability fact the
  maintainer ratifies at S25's report.

## Sequencing

S25's M2 commits **must merge into `corpus/v3-multilibrary` before P10's S21e freeze build** so
corpus_v3 ships spans natively — the freeze moves `corpus_id` anyway (the `Lt` rider slot,
`plan/P10-corpus/objective.md`). Whether the freeze build adopts `ms16kt` is a maintainer +
S21-session decision, flagged, not taken here. The smoke needs the card at a P11 boundary and can
run on corpus_v2s before the freeze lands.
