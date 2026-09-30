## 6 · Fragility register candidates

Ranked by silence × blast radius. "Guarded by" says whether the test can fail.

### FR-V1 · The degenerate screen is an exact-string closer list, and the shim closer is not on it
**Code:** `scmd/lean/corpus.py:372-374`, `:380`, `:386-388` (the three closer sets) and `:506-512`
(`tac in DEGENERATE_TACTIC_PROOFS or tac in extra`; `body in DEGENERATE_TERM_PROOFS`), applied at
extraction (`:1033`).
**Holds:** FLT `is_degenerate` 0 of 504,140; the 29,018 shim rows (4.16%) and 2,565 FLT `⟦Iff.rfl⟧`
rows survive; corpus_id `d8edcd7502f2560e`.
**Silent failure:** widening the list (e.g. adding `p2m_exact_reverting …` or `Iff.rfl`), or
changing the comment strip / whitespace collapse at `:503`, moves up to ~31.6k FLT rows and the role
mix at the next extraction; narrowing it re-admits the `decide`/`rfl` tail. Nothing errors, every
gated `[S43c]` row stays green, and the per-role share is read by no row. The check the host config
prescribed — "`[S42]` SHOULD CHECK … if `flt_theorems` emits a row count anywhere near 29,511" — has
no producer; it fired at 29,018 unobserved.
**Guarded by:** `tests/unit/test_corpus_screens.py:289-359` — can fail, but only on literal proof
strings; no test or gate reads a per-source or per-role degenerate count on a real corpus.

### FR-V2 · Dep order is statement-first; only the assembly shuffle keeps it from being a label
**Code:** `scmd/data/ilean_deps.py:125-131` (`take(target_refs)` before `take(refs)`) and
`scmd/data/assemble.py:234` (`.shuffle(perm)`), `:257-264` (re-pointing).
**Holds:** in the shard, 29,017 / 29,018 shim proofs point at the LAST dep; all 4,176,206
proof-only slots sit after the target-named ones. After assembly, gold is uniform over K.
**Silent failure:** any consumer that presents slots in dep order — a probe or eval path that reads
the shard directly, a `k = |deps|` view, the denoise DB or a GNN channel — turns "point at the slots
after the ones the target names" into a positional rule: shims are solved 100% by "last slot" and
pass@k inflates with no error.
**Guarded by:** `tests/unit/test_data_assemble.py:130` (`…gold_slots_are_uniform_over_K…`), `:144`
(`…first_slots_are_not_where_the_gold_lives`), `:381` (target re-pointing) — they can fail, but
only for `assemble()`; they cannot see a consumer that never calls it.

### FR-V3 · A per-file byte cap written for data dumps decides which flagship problems exist
**Code:** `scmd/lean/corpus.py:406-422` (`gates_file_bytes_max`) → `config/gates.toml:3230`
(`source_file_bytes_max = 262144`), applied per file at enumeration.
**Holds:** 207 `P2M/Sol` files (105,282,079 B, 11.93% of P2M/Sol bytes) contribute 0 solution and 0
helper rows; 146 of their shims remain as rows.
**Silent failure:** moving the cap, or a pipeline revision that writes longer solution files,
changes which (the hardest) problems exist in the corpus. The excluded count is logged at extraction
and read by no v5c report row; no error.
**Guarded by:** the tests of the threshold READ (the injectable `gates_path`) guard where the
number comes from, not what it removes from FLT. Nothing reports excluded problems per source.

### FR-V4 · Nothing de-duplicates within a corpus
**Code:** `scmd/data/build.py:441-445` — `keep_files`, the only duplicate screen on the build path,
cross-SOURCE and by NAME.
**Holds:** 20.08% statement-redundant rows (18.54% within trainable); 14.52% of helpers are exact
(statement, proof) copies.
**Silent failure:** a pipeline re-run or a new source that copies blocks inflates `n_examples` and
the effective epoch count of the copied mass with no counter; `v5c.rows_vs_v5b` and every gated row
stay green.
**Guarded by:** nothing within training. `[S21].near_dup_frac` reads held-out vs train only and is
report-only in `[S43c]`.

### FR-V5 · `A` is one constant, so core vocabulary is BASE — and the `rfl` stratum is "point at the rfl slot"
**Code:** `config/sources/v5c-ambient.json` (A = `[inferInstance]`), read at
`scmd/data/ilean_deps.py:59` and applied at `:121-122`; rule stated at `:5-10`.
**Holds:** core is 8.2% of gold slots; `rfl` is a slot in 92,006 rows (13.19%) and the whole proof
of 18,585; 34,324 rows' only proof-only selections are core.
**Silent failure:** declaring one more common core constant ambient (Article 2 permits declaration)
removes its slot from every row that names it — for `rfl`, 92,006 slots gone and the 18,585 `⟦rfl⟧`
rows become proofs with no pointer at all; for `Fin`, 101,333 slots. `corpus_id` moves (the ambient
sha is folded), but no gate bounds zero-gold, proof-only or no-selection rates, so the change in
what the corpus teaches is visible only as a new id.
**Guarded by:** `test_article2_declared_ambient_is_one_token` checks token-ness, not effect.

---

