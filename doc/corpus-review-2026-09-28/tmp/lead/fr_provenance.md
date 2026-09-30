## 5 · Fragility register (proposed entries)

Ranked by silence × blast radius.

### FR-P1 · Slot text keyed by user name
**Code:** `scmd/data/cli.py:179`, the expression `name not in types` (first record per name wins), feeding `scmd/data/build.py:649-651` (`premise_cache.get(d)`, `types.get(d)`).
**Holds:** each gold slot shows the declaration its row's environment resolved. It is already violated in 533 slots / 373 rows (307 / 200 structurally) on `d8edcd75`, with 1,103 more ambiguous.
**Silent failure:** reordering `records.jsonl`, flipping first→last, or a new source that re-declares a private user name changes which of 5,465 declarations renders 6,462 slots. `corpus_id` moves only if record *bytes* change; a code change to the rule does not move it. `render_exact_frac` and `sufficiency_frac` are blind to slot text.
**Guarded by:** nothing. Mutation M4 passes 27/27, and `tests/unit/test_data_deps_by_module.py` uses a name-keyed `TYPES` dict by construction.

### FR-P2 · The record-provenance → identity link
**Code:** `scmd/data/cli.py:2317` `repl_binary_sha256=getattr(cfg.lean, "repl_binary_sha256", None)` (host pin), with `tools/corpus/v5_canonical_records.py:67` (the provenance check runs only under a flag).
**Holds:** `corpus_id d8edcd75` attests stock `559dfbb1` while 0 rows' records carry it (239,975 skeleton, 457,418 unattested).
**Silent failure:** records written by any binary, or by none that says so, build under the host's pin. Editing the host pin moves `corpus_id` with no data change (`80a3ce8c…`).
**Guarded by:** nothing at build time. `--require-provenance` exists and would have refused 29,288 lines; `CANON.json`'s `no_provenance: []` reads as a pass.

### FR-P3 · Name-keyed cross-source dedup with an order tiebreak
**Code:** `scmd/data/splits.py:713`, `return (0 if name == PRIMARY_SOURCE else 1, pos.get(name, len(pos)), name)`, over `full_name` keys that are user names for privates.
**Holds:** 210 dropped blocks on `d8edcd75` (133 public).
**Silent failure:** reversing or reordering → 995 dropped (987 P2M rows move); a code edit does not move `corpus_id`.
**Guarded by:** `test_a_name_two_libraries_declare_is_credited_to_mathlib_not_to_the_alphabet` (`tests/unit/test_data_splits.py:351`) covers mathlib-vs-other only. **M6: 148 passed.** Nothing covers non-mathlib ties or private-vs-public.

### FR-P4 · The degenerate screen's "no arguments" boundary
**Code:** `scmd/lean/corpus.py:508`, `if tac in DEGENERATE_TACTIC_PROOFS or tac in extra`.
**Holds:** 29,017 template shim rows emitted (4.16% of rows, 17.93% of target tokens, 57.8% of `cross_library_dup_count`).
**Silent failure:** any pipeline template with an argument passes. The host file's own check lives in prose.
**Guarded by:** nothing. No `[S42]`/`[S43c]` row counts flt_theorems rows or template proofs.

### FR-P5 · The deps stamp probe
**Code:** `scmd/data/ilean_deps.py:246`, `probe: int = 4096`.
**Holds:** "a deps file built under another `A`/occurrences is refused". Today v5c has 1 stamp over 68,198 lines.
**Silent failure:** a concatenated deps file with a foreign tail past line 4,096 is accepted (demonstrated).
**Guarded by:** `test_a_file_assembled_from_two_runs_is_refused`. It can fail (M5) but only on a ≤ 4,096-line fixture.

### FR-P6 · `ambient_version` from a boundary v5c does not use
**Code:** `scmd/data/cli.py:2319`, `ambient_version=ambient_version_of(cfg.lean.premise_prefixes)`.
**Holds:** `corpus_id d8edcd75` folds 2.
**Silent failure:** editing the host's `premise_prefixes` (which v5c's deps ignore) flips the integer and moves `corpus_id` with no row changing. The human-facing claim "a different `A`" rests on the wrong input; the true `A` is carried by `ambient_sha`.
**Guarded by:** M7's test pins the 1|2 rule, not its relevance. `[S43]` is RED on it and `[S43c]` has no row.

### FR-P7 · The v5c boundary itself (the successor of the 2026-08-19 review's FR-1). Well guarded
**Code:** `scmd/data/ilean_deps.py:118` `elif c in ambient:`, with `A` read from the committed file (`:59-66`).
**Holds:** exactly one constant is ambient (15,950 declarations). Core is BASE (617,136 slots).
**Silent failure:** a regenerated ambient list moves `corpus_id` through `ambient_sha`, so the list itself is not silent. A code-side name filter in `decl_deps` would be.
**Guarded by:** `test_deps_are_the_written_first_pieces_statement_first_minus_self_labels_and_A` and a sibling (**M2 reddens both**). The 2026-08-19 review's FR-1 guard (`test_an_undeclared_library_…`) still fails under M1, but it now guards code v5c's deps do not execute.

### FR-P8 · The `[S19]` byte cap and the mathlib option set as FLT enumeration filters
**Code:** `scmd/lean/corpus.py:406-422` (`gates_file_bytes_max`); `config/hosts/node1-v5.toml:90-94` (mathlib without `lean_options`) → `tools/corpus/v5_canonical_records.py:64-65`.
**Holds:** 207 largest Sol files absent; 138 mathlib modules absent (5,859 theorems).
**Silent failure:** retuning either moves hundreds to thousands of the hardest rows with no error. Both are recorded only in logs and `CANON.json`.
**Guarded by:** nothing in `[S43c]`.

---

