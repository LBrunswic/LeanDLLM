# P13 — masking: caveats

Numbers here are snapshots with their source named; the authority order in `plan/plan.md` wins.

1. **The coordinate hazard is the whole stage, and the fix is one definition, not two.**
   `align_spans` (`scmd/tok/align.py`) places tactic char spans on the PLAIN tokenization of the
   proof; the shard's `proof` array is `gold_labels`' segment construction — the canonical text is
   CUT at premise occurrences, segments encoded independently, `V + slot` inserted in gaps, and
   every substitution SHIFTS every later offset. Plain-tokenization indices therefore do not index
   the final label sequence, and the final label sequence is what `corrupt` masks. The rule:
   `gold_labels_with_spans` reuses `gold_labels`' own cut/shift arithmetic (factored into
   `_occurrence_cuts`), so the labels and their spans cannot disagree about where a token came
   from. Re-deriving the arithmetic a second time is the WR-21 violation that would produce
   spans that drift from labels under the next canonicalisation change.

2. **A tactic boundary strictly inside a premise occurrence "cannot happen" — which is exactly why
   it is gated at 0, not trusted.** A premise name is named WITHIN one tactic, so a tactic boundary
   falling strictly inside an applied occurrence indicates a mis-rebased span or a canonicalisation
   surprise. The mapping counts it (`n_boundary_in_occurrence`), snaps outward so the pointer token
   stays inside the span, and the count is a gated zero: a firing is a defect to diagnose.

3. **Spans must be REBASED before they are mapped.** Raw record spans are file-absolute
   (`char_start`/`char_end` in the file the REPL elaborated); the proof text starts at
   `decl.char_end - len(proof_source)` (`proof_offset`, `scmd/tok/corpus.py` — pinned by
   `test_the_proof_is_located_by_its_own_length`). Map the ANTICHAIN (`antichain`, same module):
   nested children are what `atomic_units` would merge away at train time anyway, and S5's
   measured figures are antichain figures.

4. **The five existing arrays must not move a byte, and the proof is corpus-scale, not
   unit-scale.** `gold_labels` becomes a thin caller of the factored helper; the unit suite pins
   byte-identity over `corpus_mini`, but the gate that makes the refactor trustworthy is
   `v2_array_identity` — the corpus_v2s rebuild re-deriving all five legacy arrays sha-equal to
   corpus_v2's committed manifest, 192,836 examples. Never write into the corpus_v2 directory
   itself: its `manifest.json` sha is attested in `reports/S8b-M2-dataset.json` and pinned by every
   checkpoint's `shard_manifest_sha`.

5. **Capability, not content, decides the `collate` key.** A corpus_v2 batch must carry NO `spans`
   key — that keeps `MdlmObjective.draw`'s refusal at `p_tac > 0` live and the ledger's named test
   meaningful. A spans-bearing shard whose batch happens to be all term-proofs carries
   `[[], …]`, which `corrupt` handles row-wise (empty span list → token masking for that row).
   Deciding on content ("this batch has some spans") would make the refusal fire stochastically by
   batch composition.

6. **`torch_collate` needs zero changes — and a future prefetcher must keep it that way.** Lists
   lack `.dtype` and pass through untouched. A `DataLoader` prefetcher (GAP-M5-011's deferred fix)
   that hands the batch to torch's `default_collate` would zip the span lists into tensors of the
   wrong shape; the comment beside the key says so.

7. **R1 (`DepsRemoved`) rewrites the proof sequence, so its arms train token-wise.** Pointer →
   premise-text tokens shifts every position; spans cannot survive it and are returned as `()`
   with the fact in the docstring. The shuffle ablation relabels VALUES positionwise and preserves
   spans. A §9 comparability fact, maintainer-ratified at the S25 report.

8. **The RNG stream differs between spans-present and spans-absent paths** (`noise.corrupt` draws
   `(b, 1)` vs `(b, max(u_max, 1))` at `u_max > 1`). Bitwise resume within one run is safe (the
   generator state rides the checkpoint); two runs differing only in whether the key was shipped
   have different noise streams. The smoke's arms are compared as runs, never step-for-step.

9. **The tokenizer completion must not touch the frozen artifacts, and the hazard [S5] wrote down
   is separability, not alignment.** `[S5.thresholds]`'s comment: a tokenizer change can break
   `span_separable_frac` without touching `span_alignment_frac`, silently. Both are re-measured on
   `ms16kt` and gated at S5's own bars. And any byte change to `ms16k`/`ms32k` moves their
   tokenizer_ids, which fold into every committed corpus_id and run row — `frozen_artifacts_
   unchanged` is the negative test.

10. **`added_tokens` is structurally broken in this repo — do not "fix" the splice into it.** The
    first added id equals V, which `render_proof` reads as pointer slot 0; `PureTokenizer.from_doc`
    never reads `added_tokens` (node1 would silently tokenize differently from the laptop); and
    `check_vocab_layout` reads only `model.vocab`, so the mutation passes the layout gate while
    emitting ids ≥ V. Merge-splice keeps both implementations on the ordinary merge path. Session
    prototype (2026-08-11): 13 entries complete the 10 missing tactics on ms16k, HF↔pure parity
    id-for-id, roundtrip byte-exact, plain text unchanged.

11. **Splice intermediates can retokenize unrelated words, and that is priced, not forbidden.** A
    chained merge like `▁f`+`oc` → `▁foc` fires wherever its pieces are adjacent — e.g. inside
    " focal" — changing that word's decomposition (never its roundtrip). This is why the new
    artifacts get their own chars/token and S5-hazard rows rather than inheriting ms16k's, and why
    completion lands as NEW keys rather than an edit.

12. **The smoke prices, the maintainer adopts — and the S21e throughput pin must name its
    `p_tac`.** The span path (`unit_index`, a per-example Python loop in `corrupt`) is on the
    step's critical path and has never been priced; `[S22]`'s owed `epochs_per_day`/`peak_vram`
    pins measured at `p_tac = 0.0` would not price the configuration the run actually trains
    with. `p_tac_repin_with_adopted` in `[S25.thresholds]` is the protocol pin. If
    `step_ms_frac` reads high, PROFILE before building the cache the fix suggests — GAP-M5-011's
    lesson (85% of the cost was one line).

13. **The concurrent S21 session owns S21d/e and the shared checkout.** This phase's work happens
    in a separate worktree; pre-registration rows 20/21 (written as 18/19; renumbered at the 2026-08-16 reconciliation because node1's unfetched lineage had taken 17–19 — see the table's own note) were coordinated by session message
    (2026-08-11) around their uncommitted row 17. Do not add rows to `[S21]`, do not edit P10
    documents, and merge the S25 M2 commits before the freeze build — or corpus_v3 needs a
    re-freeze to gain spans.
