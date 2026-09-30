## 4 · Fragility register (labels lane)

Ranked by silence × blast radius. `corpus_id` folds input digests and `labels = dep_indexed_v3t`,
**not code**, so a label-rule edit that keeps the same inputs rebuilds to the SAME `corpus_id` with
different arrays.

### FR-L1 · The v3 → v2 fallback, and its binder set
**Code:** `scmd/tok/align.py:549-553` (a miss falls through) → `:583` `hits = by_suffix.get(txt)`,
`:589-599` (projection rescue gated on `txt.split(".", 1)[0] not in binders`), `:628-633`
(`if txt in binders …`), `:651-655` (`in_term = used is not None and o.dep in used`). `binders` comes
from `scmd/lean/deps.py:642-701`, which reads no `variable` command.
**Holds:** 60,675 text-decided proof pointers (0.747 %), ≥ 55,155 of them on non-references, in 22,610
rows. `corpus_id d8edcd75…`.
**Silent failure:** any of the following moves tens of thousands of pointers and changes no count the
freeze reports:
- adding one binding head to `_BINDING_HEADS`;
- changing a stop character;
- widening `NON_IDENTIFIER_TOKENS`;
- a mathlib bump adding `variable (v : …)` sections.

What stays put:
- `render_exact_frac` stays 1.0, because the string is intact;
- `sufficiency_frac` stays 1.0 (F8);
- `unpointed_gold_frac` barely moves, because these pointers point at slots that are pointed elsewhere
  anyway.

**Guarded by:** `tests/unit/test_tok_align.py:637` asserts the fallback EXISTS, on `mul_comm`.
`:643` guards one case label under v3 with a reference. **No test feeds a section variable, an rcases
`rfl`, `R[X]`, or `suffices … from` to the fallback**, so no test can fail on this class.

### FR-L2 · The label exemption is one shape of label
**Code:** `tools/corpus/ilean_occurrences.py:117-119` (`_is_alternative_label` only) → deps
`scmd/data/ilean_deps.py:124`; rewrite guard `scmd/tok/align.py:380-397` (`({,` + immediate `:=`);
target path `scmd/data/build.py:564-575`, which has no guard.
**Holds:** 34,043 label-only slots in 10,279 rows; 21,141 + ≥ 3,374 label pointers; the whole of
`unpointed_gold_frac` (11,888/11,890).
**Silent failure:**
- A style change in the sources flips thousands of slots between pointed and unpointed while every gate
  stays green: newline versus comma fields, `where` versus `{}`.
- Extending the guard without extending the deps rule turns 21,141 pointed label slots into unpointed
  ones. `unpointed_gold_frac` would then jump about 3×, and it is report-only.

**Guarded by:** `tests/unit/test_tok_align.py:384`, which covers the comma/brace form only. Nothing
asserts that a label never becomes a dep.

### FR-L3 · Premise types keyed by a demangled name
**Code:** `scmd/lean/ilean.py:157` (`name.partition(".0.")`) and `:63` (`c["n"]`, dropping `c["m"]`);
`scmd/data/cli.py:179-180` (`if name in cited and name not in types and d.get("pp_type")`);
`scmd/data/build.py:649` (`premise_cache.get(d)`).
**Holds:** 3,659 slots rendered from another module's record, 342 of them with a different statement
(233 rows), plus 91 ambiguous and different.
**Silent failure:** every new source that reuses common private names (`aux`, `I`, `key`, `main`)
raises the rate. A change in records order reshuffles which statement wins. Nothing errors, and every
count stays equal.
**Guarded by:** nothing.

### FR-L4 · `written_matches` as the extraction filter
**Code:** `scmd/lean/ilean.py:161-167`, applied at `:218` and `:231`.
**Holds:** what BASE can contain. It drops 12.3 % of proof and 20.5 % of statement references, among
them 37,425 written references (aliases, leading dots, ascribed ranges).
**Silent failure:**
- Accepting the notation class to fix aliases would put `Rat`, `Nat`, `Complex` and
  `NumberField.RingOfIntegers` in about 340 k rows' BASE: 2.9 M references, and a K shift.
- Tightening it would drop written names.

The occurrences sha moves, and so `corpus_id` does. But every gate stays green, and `sufficiency_frac`
reads 1.0 in both directions.
**Guarded by:** `tests/unit/test_lean_ilean.py:25`, which pins `ℕ` and `1` as refused. It can fail for
those two shapes only.

### FR-L5 · `sufficiency_frac` is a count identity
**Code:** `scmd/data/build.py:821` `if len(ex["premises"]) != want:`; `scmd/data/cli.py:2666`.
**Holds:** `v5c.sufficiency_frac = 1.0`, a `do_not_proceed_if` gate.
**Silent failure:** any upstream change that SHRINKS the deps still reads 1.0, because the check compares
the shard with the same deps. That includes the occurrences filter, the cont rule and the label rule.
**Guarded by:** nothing that reads a proof. The lexer audit is the only independent instrument, and it
gates only the FLT and private classes.

### FR-L6 · `read_stamps(probe=4096)`
**Code:** `scmd/data/ilean_deps.py:246-256`.
**Holds:** "a deps file resolved under one boundary and built under another is refused". True today:
there is 1 stamp across 68,198 lines.
**Silent failure:** a deps file assembled from two runs, whose second part starts past line 4,096,
passes `check_stamp`.
**Guarded by:** `tests/unit/test_ilean_deps.py:86`, on a two-line file. It cannot see the probe limit.

### FR-L7 · Target occurrences built straight from references
**Code:** `scmd/data/build.py:564-575`, with `scmd/tok/corpus.py:282-284`.
**Holds:** 6,666,982 target pointers, all reference-confirmed.
**Silent failure:**
- 607 `@` swallowed;
- every statement field label pointed;
- a future `.ilean` that records an extra range at the same identifier shifts pointers without error.

**Guarded by:** `tests/unit/test_data_build_cmd_seam.py:525`, which covers one reference in one row.

### FR-L8 · Atlas defaults of 0 on keys a deps record does not carry
**Code:** `scmd/data/atlas.py:937-941`.
**Holds:** eight `base` columns, which read 0 on every row of `d8edcd75…`.
**Silent failure:** any deps format without those keys reads as "0 confirmed, 0 used constants", and it
sits beside a `_readme` that says -1 is the only "not measurable".
**Guarded by:** nothing checks the column against the deps format.

---

