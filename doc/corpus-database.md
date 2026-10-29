# The corpus database (`atlas.sqlite`)

Generated from `scmd/data/corpus_db.py` — do not edit by hand; `tests/unit/test_corpus_db.py` fails if this file and the module disagree. The same text is written INTO every database as the `_readme`, `_columns`, `_codes` and `_examples` tables, so the file documents itself.

Written by `tools/corpus/shard_metrics.py --shard <shard> --atlas <atlas> --join exact --export sqlite`, beside the shard: `atlas.sqlite` (this), `atlas.npz` + `atlas.json` (the same columns as numpy arrays), `metrics.u16` + `metrics.json`.

## Conventions

- **what.** One row per training example of a corpus shard, in `decls.txt` order: where the declaration comes from, how big its statement, proof and premises are, how complex they are, and which split it is on. The shard's token arrays are NOT in this file; `row` indexes them.
- **start here.** `SELECT * FROM _columns ORDER BY position` lists every column with its meaning. `SELECT * FROM rows_labeled LIMIT 5` shows rows with every code decoded. `SELECT * FROM _examples` has worked queries.
- **-1 never means zero.** It means NOT MEASURABLE for this row, and `_columns.missing` says why for each column. Filter it out (`WHERE n_deps >= 0`) before averaging.
- **codes.** Columns of unit `dict` index a dictionary: decode through `_lookup` or read the `*_s` text column. Columns of unit `code` or `bool` decode through `_codes`.
- **units.** `tokens` are ids of the shard's tokenizer (`_meta.tokenizer_id`); `chars` count characters of source or pretty-printed text; `count` is a plain count.
- **two statement surfaces.** `stmt_chars` and `target_len` measure the statement AS THE SHARD ENCODES IT (source text). The `type_*` columns read the PRETTY-PRINTED type. They are different texts.
- **two premise counts.** `n_deps` is what source-level resolution found; `n_premises` is what the shard row carries after the build's filters. Premise USES are `n_prem_uses` (with repetition) and `n_prem_uses_distinct`.
- **no complexity index.** Deliberately: a weighting chosen here would be fitted to the corpus it then describes. The components ship; combine them and say how.
- **not here.** The assembled BASE size: distractors are drawn per epoch and never stored, so it is the run's k_max, not a row property.
- **provenance.** `_meta` carries corpus_id, the records/deps/decls hashes and the join witness. A database whose `_meta.corpus_id` differs from the shard's manifest is not this shard's database.

## Tables

| table | contents |
|---|---|
| `rows` | one row per shard example; the columns below |
| `rows_labeled` | view: `rows` plus a `<column>_label` text for every `code` column |
| `_columns` | this document's column table, per column |
| `_codes` | labels of every `code`/`bool` column |
| `_lookup` | every dictionary: `(column_name, code, value)` |
| `_groups`, `_readme`, `_examples` | groups, conventions, worked queries |
| `_meta` | this database's provenance: corpus_id, hashes, geometry, join witness |
| `ref` | (corpus_v5c on) one row per resolved reference in a statement or gold proof — below |
| `_ref_columns` | the `ref` table's column documentation |

## `identity` — Which example this is, and how it was joined to its declaration.

| column | unit | meaning | -1 means |
|---|---|---|---|
| `row` | index | Shard row index, 0-based, in `decls.txt` order. PRIMARY KEY. The same integer indexes `metrics.u16`, `atlas.npz` and every shard array. | — |
| `decl` | text | The declaration's full Lean name. NOT unique: a name declared in several places appears once per row (see `row_dup_rank`, `n_rows_same_name`). | — |
| `atlas_row` | index | Row of the per-declaration atlas this example was joined to (the atlas indexes every declaration of `records.jsonl`, not only examples). | the row could not be joined (0 rows on corpus_v5b) |
| `join_mode` | code | How the row was joined to its declaration; see `_codes`. `0` (exact, through the shard's own `prov` ordinal) on every corpus_v5b row. | unjoined |
| `row_dup_rank` | count | Among rows carrying the same `decl` name, this row's position (0 = first). Non-zero only on the duplicate-name stratum. | — |
| `n_rows_same_name` | count | How many rows carry this `decl` name (1 = unique). | — |
| `char_start` | bytes | Byte offset of the declaration in its source file — the ordering key a per-module census needs. | — |

## `origin` — Where the declaration comes from: library, module, theory, subject, role.

| column | unit | meaning | -1 means |
|---|---|---|---|
| `library` | dict | Source library: `flt_definitions`, `flt_p2m`, `flt_theorems`, `mathlib`. Decode with `_lookup` or read `library_s`. | — |
| `module` | dict | The Lean module the declaration lives in (`module_s`). | — |
| `keyword` | dict | The declaring keyword as written: `theorem`, `lemma`, `instance`, … (`keyword_s`). | — |
| `theory` | dict | The module's first segment below its library root (`Mathlib.Analysis.X` -> `Analysis`). Right for mathlib; for FLT solution files it is `Sol` for almost everything — use `subject` there (`theory_s`). | — |
| `topic` | dict | One level finer than `theory` (`Analysis.Calculus`) (`topic_s`). | — |
| `subject` | dict | The finest subject axis the module path asserts: the FLT area of a solution/shim file, the OBJECT of a definition file, mathlib's top level. Values of different `subject_kind` are not commensurable (`subject_s`). | — |
| `subject_kind` | code | Which rule produced `subject`; see `_codes`. | — |
| `solution_key` | dict | The FLT PROBLEM a row belongs to: the stem shared by a solution file, its shim and every local helper inside it. Empty string for mathlib. The unit a leakage-safe split needs (`solution_key_s`). | — |
| `role` | code | Structural role of the declaration; see `_codes`. | — |
| `is_standalone` | bool | 1 = a top-level result: `role != 2` (not a helper inside a solution file) and not private. NOT the same as having no premises. | — |
| `is_private` | bool | Declared `private` (file-local; no other module can cite it). | — |
| `is_thm` | bool | The extractor classed the declaration as a theorem (1 on every corpus_v5b row: examples are theorems, lemmas and Prop-valued instances). | — |
| `file_ok` | bool | The extractor's verdict on the whole FILE the declaration came from (1 = elaborated cleanly). | — |
| `n_file_problems` | count | Problems the extractor recorded for that file. | — |
| `n_opens` | count | `open` directives in scope at the declaration — every unqualified name in its statement resolves through them. | — |

## `shard` — Budgets read from the shard itself, in TOKENS of the shard's tokenizer. These are what a geometry decision (lt/ly/lp/k_max) selects on.

| column | unit | meaning | -1 means |
|---|---|---|---|
| `target_len` | tokens | Tokens in the TARGET statement as the shard encodes it — the `lt` budget. | — |
| `proof_len` | tokens | Tokens in the gold proof as the shard encodes it — the `ly` budget. | — |
| `n_premises` | count | BASE slots the row carries: its gold premises (the `k_max` budget). Distractors are drawn per epoch and are NOT counted here. | — |
| `max_premise_len` | tokens | Longest slot REST in tokens, AFTER the build's own truncation to `lp - name_lp` (248 on corpus_v5b) — so it answers 'would a narrower lp truncate this row', never 'how long was the premise'. | — |
| `sum_premise_len` | tokens | All slot RESTs summed — what packing the BASE would cost. | — |
| `n_spans` | count | Tactic spans the shard row carries (0 = none, e.g. term mode). | — |
| `n_prem_uses` | count | Premise citations in the proof WITH REPETITION: every proof token that is a pointer into BASE. | — |
| `n_prem_uses_distinct` | count | DISTINCT BASE slots the proof points at — the slots the proof actually supervises. | — |
| `n_gold_unpointed` | count | Gold slots the proof never points at: `n_premises - n_prem_uses_distinct`. | — |

## `statement` — The target statement, read from its pretty-printed type (`pp_type`) — characters, atoms, bracket structure, the binder telescope.

| column | unit | meaning | -1 means |
|---|---|---|---|
| `stmt_chars` | chars | Characters of the TARGET as the shard encodes it (source text). `type_chars` measures the pretty-printed type instead; the two are different surfaces. | no statement source (1 row on corpus_v5b) |
| `type_chars` | chars | Characters of the pretty-printed type. | — |
| `type_lines` | count | Lines of the pretty-printed type. | — |
| `type_atoms` | count | Lexer atoms (identifiers, symbols, literals) in the type. | — |
| `type_distinct_atoms` | count | Distinct atoms in the type. | — |
| `type_depth` | count | Maximum bracket nesting depth of the type. | — |
| `type_nodes` | count | Subterms as written: bracket groups plus the maximal token runs between them. | — |
| `type_dag_nodes` | count | Distinct subterms (equal normalised text counted once). `1 - type_dag_nodes/type_nodes` is the type's repeated structure — a LOWER bound on sharing in the real term. | — |
| `type_truncated` | bool | The type exceeded the 20,000-character scan cap and the structural columns describe its prefix. | — |
| `n_binder_explicit` | count | Explicit `( )` binders in the leading telescope. | — |
| `n_binder_implicit` | count | Implicit `{ }` binders. | — |
| `n_binder_instance` | count | Instance `[ ]` binders. | — |
| `n_binder_strict_implicit` | count | Strict-implicit `⦃ ⦄` binders. | — |
| `n_arrows` | count | Anonymous hypotheses `P → …` at top level (named arrow binders are counted as binders instead). | — |
| `concl_chars` | chars | Characters of the conclusion after the telescope. | — |
| `concl_depth` | count | Bracket depth of the conclusion. | — |

## `proof` — The gold proof, from its source text and the extractor's tactic spans.

| column | unit | meaning | -1 means |
|---|---|---|---|
| `proof_chars` | chars | Characters of the gold proof source. | — |
| `prem_occ_chars` | chars | Characters the proof spends on premise CITATIONS (the source-level occurrences of BASE names). | the premise-occurrence alignment refused this row (never happens on corpus_v5b) |
| `proof_chars_skeleton` | chars | `proof_chars - prem_occ_chars`: the proof's size with every premise citation counted as 0 characters — invariant to how long the cited names happen to be. | the premise-occurrence alignment refused this row (never happens on corpus_v5b) |
| `n_prem_occ_src` | count | Premise occurrences found in the proof SOURCE. Differs from `n_prem_uses` (the shard's pointers) by what the build canonicalises and drops. | the premise-occurrence alignment refused this row (never happens on corpus_v5b) |
| `n_prem_occ_non_term` | count | Occurrences that matched a premise name but are not term references (case labels, `name :=` bindings) — never rewritten. | the premise-occurrence alignment refused this row (never happens on corpus_v5b) |
| `proof_lines` | count | Lines of the proof. | — |
| `proof_atoms` | count | Lexer atoms in the proof (comments stripped). | — |
| `proof_max_indent` | count | Deepest indentation, in spaces. | — |
| `has_tactic_proof` | bool | The proof is a `by` block (the extractor's flag). | — |
| `is_term_mode` | bool | The proof is a term, not a `by` block. | — |
| `is_degenerate` | bool | The build's own degenerate-proof screen fires (the same function the build drops rows with, so the two agree by construction). | — |
| `has_sorry` | bool | The proof text contains `sorry`, `admit` or `stop` as a whole token (a textual check; `shard.emitted_sorry_count` is the gated one). | — |
| `has_native_decide` | bool | The proof uses `native_decide` (trusted compilation, not kernel checking). | — |
| `n_tactics` | count | Tactic spans the extractor recorded. | — |
| `tactic_max_depth` | count | Deepest tactic nesting. | — |
| `n_tactic_kinds` | count | Distinct tactic kinds used. | — |
| `n_tac_have` | count | Tactics of family `have` (have, suffices, obtain, set, let). | — |
| `n_tac_rw` | count | Family `rw` (rw, rewrite, simp_rw, erw, subst, conv). | — |
| `n_tac_simp` | count | Family `simp` (simp, simpa, norm_num, push_cast, norm_cast, field_simp, ring_nf). | — |
| `n_tac_auto` | count | Family `auto` (aesop, decide, omega, linarith, nlinarith, positivity, polyrith, tauto, gcongr, bound, fun_prop, measurability, continuity). | — |
| `n_tac_case` | count | Family `case` (cases, rcases, rintro, induction, match, interval_cases, by_cases, constructor, refine, fin_cases). | — |
| `n_tac_close` | count | Family `close` (exact, apply, refine', assumption, rfl, trivial, ring, linear_combination). | — |
| `n_tac_intro` | count | Family `intro` (intro, intros, ext, funext, use, exists, left, right). | — |
| `n_tac_other` | count | Tactics in no family above — the residue, shown rather than implied. | — |

## `base` — The premise set (BASE) as the source-level dependency resolution produced it, and the cited premises' own sizes and locality.

| column | unit | meaning | -1 means |
|---|---|---|---|
| `has_deps_record` | bool | A `deps.jsonl` record exists. 0 => every other column of this group is -1. | — |
| `n_deps` | count | Premises the source-level resolution found (BASE's gold content before the build's filters; compare `n_premises`). | no `deps.jsonl` record for this declaration (on corpus_v5b: 24,659 rows, essentially the `instance` declarations) — NOT an empty BASE |
| `n_ambient` | count | Resolved names that belong to the ambient theory A — free to the model, never premises. | no `deps.jsonl` record for this declaration (on corpus_v5b: 24,659 rows, essentially the `instance` declarations) — NOT an empty BASE |
| `n_unresolved` | count | Written identifiers that named nothing in the environment (locals, binders, `this`, tactic configuration). | no `deps.jsonl` record for this declaration (on corpus_v5b: 24,659 rows, essentially the `instance` declarations) — NOT an empty BASE |
| `n_confirmed` | count | Deps the elaborator's own used-constants confirm. | no `deps.jsonl` record for this declaration (on corpus_v5b: 24,659 rows, essentially the `instance` declarations) — NOT an empty BASE |
| `n_unconfirmed` | count | Deps NOT in used-constants — legitimate (a `simp [foo]` argument that never fires) and expected non-zero. | no `deps.jsonl` record for this declaration (on corpus_v5b: 24,659 rows, essentially the `instance` declarations) — NOT an empty BASE |
| `n_ambiguous` | count | Deps whose token matched several constants, resolved by preference or tie-break rather than uniquely. | no `deps.jsonl` record for this declaration (on corpus_v5b: 24,659 rows, essentially the `instance` declarations) — NOT an empty BASE |
| `n_shadowed` | count | Binder names that WOULD have resolved to a premise had the binder been ignored — each one a local a naive extractor would put in BASE. | no `deps.jsonl` record for this declaration (on corpus_v5b: 24,659 rows, essentially the `instance` declarations) — NOT an empty BASE |
| `n_dot_on_local` | count | `x.foo` field notation on a local: a constant reached through the local's type, excluded from deps. | no `deps.jsonl` record for this declaration (on corpus_v5b: 24,659 rows, essentially the `instance` declarations) — NOT an empty BASE |
| `n_used_constants` | count | Distinct constants in the union of the proof's `spans[].used_constants`. | no `deps.jsonl` record for this declaration (on corpus_v5b: 24,659 rows, essentially the `instance` declarations) — NOT an empty BASE |
| `n_prem_indexed` | count | Cited premises the corpus index knows (so their size is known). | no `deps.jsonl` record for this declaration (on corpus_v5b: 24,659 rows, essentially the `instance` declarations) — NOT an empty BASE |
| `n_prem_unindexed` | count | Cited premises the index does not know — counted, never averaged as zero. | no `deps.jsonl` record for this declaration (on corpus_v5b: 24,659 rows, essentially the `instance` declarations) — NOT an empty BASE |
| `prem_chars_sum` | chars | Pretty-printed type characters summed over indexed premises. | no `deps.jsonl` record for this declaration (on corpus_v5b: 24,659 rows, essentially the `instance` declarations) — NOT an empty BASE |
| `prem_chars_max` | chars | Longest indexed premise type, in characters. | no `deps.jsonl` record for this declaration (on corpus_v5b: 24,659 rows, essentially the `instance` declarations) — NOT an empty BASE |
| `prem_atoms_sum` | count | Atoms summed over indexed premise types. | no `deps.jsonl` record for this declaration (on corpus_v5b: 24,659 rows, essentially the `instance` declarations) — NOT an empty BASE |
| `prem_atoms_max` | count | Most atoms in one indexed premise type. | no `deps.jsonl` record for this declaration (on corpus_v5b: 24,659 rows, essentially the `instance` declarations) — NOT an empty BASE |
| `n_prem_thm` | count | Indexed premises that are theorems. | no `deps.jsonl` record for this declaration (on corpus_v5b: 24,659 rows, essentially the `instance` declarations) — NOT an empty BASE |
| `n_prem_same_module` | count | Indexed premises from the target's own module. | no `deps.jsonl` record for this declaration (on corpus_v5b: 24,659 rows, essentially the `instance` declarations) — NOT an empty BASE |
| `n_prem_same_theory` | count | Indexed premises from the target's `theory`. | no `deps.jsonl` record for this declaration (on corpus_v5b: 24,659 rows, essentially the `instance` declarations) — NOT an empty BASE |
| `n_prem_same_library` | count | Indexed premises from the target's library. | no `deps.jsonl` record for this declaration (on corpus_v5b: 24,659 rows, essentially the `instance` declarations) — NOT an empty BASE |
| `n_prem_cross_library` | count | Indexed premises from another library. | no `deps.jsonl` record for this declaration (on corpus_v5b: 24,659 rows, essentially the `instance` declarations) — NOT an empty BASE |
| `prem_max_distance` | count | Farthest premise, in module-path segments not shared (0 same module, 2 sibling, >= 4 another theory). | no `deps.jsonl` record for this declaration (on corpus_v5b: 24,659 rows, essentially the `instance` declarations) — NOT an empty BASE |

## `sufficiency` — What the gold proof CHARGES (the elaborator's used constants) against what BASE offers — the per-row proxy for 'is the gold proof solvable from BASE'.

| column | unit | meaning | -1 means |
|---|---|---|---|
| `charge_basis` | code | Where the charge columns come from; see `_codes`. | — |
| `n_charged` | count | Distinct constants the proof charges (union of `spans[].used_constants`). | no tactic spans to read a charge from — a term-mode proof (`charge_basis = 0`; 164,651 rows on corpus_v5b) |
| `n_charged_premise` | count | Charged constants that are premises. | no tactic spans to read a charge from — a term-mode proof (`charge_basis = 0`; 164,651 rows on corpus_v5b) |
| `n_charged_outside_base` | count | Charged premises NOT in BASE. Over-counts (instances, projections, `decide` arrive here): read as a ranking, not a rate. | no tactic spans to read a charge from — a term-mode proof (`charge_basis = 0`; 164,651 rows on corpus_v5b) |
| `n_deps_uncharged` | count | BASE premises the proof never charges (legitimate: an unfired `simp` argument). | no tactic spans to read a charge from — a term-mode proof (`charge_basis = 0`; 164,651 rows on corpus_v5b) |
| `n_charged_thm` | count | Charged premises that are theorems. | no tactic spans to read a charge from — a term-mode proof (`charge_basis = 0`; 164,651 rows on corpus_v5b) |
| `n_thm_outside_base` | count | Charged theorems NOT in BASE — the sharper reading of `n_charged_outside_base`. | no tactic spans to read a charge from — a term-mode proof (`charge_basis = 0`; 164,651 rows on corpus_v5b) |
| `n_thm_outside_base_manual` | count | The same, charged by NON-automation spans only (a `simp`/`aesop` step charges its whole default set, which is ambient). The sharpest rung: a theorem missing here is a defect of the extraction. | no tactic spans to read a charge from — a term-mode proof (`charge_basis = 0`; 164,651 rows on corpus_v5b) |
| `n_resolved_outside_base` | count | Premise-universe constants the proof names (re-resolved offline under the name table's boundary, `scmd.data.premise_audit`) that the recorded BASE does not carry — each one reaches the model as spelled-out vocabulary, never a pointer. Lexer-based: the FLT class is exact on hand-check, the Mathlib class about half noise. | no `deps.jsonl` record for this declaration (on corpus_v5b: 24,659 rows, essentially the `instance` declarations) — NOT an empty BASE |
| `n_resolved_outside_base_flt` | count | The same, restricted to FLT `Theorems.*`/`Definitions.*` constants — the class corpus_v5b's deps resolution classified ambient (it ran under `(Mathlib., P2M.)`). | no `deps.jsonl` record for this declaration (on corpus_v5b: 24,659 rows, essentially the `instance` declarations) — NOT an empty BASE |
| `n_private_cited` | count | Same-module private helpers the proof cites. M1's resolver sends them to ambient, so none is in BASE unless patched. | no `deps.jsonl` record for this declaration (on corpus_v5b: 24,659 rows, essentially the `instance` declarations) — NOT an empty BASE |
| `has_patch` | bool | The deps record was extended by `tools/corpus/deps_patch.py` (corpus_v5c's repair). | — |
| `n_literal_outside_base` | count | Distinct premise-universe names still WRITTEN in the shard's proof — what the model is actually shown (`tools/corpus/cited_outside_base.py --row-counts`). A LOWER bound: a shard row carries no `open` list. | the export was run without `--literal-counts` |

## `splits` — Which side of each held-out split the row is on.

| column | unit | meaning | -1 means |
|---|---|---|---|
| `split_file` | code | The `file` split: 0 train, 1 held out; see `_codes`. | the name is absent from `splits.json` |
| `split_temporal` | code | The `temporal` split: 0 train, 1 held out. | the name is absent from `splits.json` |
| `split_novel_premises` | code | The `novel_premises` split: 0 train, 1 held out. | the name is absent from `splits.json` |

## `decoded` — Text copies of dictionary-coded columns, for reading without a join.

| column | unit | meaning | -1 means |
|---|---|---|---|
| `library_s` | text | `library` decoded to its string. | — |
| `module_s` | text | `module` decoded to its string. | — |
| `keyword_s` | text | `keyword` decoded to its string. | — |
| `theory_s` | text | `theory` decoded to its string. | — |
| `topic_s` | text | `topic` decoded to its string. | — |
| `subject_s` | text | `subject` decoded to its string. | — |
| `solution_key_s` | text | `solution_key` decoded to its string. | — |

## `ref` — every resolved reference (corpus_v5c, Article 12)

Written by `shard_metrics.py --export sqlite --refs <occurrences.jsonl>`. One row per identifier Lean's elaborator resolved in a statement or gold proof; keyed by `decl_ord`, never by name.

| column | type | meaning |
|---|---|---|
| `decl_ord` | INTEGER | The citing declaration: its index among all declarations of records.jsonl (join to `rows.decl_ord`, or to the atlas). |
| `const` | TEXT | The constant referenced, demangled (a private helper under its user name). |
| `where` | TEXT | `statement` or `proof`. |
| `char_start` | INTEGER | Codepoint offset of the reference: into `proof_source` for a proof reference, into `stmt_source` for a statement reference. |
| `char_end` | INTEGER | End offset, exclusive, in the same coordinates. |
| `first_piece` | INTEGER | 1 if the reference is a WRITTEN name's first piece — what depth-1 BASE is built from; 0 for field notation after a `.` or a case-alternative label. |
| `source` | TEXT | `ilean` (the elaborator's resolution of the source); `kernel` is reserved for the declaration base's kernel-term surplus. |

## Codes

**`role`**

| code | meaning |
|---|---|
| 0 | unknown — no rule matched |
| 1 | solution — the flagship target of a solution file |
| 2 | solution_helper — a local lemma inside a solution file |
| 3 | theorem_shim — the statement a solution proves |
| 4 | definition_support — an object and its API |
| 5 | library — mathlib, or anything with no solution-file structure |

**`subject_kind`**

| code | meaning |
|---|---|
| 0 | unknown — no rule matched, and the subject is the empty string |
| 1 | solution_file — the FLT subject area, from the `P2M.Sol.S_<Area>_…` module |
| 2 | theorem_shim — the same area, from `Theorems.Thm_<Area>_…` |
| 3 | definition_file — an OBJECT name, not a namespace, from `Definitions.Def_<Object>_…` |
| 4 | mathlib_top — mathlib's own curated top level; equals `theory_of` by construction |

**`charge_basis`**

| code | meaning |
|---|---|
| 0 | none — no spans and no used-constant record; the row carries -1 for every charge column |
| 1 | spans — the union of `spans[].used_constants`, the elaborator's own answer |

**`join_mode`**

| code | meaning |
|---|---|
| -1 | unjoined |
| 0 | exact — through the shard's `prov` declaration ordinal |
| 1 | by name, and the name is unique |
| 2 | by name, and the name is ambiguous — attributed to its FIRST declaration |

**`split_file`**

| code | meaning |
|---|---|
| -1 | unassigned — the name is absent from splits.json |
| 0 | train |
| 1 | held out (test side) |

**`split_temporal`**

| code | meaning |
|---|---|
| -1 | unassigned — the name is absent from splits.json |
| 0 | train |
| 1 | held out (test side) |

**`split_novel_premises`**

| code | meaning |
|---|---|
| -1 | unassigned — the name is absent from splits.json |
| 0 | train |
| 1 | held out (test side) |

Every `bool` column is `0` = no, `1` = yes.

## Worked queries

**Rows citing a premise outside BASE, by library (the corpus_v5b defect; skipping -1)**

```sql
SELECT library_s, COUNT(*) AS n, SUM(n_resolved_outside_base > 0) AS outside, SUM(n_resolved_outside_base_flt > 0) AS flt, SUM(n_private_cited > 0) AS private FROM rows WHERE n_resolved_outside_base >= 0 GROUP BY 1
```

**Rows per library and role**

```sql
SELECT library_s, role, COUNT(*) AS n FROM rows GROUP BY 1, 2 ORDER BY 1, 2
```

**Standalone mathlib theorems that fit a 512-token statement and 1024-token proof**

```sql
SELECT COUNT(*) FROM rows WHERE library_s = 'mathlib' AND is_standalone = 1 AND target_len <= 512 AND proof_len <= 1024
```

**Proof size with premise citations counted as zero, by library (skipping -1)**

```sql
SELECT library_s, AVG(proof_chars_skeleton) FROM rows WHERE proof_chars_skeleton >= 0 GROUP BY 1
```

**The FLT subjects with the most solution-file helpers**

```sql
SELECT subject_s, COUNT(*) AS n FROM rows WHERE role = 2 GROUP BY 1 ORDER BY n DESC LIMIT 10
```

**Held-out file split, by library**

```sql
SELECT library_s, split_file, COUNT(*) FROM rows GROUP BY 1, 2
```

**Rows whose gold proof charges a theorem not in BASE, by a hand-written step**

```sql
SELECT COUNT(*) FROM rows WHERE n_thm_outside_base_manual > 0
```

**Decode a column through the lookup table instead of the _s copy**

```sql
SELECT l.value, COUNT(*) FROM rows r JOIN _lookup l ON l.column_name = 'theory' AND l.code = r.theory GROUP BY 1 ORDER BY 2 DESC LIMIT 10
```

