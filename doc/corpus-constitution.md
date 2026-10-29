# The SCMD corpus constitution

**Version 1 — adopted 2026-09-25.** **Enforcement status:**
- The compliance subset is frozen: `tests/fixtures/compliance_subset.json`, sha `77ce3837…` since
  amendment row 5 and `bf448a55…` before it.
- `tests/compliance/` enforces Articles 1, 3, 4, 5, 6, 9 and 13 over it.
- Since amendment row 7 a corpus is a DATABASE and a training set is a VIEW of it.
  `tests/compliance/test_database.py` reads a database bundle for the corpus-level Articles, and the
  view audit (`scmd/data/view/audit.py`) measures the view-level ones. Both are live over fixtures,
  and the database suite also over the compliance subset's database. No v5d database release exists
  yet.
- Articles 2, 7, 8, 10, 11 and 12 are enforced partly or not yet. §"Enforcement map" says which,
  test by test.
- Article 2's open question was closed the same day: tactic syntax only. This document says what a corpus row *is*. Every corpus this
project builds — pretraining, finetuning, evaluation populations — is built under it, and a builder
or a shard that disagrees with it is wrong, whatever else it passes.

## Standing

- **Authority.** For *how a corpus is constructed* this document is the authority, as
  `config/gates.toml` is for thresholds and `SCOREBOARD.md` for stage status (`plan/plan.md`,
  authority table). Where code, a host config, a plan document or a report disagrees with an
  Article, the Article wins and the other is a defect to be filed.
- **Enforcement.** Every Article names the compliance test that enforces it (`tests/compliance/`,
  `measure` tier, run on a bundle of the frozen mathlib compliance subset — §"The compliance
  subset") and the refusal reason under which a violating row is dropped. An Article with no live
  test is not enforced, and §"Enforcement map" says so in its state column;
  `tests/unit/test_corpus_constitution.py` fails if the map names a test that does not exist.
- **Amendment.** An Article changes only by a dated entry in §"Amendments", in the same commit as the
  test that enforces the new text. The entry states what changed, why, and which existing corpora it
  makes non-compliant. Moving a rule after seeing which way a measurement falls is the move WR-20
  refuses; this procedure exists so that a rule change is visible as one.
- **Non-retroactivity, stated honestly.** Adoption does not make an existing corpus compliant, and it
  does not delete one. §"Where the existing corpora stand" records, measured, which Articles each
  one violates. A non-compliant corpus may still be trained on for a comparison it already anchors;
  it may not be described as satisfying this document.

## Why this document exists

On 2026-09-25 the maintainer found that corpus_v5b's gold proofs **name** constants that are neither
in `BASE` nor in the ambient theory. Measured the same day over the whole corpus (node1, re-resolving every declaration offline and
joining to the 695,636 rows whose name first occurs there — a name join, which Article 9 forbids;
duplicate names are collapsed): **22.5% of rows** cite at least one premise with no
slot — FLT flagship solutions **57.8%**, P2M helpers **28.9%**, mathlib rows **8.1%**; corpus_v2,
built by the same machinery on mathlib alone, **3.2%**. Such a name reaches the model as vocabulary
tokens: the row trains it to **spell a library name from memory** instead of selecting a presented
premise, which is the opposite of claim C1, and — because 70% of the affected held-out rows had every
missing name spelled out in some training row — held-out evaluation rewards the recall.
Both figures are **lower bounds under this document**: they were taken with Init/Std/Lean constants
ambient and with term-position words such as `rfl`, `absurd` and `.symm` excluded as noise, both of
which Article 2 now counts.

The causes were several bugs, and each has a fix. But the maintainer's diagnosis goes under them:
**the corpus handled constants by NAME.** A name was resolved against a prefix list, a prefix list
lived in a host file, and every step at which a name could be misfiled produced a plausible number
rather than an error. Read as lambda terms, a proof's constants are *references*; what they are
called is inconsequential. The Articles below make that the rule, and make each way it failed a test.

The causal chain, because an Article that does not name what it prevents gets weakened later:

1. **The boundary was host configuration, not an input of the corpus.** corpus_v5b's P2M deps were
   resolved on a GCP host whose config was never committed; the recorded deps agree with a
   `(Mathlib., P2M.)` boundary on **0.89** of declarations and with the four-source union the build
   declares on **0.625** (8,460 P2M declarations from ONE contiguous 600-line slice of `records.jsonl`,
exact deps-set equality, pre-`e250d58` resolver — clustered in a few modules, so a mechanism
confirmation, not a rate; a module-level 5% draw with the repaired resolver reads 0.802 / 0.698 on
P2M). Every FLT `Theorems.*`/`Definitions.*` constant was therefore filed
   *ambient*. `deps.jsonl` records no boundary, so the build — declaring the union — could not see the
   disagreement. → Article 5.
2. **`A` was defined as "every module outside `Mathlib.`"** (`scmd/lean/ambient.py`,
   `DEFAULT_PREMISE_PREFIXES`), which makes ~130k Init/Std/Lean constants free. The intended `A` was
   always the tactic language. → Article 2.
3. **A missing record became an empty BASE.** `build_examples` reads `deps_by_name.get(name, ())`;
   corpus_v5b ships 24,630 rows with no deps record, corpus_v2 13,926. **This was reported** —
   `doc/corpus-review-2026-08-15.md` §5.4, 7.28% of corpus_v3 — and recurred. → Article 6.
4. **Same-module private helpers were filed ambient** (`NameUniverse.is_premise` reads the public
   table only), and FLT solution files are built from private helpers. → Article 3.
5. **Nothing checked a gold proof against `BASE ∪ A`.** scmd-bench v1's grading rule 6 (*"every
   theorem the proof names is in BASE or ambient"*) was applied to submissions and never to the
   corpus's own gold; the atlas column `n_thm_outside_base_manual` (> 0 on 402k v5b rows) existed and
   gated nothing. → Articles 1, 8.
6. **The boundary guard mutated code, never configuration.** `doc/corpus-review-2026-08-19.md` FR-1
   rated the boundary "the best-guarded thing" in the project — and its test proves that a *code*
   change is caught. The failure arrived through a config file. → Article 10.
7. **Findings that were filed did not land.** `doc/corpus-v4-audit-2026-08-22.md` §3: none of the
   fifteen actions two reviews proposed had landed. A review whose actions are not tests is a
   paragraph. → the enforcement clause of §"Standing".

## Definitions

- **Target.** A theorem whose statement and proof a row is built from.
- **Constant.** A global declaration of the Lean environment — theorem, definition, structure,
  class, instance, projection, recursor, auxiliary — from any package, `Init` included.
- **Occurrence.** A position in a statement or proof, as *source* (the token stream the model reads
  and writes) or as *term* (the kernel expression the elaborator produced), at which a constant is
  used.
- **Reference token** (named *reference* until amendment row 7). A token that denotes a constant or
  a local without spelling its name. It is one of:
  - a **slot pointer** (`V + j`, `j` indexing the row's `BASE`);
  - a **local index** (a canonical binder name, Article 4);
  - a **handle** (a per-row slot name inside a slot's type);
  - the **anonymous constant** `⟨c⟩`;
  - a declared ambient constant's own token.
- **Reference span** (row 7). A span of stored text, in code points, mapped to one declaration id (or
  to one local), with a kind:
  - `term`, `field_notation`, `leading_dot`, `alias` — these denote a constant;
  - `label`, `pattern`, `named_arg`, `notation`, `tactic_arg`, `option`, `auxlocal` — these do not.
    `option` (a `set_option` name) and `auxlocal` (a `where` or `let rec` helper the proof itself
    defines) were added when the row was adopted, after the implementation met them.
- **Database** (row 7). A scmdb release: one row per declaration, text with reference spans, kernel
  terms, and the graph (Article 12). It is identified by `database_id`.
- **View** and **view spec** (row 7). A training set, and the committed file that names everything a
  view decides. A view is identified by `view_id`.
- **Boundary of a target.** The set of constants its statement and gold proof NAME, as the elaborator
  resolved each written identifier (`.ilean` references; the first piece of a dotted atom; labels
  exempt) — the target's **depth-1** dependencies (Article 3, amendment row 4). It includes the
  statement's *vocabulary* (`Finset.sum`, `CommRing`): the model needs those constants to WRITE the
  target, exactly as it needs lemmas to write the proof. Lemma or vocabulary, each is one constant and
  one reference.
- **Term references.** The constants the kernel term of the statement and gold proof contains. They
  include the boundary and a **surplus** no source token names (instances, what `simp` or `omega`
  picks, notation's constants). Recorded as ground truth (Article 12); not mandatory BASE (row 4).
- **Dependency graph.** The graph whose nodes are declarations and whose edges run from a declaration
  to the constants its own type (and, for a transparent definition, its body) and proof reference.
  Depth 1 of a target is its boundary; depth 2 is the boundary of those constants' types; and so on
  (Article 12).
- **BASE.** The row's presented premise set: at least the boundary minus `A`, plus whatever deeper
  ancestors and distractors the training view chooses (Article 12).
- **Ambient theory `A`.** What the model may emit without a reference: Lean syntax, plus a corpus's
  declared ambient constants (Article 2).
- **Corpus spec.** The committed file that names every input deciding which rows exist and what they
  contain (Article 5). A **row** is an example of a corpus built from one spec. Since row 7 the corpus
  spec is the **database spec**: the scmd-bench corpus TOML plus its renderer options.
- **Comment.** Text that Lean's lexer does not read as code: a line comment, a block comment, a doc
  comment or a module doc (Article 13). A `--` inside a string literal is not a comment.

## The Articles

Each Article gives (a) the rule, (b) the incident it answers, (c) the test that enforces it, and (d)
the reason a violating row is refused under. Test names are in `tests/compliance/`; a name written `planned` does not exist yet and enforces nothing until it does (`tests/unit/test_corpus_constitution.py` checks both directions).

### Article 1 — Constants are references, never names

**(a)** **One token, one tactic, declaration, constant or term.** Every occurrence of a constant in a
target statement, a gold proof or a slot's own type is ONE token: a reference to a BASE slot, or —
only for a constant in the corpus's declared `A` (Article 2) — that constant's own vocabulary token.
No token stream a corpus ships spells a constant's name as text or splits it across subword pieces.
Slot names presented to the model are randomised (decided 2026-08-01); what a slot is *called* carries
no information, and only tactic names and declared ambient constants may be memorised.

Article 1 holds at two levels (amendment row 7). In a **database**, every constant occurrence in
stored text is exactly one reference span, and no constant is spelled outside one. In a **view**,
every reference span that denotes a constant is exactly one reference token of a kind the view spec
declares. A non-denoting span is syntax and stays text.

**The violation** is an occurrence of a constant that is in **neither BASE nor `A`**.

**(b)** corpus_v5b, 22.5% of rows; corpus_v2, 3.2% (§"Why this document exists"). The target
statement was never labelled at all — it ships as raw text, names included.

**(c)** `test_article1_no_constant_is_spelled_in_a_proof` and
`test_article1_no_constant_is_spelled_in_a_target` — decode every row with pointers replaced by a
sentinel; resolve each remaining identifier in the row's own scope against the whole environment;
zero may denote a constant. Instrument: `scmd.data.compliance.spelled_constants`; the corpus-wide
counterparts are `scmd.data.premise_audit.literal_outside_base` (shard level) and `reresolve_decl`
(record level), on `corpus/v5c-premise-boundary`. At the database level (row 7):
`test_database_no_constant_is_spelled_outside_a_reference` and
`test_database_reference_spans_are_well_formed`, over a database bundle (instruments
`unreferenced_constants`, `reference_violations`). At the view level: the view audit's
`reference_token_violations` (`scmd/data/view/audit.py`), shown firing by
`test_nc13_a_view_writing_a_base_reference_as_text_is_a_token_violation`.

**(d)** `spelled_constant`.

### Article 2 — The ambient theory is syntax, plus what a corpus declares

**(a)** `A` is the frozen, digest-pinned union of two parts:

1. **The Lean language** — tactic names, keywords and notation tokens. This part is the same for every
   corpus. No library constant is in it: not mathlib, not `Init`, not `Std`, not `Batteries`.
   Notation (`+`, `∘`, `⁻¹`) is syntax at the source level; the constants it elaborates to
   (`HAdd.hAdd`, …) are term-level occurrences governed by Article 3's surplus clause.
2. **Declared ambient constants** (amended, row 3) — a **corpus-version-specific** list of constants
   (`rfl`, `congrArg`, a hard-to-render definition) that a build chooses to make ambient for
   convenience. Each declared constant is one token in every view built from the corpus (row 7; it
   was "one vocabulary token of the tokenizer" before the tokenizer moved to the view). The list lives in the corpus
   spec (Article 5), names each constant exactly (never a prefix or a module), states per entry why it
   is there, and folds into `corpus_id`. Declaring a constant ambient is a **build choice**, not a
   violation: it trades a BASE slot for a vocabulary row, and the evaluator scores against the same
   list (Article 8).

A constant a target uses is in its boundary (Article 3) and, unless it is declared ambient, in its
BASE; a constant it does not use is unused for that target. A constant is never ambient by default,
by module path or by host configuration.

**(b)** `DEFAULT_PREMISE_PREFIXES = ("Mathlib.",)` made every non-mathlib constant free; the v5 build
widened the prefix list and a host file narrowed it again, and either way a constant's freedom
depended on a string comparison against its module path.

**(c)** `test_article2_no_core_constant_is_spelled` — no core constant outside the declared list is
shown by name (live) · `test_article2_the_subject_declares_its_ambient_constants` — the bundle carries
the corpus's declared list, empty included (live) · planned `test_article2_declared_ambient_is_exact_names`
— every declared entry is one environment constant, never a prefix · planned `test_article2_A_is_pinned`
— `A`'s digest is the one the corpus spec names · `test_article2_declared_ambient_is_one_token`
— each declared constant encodes to exactly one token of the corpus's tokenizer (live since the merge
of `corpus/v5c-premise-boundary`, `tests/unit/test_ilean_deps.py`, on `A_v5c` and ms16k).

**Closed 2026-09-25 — tactic syntax only (row 1), then amended the same day (row 3)** to allow
declared ambient constants. The history, kept: The maintainer had given two readings in two
concurrent sessions: `A` = tactic syntax only, or `A` = a declared import root (core Lean plus the
tactic frameworks, their constants ambient). Asked to choose, the maintainer chose **tactic syntax
only** (Amendments row 1). So `Nat.le_add_right`, `Eq.symm` and `rfl` used as a term are boundary
constants and occupy slots like any mathlib lemma, and the default simp set is not free: what a
`simp` call consumes is Article 3's term surplus, reported per row.

**(d)** — (a build with a non-conforming `A` is refused whole; no row is built under it).

### Article 3 — The boundary is what the target references, and BASE carries it

**(a)** A target's boundary is its **depth-1** dependencies: every constant its statement and gold
proof **name**, as the elaborator resolved each written identifier (`.ilean`), lemmas the proof cites
and the vocabulary the statement is written in alike (rows 3 and 4). BASE carries the boundary minus
`A`; a constant a row writes that is in neither is Article 1's violation. Depth 1 is what the model
must be able to WRITE — the maintainer's criterion (2026-09-26) — so it is read from the source as
the elaborator resolved it, never guessed from text.

Two ground truths are recorded, and they answer different questions. The **source references**
(`.ilean`) define the boundary. The **kernel term**, read from the compiled environment
(scmd-bench-v2 / `scmdb`: `const_id`s and de Bruijn indices, nothing parsed, internal auxiliaries
expanded), records everything the proof actually uses; it is stored (Article 12) and checked. Then:

1. **BASE ⊇ boundary.** Checked against the elaborator's references, per row. The kernel term is
   re-accepted by the kernel with every theorem-premise replaced by an axiom of its type (`scmdb`
   premise rule v1), which proves the recorded term is the proof; a definition the proof must unfold
   (a `rfl` through a `def`) is recorded as a *transparent* slot, which carries its body.
2. **Source references are boundary even when the term lacks them, unless they are labels** (row 2,
   restated by row 4). A source name absent from the term — an unused `simp` argument, a lemma in a
   branch closed by `rfl` — is still a name the model is shown, so it takes a slot. A **label** is
   exempt: a structure-instance field label (Lean records a projection; the term uses the constructor)
   and a match-pattern constructor (compiled to a recursor) are syntax positions, like a
   case-alternative label, and are never rewritten.
3. **The surplus is recorded, not mandatory** (decided, row 4). Constants the term references and no
   source token names — the default simp set, instances, coercion lemmas, notation's constants — are
   stored per row (`term_surplus`). They are not depth 1: a view MAY present them, and says so in its
   spec; no corpus is non-compliant for omitting them. What reaches them is the tactic language,
   which is `A`.
4. **A private helper of the target's own module is boundary.** "Private is never a premise" is true
   across modules and false inside one.

**(b)** Items 1–5 of the causal chain; and `sufficiency_frac = 1.0` was vacuous wherever it compared a
proof against the same defaulted set it was building (`doc/corpus-review-2026-08-15.md` §5.3–5.4).

**(c)** `test_article3_base_carries_every_written_constant` (live, source half, lexer lower bound) ·
`test_article3_every_named_premise_is_in_base` (live, source half, elaborator-resolved) ·
`test_article3_source_only_references_are_labels_or_boundary` (live) ·
`test_article3_named_vocabulary_is_in_base` (live, asserted since row 3) ·
`test_article3_term_boundary_coverage_is_reported` (live, report-only — the surplus is recorded, not
mandatory, row 4) · planned `test_article3_kernel_accepts_axiomatised_premises` (today scmdb's own
`roundtrip` stage and scmd-bench `make e2e`) · planned `test_article3_same_module_private_is_boundary`.
Row 4 withdrew two planned tests: withdrawn `test_article3_base_covers_term_boundary` asserted a
surplus BASE the maintainer made optional, and withdrawn `test_article3_source_refs_within_term_refs`
a subset relation row 2 had already found false by construction.

**(d)** `boundary_not_in_base` (`source_ref_not_in_term` withdrawn with its test, row 4).

### Article 4 — Locals are canonical

**(a)** Binder and hypothesis names in statements and proofs are renamed in order of first binding
(`x₀, x₁, …` for terms, `h₀, h₁, …` for hypotheses) — the name is a local index, not information. The
renamed proof must still elaborate: a rename that breaks an `rcases` pattern, a named argument
(`(x := …)`) or a `case` tag is a refused row, not a silent edit.

**(b)** A local named like a constant is how a resolver manufactures a premise (Appendix A4's v1
defect; the `sq`/`abs` collisions); binder demotion in the label builder cost 14.25% of gold pointer
labels undetected for sixteen days (`doc/corpus-review-2026-08-19.md` FR-2). With canonical locals,
"is this a local or a constant" is decided by the binder table, never by the spelling.

**(c)** `test_article4_locals_are_canonical` · planned `test_article4_renamed_gold_elaborates` (a pinned
sample through S3's verifier, gold-oracle standard 1.000).

**(d)** `rename_breaks_elaboration`.

### Article 5 — Every input that decides a row is an input of the corpus, and is recorded

**(a)** The boundary rule, `A`, the source list and pins and the eval-population pins are named in
the **corpus spec** (the database spec, row 7), a committed file — never in a host config, never as
a default at a call site. The tokenizer, the geometry and everything else a training set decides are
named in the **view spec** (row 7). The database spec and the view spec are separate committed files,
and neither may be host configuration. A view build refuses a database whose `database_id` differs
from its spec's, and a run refuses a shard whose `view_id` differs from its config's. Each folds into `corpus_id`. Every intermediate artifact
(`records.jsonl`, `deps.jsonl`, the bank, the shard) records the digests of the inputs it was produced
under and the code revision that produced it; a consumer **refuses** an artifact whose recorded
digest differs from the spec's.

**(b)** Causal chain item 1 — the defect that produced most of corpus_v5b's 22.5%. Also
`doc/corpus-review-2026-08-15.md` FR-3 ("the premise boundary is a parameter at one call site and a
default at sixteen"), §5.2 (the evaluator ran at a different boundary from the corpus), FR-7 (no
corpus artifact records the code revision).

**(c)** `test_article5_deps_carry_their_boundary_digest` · planned `test_article5_build_refuses_foreign_boundary`
· planned `test_article5_no_host_config_decides_a_row`. Row 7: `test_database_names_its_database`
(a database bundle names its database and carries no tokenizer) · the view refuses a foreign database
(`test_nc14_a_view_refuses_another_database`) · a gate run checks a view's live input
(`test_a_gate_run_checks_a_views_universe_bytes`).

**(d)** — (a mismatched artifact refuses the whole build).

### Article 6 — Refuse, never default

**(a)** Information a row needs that is missing drops the row and is counted under a named reason. It
is never replaced by a default: no deps record is not an empty BASE, an unresolvable identifier is
not a local, an unknown token is not `<unk>`, an absent input path is not `""`.

**(b)** Causal chain item 3; `doc/corpus-review-2026-08-15.md` §5.4 (7.28% of corpus_v3 with an
empty BASE for want of a record) and FR-5 (`_corpus_inputs`' empty-string fallback in five tools);
corpus_v3's 6,376 shipped `<unk>` (`doc/corpus-review-2026-08-19.md` §3.1).

**(c)** `test_article6_no_row_without_a_deps_record` · planned `test_article6_no_unk` ·
planned `test_article6_unresolved_identifier_refuses`.

**(d)** `no_deps_record` · `unresolved_identifier` · `unk_token`.

### Article 7 — Every row is accounted for

**(a)** `n_examples` equals the rows emitted plus every refusal, itemised by the reasons of Articles
1–6 and the geometry drops, exactly. A reason with a non-zero count appears in the committed report.

**(b)** WR-122: corpus_v3 said *"Dropped 21489"* and itemised 19,452; 597 `sorry`-bearing blocks were
screened out with the number appearing nowhere.

**(c)** planned `test_article7_accounting_identity`.

### Article 8 — One contract, on both sides of training

**(a)** The admissibility rule a corpus's gold proofs satisfy is the same object the evaluator scores
a model's proofs against — one boundary, one `A`, loaded from the same spec. The corpus's own gold
passes the evaluator's admissibility check (scmd-bench rule 6) on every row.

**(b)** Causal chain item 5; `doc/corpus-review-2026-08-15.md` §5.2 — 536 names were premises to the
corpus and free to the evaluator, inflating `pass@k` against the corpus's own contract.

**(c)** planned `test_article8_gold_passes_the_evaluator_contract` ·
planned `test_article8_evaluator_loads_the_corpus_spec_boundary`.

**(d)** `gold_inadmissible`.

### Article 9 — Rows are keyed by position, never by name

**(a)** A row is identified by its ordinal (and its `records.jsonl` declaration ordinal, `prov`), never
by its declaration name. No component builds a `{name: row}` map. In a database, rows are keyed by
declaration id. In a view, rows are positional, and `prov` is the target's declaration id (row 7).

**(b)** `decls.txt` carries duplicate names by construction (9 on corpus_v2; S16 pre-flight); a
name-keyed map silently pairs the wrong rows.

**(c)** `test_article9_duplicate_names_keep_positional_identity` · for a view,
`test_nc15_gold_assembled_by_name_on_duplicate_names_is_caught`.

### Article 10 — A guard is proven by making it fail

**(a)** Every compliance test ships with a **negative control**: a mutated *input or configuration*
— not only mutated code — under which the test must fail, and a test asserting that it does. A guard
whose negative control passes is not a guard.

**(b)** Causal chain item 6: the boundary's guard was proven against a code mutation and the failure
arrived through configuration.

**(c)** planned `test_article10_every_article_has_a_failing_control`, over the controls in §"Negative
controls".

### Article 11 — Every slot carries a true statement (ratified)

**(a)** Every BASE slot — boundary or distractor — states something true in the environment the
target is proved in. Distractors are drawn from real premises; a presented paraphrase is proved
equivalent to what it replaces. (Decided 2026-08-01, when the false near-miss tier was withdrawn;
ratified here unchanged.)

**(b)** A false premise lets a proof derive `False` and score without selecting anything.

**(c)** planned `test_article11_slots_are_environment_constants_or_proved_paraphrases`.

### Article 12 — The corpus is a database of declarations; a training set is a view of it

**(a)** A corpus is built as a **database of declarations**, not only a list of examples:

1. **One row per declaration** — every target, and every constant any stored row references. A row
   carries that declaration's OWN type (and, for a transparent definition, its body), written under
   Articles 1 and 4, with each constant it mentions as a reference to that constant's row. A
   declaration's type is stored at its row once, never copied into the rows that use it: for
   `target : ∀ x, P x T`, the database holds the target row, a row for `T : Q`, a row for `Q`, …
2. **The dependency graph is stored**, so the depth-*k* closure of any row is a database query —
   cheap, and computed **without the Lean compiler**. Building a training set never re-elaborates.
3. **A training set is a view.** Its BASE MUST contain the target's depth-1 dependencies minus `A` —
   without them the target cannot be written nor the proof completed. Deeper ancestors, their types,
   and distractors are the **view's choice**, recorded in the view's spec; so is the K budget. Every
   constant still occupies one token (Article 1); how many slots a view spends is downstream of the
   corpus, not a property of it. A view spec records its `database_id`, tokenizer and fit
   certificate, geometry, reference-token policy per span kind, filters, split spec and distractor
   policy (row 7).
4. **The database keeps every ground-truth edge it can** (amendment row 4; the maintainer: "the
   database should contain as much ground truth information as possible"): statement→constant and
   proof→constant source references with their positions, the kernel-term references of statement
   and proof, and each constant's type references. A leakage rule — such as the GNN channel's "no
   edge from the target to its premises" ([S30]) — is a property of a **view**, declared in that
   view's spec; it is never a deletion from the database.

**(b)** Taken literally, "the model needs the vocabulary to write the target" puts the target's whole
past cone into every row: each vocabulary item has a type, whose constants have types, and so on. The
maintainer's resolution (2026-09-25): store the graph once, present depth 1, and leave the depth a
training design explores to the view. The kernel-term report on the compliance subset measured the
stakes: ~42 term constants per theorem row, 81% of them never written in the source.

**(c)** planned `test_article12_every_referenced_constant_has_its_own_row` ·
planned `test_article12_depth1_of_every_target_is_in_its_view_base` ·
planned `test_article12_depth_k_closure_is_a_query_without_lean` ·
planned `test_article12_ground_truth_edges_are_stored`. (scmd-bench's `make e2e` checks the first and
third over its own database: `scmd-bench:tests/e2e::test_article12_every_referenced_constant_has_its_own_row_with_its_type` and
`scmd-bench:tests/e2e::test_article12_depth_k_closure_is_a_query_without_lean`.)

**(d)** `dependency_row_missing` (a view whose target references a constant with no row of its own).

### Article 13 — Comments are not data

**(a)** No comment reaches the model, directly or through its tokenizer (amendment row 5).

1. **Rows.** No token stream a corpus ships carries comment text: not a target statement, a gold
   proof, a slot's type or body, or anything else a view encodes. Since row 7 this covers the text a
   database stores as well as every stream a view encodes. In a database, comments are blanked at
   re-elaboration, as `strip_comments` does: columns kept. The four comment forms are a line
   comment (`--` to the end of the line), a block comment (`/- … -/`, nesting), a doc comment
   (`/-- … -/`) and a module doc (`/-! … -/`). They are delimited as Lean's lexer delimits them
   (`Lean/Parser/Basic.lean:537-585` at the v4.31.0 pin). A string literal holding `--` is not a
   comment.
   - A builder removes comments before it tokenises, by blanking rather than cutting
     (`scmd.data.compliance.strip_comments`). Every remaining token keeps its column, which is what
     Lean's layout-sensitive parsers read.
   - Removal is grammatical for the first two forms, which the lexer treats as whitespace. It is
     also grammatical for a doc comment wherever the grammar makes one optional: `declModifiers`
     (`Lean/Parser/Command.lean:114-115`), an inductive constructor (`:211`), and mathlib's
     `#adaptation_note` (`Mathlib/Tactic/AdaptationNote.lean:53-61`).
   - The stripped statement and gold proof must still elaborate. A row where they do not is refused.
     It is never shipped with its comment.
2. **The tokenizer.** The text a corpus's tokenizer is fit to passes the same check. Since row 7
   this clause and (d) are view-level: the certificate belongs to the view's tokenizer. The tokenizer's
   `CARD.json` certifies it with a `fit_text` record: `comments = "stripped"`, the stripper that
   produced the text, and the sha256 of the stripped text.
   - A card without that record is a violation, not an unknown. Every artifact trained before this
     row read whole source files, so a missing record has only one reading.
   - What the vocabulary is chosen from is part of what the model is trained on.

Docstrings are the richest natural-language signal in mathlib, and that is the reason for this rule.
A deployment row carries none of them: a real `BASE` is Lean, and a proof is Lean. So a slot that
does carry a docstring trains the model to use prose it will never be offered. Natural language about
the mathematics is data only for a view that declares it as a channel of its own, in its spec. It is
never text left over inside a Lean stream.

**(b)** From the text a row ships, the builders remove exactly one comment: the doc comment at the
head of a signature (`scmd/lean/verify.py:101` `strip_attributes`, through `scmd/data/premise.py`'s
`_from_source`, which renders both targets and SOURCE slots). When a `--` or `/- … -/` comment heads
the signature instead, they remove only its MARKER and ship its prose (amendment row 6):
`strip_attributes` stops at the comment, and `_from_source` drops the marker as if it were the
declaration's written name. The prose then reaches the model with nothing a lexer can find, e.g.
`High priority shortcut lemma lemma map_mem_nonunits_iff …`. The other comment strippers in the tree
only classify: the degenerate-proof screen and the atlas. Everything else ships:
- `-- Porting note …` after a target's `:=`;
- `#adaptation_note /-- … -/` inside proofs;
- a class or structure slot rendered from source keeps its fields' docstrings. corpus_v2's
  `CompleteSpace` slot, for example, is
  `(α : Type u) [UniformSpace α] : Prop where /-- In a complete uniform space, every Cauchy filter converges. -/ complete : …`.

Corpus-wide counts are under §"Where the existing corpora stand". The row rate is small: 1.43% of
corpus_v2's rows and 4.85% of corpus_v5c's. (Row 5 stated 1.00% and 3.26%. Those count comments by
their marker alone, so they are lower bounds; row 6 adds the comments whose marker was eaten.) But no
step removes the comments, and the rate grew for a reason worth recording. corpus_v5c's BASE carries
the statement's vocabulary (row 3), and a class rendered from source brings its fields' docstrings
with it. So slot occurrences with a doc comment went from 4,056 in corpus_v5b to 19,900 in
corpus_v5c.

The tokenizer:
- ms16k is the tokenizer of corpus_v1, v2, v3, v5b and v5c. The other shards use ms32k or ms16ks.
  All three, and ms16kt and ms32kt, were fit to the 7,761 files of mathlib's seed-0 train half, read
  raw (`scmd/tok/train_bpe.py`).
- 7,725 of those files carry comments. 18,183,644 of their 86,148,648 characters (**21.11%**) are
  comment text: doc comments 11.28%, module docs 6.89%, block comments 1.80% (licence headers
  included) and line comments 1.14%.
- So about a fifth of the text that chose the vocabulary is prose that almost no row carries.

The maintainer ruled on 2026-09-28 that corpus_v2 and corpus_v5b were monumental failures.
Docstrings in the dataset was the first of the three reasons given.

**(c)** `test_article13_no_comment_in_a_target` · `test_article13_no_comment_in_a_proof` ·
`test_article13_no_comment_in_a_slot` · `test_article13_the_tokenizer_is_fit_to_comment_free_text` ·
planned `test_article13_stripped_gold_elaborates` (a pinned sample of stripped statements and gold
proofs through S3's verifier, to the gold-oracle standard of 1.000) ·
planned `test_article13_fit_text_rederives` (the card's stripped fit text re-derived from its
recorded inputs, with an equal digest).
- Instruments: `scmd.data.compliance.comment_spans`, `comment_text` and `tokenizer_fit_violation`.
- Row 7: `test_database_text_has_no_comment` over a database bundle; the view audit's
  `view_comment_rows` and `tokenizer_fit_certified` over a built view.
- The corpus-wide counterpart is `tools/corpus/comment_audit.py`, over a shard or over a tokenizer's
  fit files.

**(d)** `comment_text`, for a row whose stripped text does not elaborate. A tokenizer without the
certificate refuses the whole build.

## Enforcement map

What enforces each Article today. `tests/compliance/` runs over a bundle of the frozen subset
(`tools/corpus/compliance_bundle.py`); the build-side refusals landed on
`corpus/v5c-premise-boundary` (`bd50ec2`) and are cited where they discharge part of an Article.

| Article | enforced by | state |
|---|---|---|
| 1 proof | `test_article1_no_constant_is_spelled_in_a_proof` | live |
| 1 target | `test_article1_no_constant_is_spelled_in_a_target`; the target's own name counted as `art1_rows_target_names_itself` | live |
| 1 database | `test_database_no_constant_is_spelled_outside_a_reference` (`xfail(strict)` on GAP-M2-036…038); `test_database_every_constant_spelled_outside_a_reference_is_a_recorded_gap`; `test_database_reference_spans_are_well_formed` | live over the fixture (`tests/fixtures/compliance_database_bundle_mini.json`) and over the compliance subset's database bundle (`cdba51ab…`, 150 rows): spans well-formed, and every constant spelled outside a reference span sits at a position a gap records (`UNRECORDED_SHAPES`), 4 hits in 3 rows. NC-11 over all 8,355 rows of the subset: 26 hits in 21 rows on `cdba51ab…`, and 3 on `43a60b63…`, rebuilt with scmd-bench `4c7f449`'s repair. The 3 are mathlib's manifold notation, which tags none of its tokens (GAP-M2-037's residual); the view refuses those rows (`spelled_outside_reference`). No v5d database release exists yet |
| 1 view | the view audit's `reference_token_violations` (`scmd/data/view/audit.py`); `test_nc13_a_view_writing_a_base_reference_as_text_is_a_token_violation` | live over fixtures |
| 2 | `test_article2_no_core_constant_is_spelled` (the core half of Article 1's check, declared constants exempt); `test_article2_the_subject_declares_its_ambient_constants`; `ambient_constants` | live over the subset; no build yet declares its ambient list as data, so every existing bundle declares the empty list |
| 2 database | `test_database_declares_its_ambient_constants` | live over the fixture and the compliance subset's bundle; every database so far declares the empty list |
| 2 view | `test_ilean_deps.py::test_article2_declared_ambient_is_one_token` (each declared constant one token of the view's tokenizer) | live on the v5c side; a view-level run waits for a view that declares an ambient list |
| 3 source half | `test_article3_base_carries_every_written_constant` | live |
| 3 term half | `test_article3_every_named_premise_is_in_base`, `test_article3_source_only_references_are_labels_or_boundary` (asserted); `test_article3_named_vocabulary_is_in_base` (asserted); `test_article3_term_boundary_coverage_is_reported` (report-only until the surplus decision) — over scmd-bench-v2's `mathlib-compliance.terms.json` (`b1648be` on scmd-bench `constitution/syntax-only-ambient`; kernel sufficiency 7,183/7,183 rows with every premise axiomatised) | live over the subset; the kernel-sufficiency half is scmdb's own validator. The terms report was built for the pre-row-5 subset (`bf448a55…`, 118 modules), and `test_the_terms_report_is_for_the_frozen_subset_and_constitutional` refuses it against `77ce3837…`. It stays refused until scmd-bench-v2 re-exports `corpora/mathlib-compliance.toml` over the amended subset's 145 modules (27 new) |
| 4 | `test_article4_locals_are_canonical` | live; **deferred to corpus_v5d** (row 4) — corpus_v5c is built without renaming and fails this Article, disclosed |
| 4 database | `test_database_locals_are_canonical`; build side, scmd-bench's elab pass renames every printed binder and its row check refuses a row whose canonical form does not elaborate (`refused`), and its reader's `verify()` re-checks `locals_are_canonical` | live over the fixture and the compliance subset's bundle (1,508 locals in 150 rows, `cdba51ab…`). corpus_v5d is the first corpus built under this Article |
| 5 | `test_article5_deps_carry_their_boundary_digest`; build side `test_data_build_cmd_seam.py::test_a_deps_file_stamped_with_a_narrower_boundary_is_refused` | live; the build refuses only a STAMPED narrower file — an unstamped legacy file still builds with a warning, which Article 5 does not allow |
| 5 database | `test_database_names_its_database` | live over the fixture and the compliance subset's bundle |
| 5 view | `test_nc14_a_view_refuses_another_database`; `test_a_gate_run_checks_a_views_universe_bytes` | live for the view build. Row 7(iv)'s run half is not built: a run records the shard's `view_id` and compares its universe sidecar's bytes, but no config names a `view_id` to compare |
| 6 | `test_article6_no_row_without_a_deps_record`; build side `--require-deps-record` (`test_data_build_cmd_seam.py::test_require_deps_record_drops_exactly_the_rows_whose_base_nobody_computed`, on `corpus/v5c-premise-boundary`) | live; the build refusal is OPT-IN, which Article 6 does not allow |
| 7 | `test_data_drop_accounting.py::test_n_dropped_is_the_sum_of_the_declared_counters_and_nothing_else` | live at build level; not yet over the subset |
| 8 | — | not built |
| 9 | `test_article9_duplicate_names_keep_positional_identity`; `test_data_splits.py::test_split_indices_is_positional_because_decl_names_repeat` | live; `deps_by_name` is still name-keyed |
| 10 | `tests/unit/test_data_compliance.py` (every check shown firing and quiet); the v5b run below is NC-8 | partial — NC-1…NC-7 not built |
| 11 | — | not built |
| 12 | scmdb/4 stores a row with its type for every constant of the import closure, the references of each text row, and the type graph: scmd-bench's `make e2e` checks (a)1 and (a)2 over the compliance subset (`scmd-bench:tests/e2e::test_article12_every_referenced_constant_has_its_own_row_with_its_type`, `scmd-bench:tests/e2e::test_article12_depth_k_closure_is_a_query_without_lean`). A view's BASE is each row's depth-1 set by declaration id (`scmd/data/view/build.py::gold_of`), and `[S43d]`'s audit re-derives `depth1_in_base_frac` by its own path (`scmd/data/view/audit.py`) | built in scmdb and in the view; the four LeanDLLM tests (c) names are not written |
| 13 database | `test_database_text_has_no_comment` | live over the fixture and the compliance subset's bundle; scmd-bench's elab pass blanks every comment at re-elaboration, columns kept |
| 13 view | the view audit's `view_comment_rows` and `tokenizer_fit_certified` (`scmd/data/view/audit.py`) | live over fixtures |
| 13 | `test_article13_no_comment_in_a_target`, `test_article13_no_comment_in_a_proof`, `test_article13_no_comment_in_a_slot`, `test_article13_the_tokenizer_is_fit_to_comment_free_text`; corpus-wide `tools/corpus/comment_audit.py` | live over the subset. A bundle built before row 5 carries no slots and no tokenizer key, and is refused rather than read as clean. The suite reads markers only; since row 6 the corpus-wide audit also reads each target and slot from its source (`--records --deps`), so a comment whose marker the renderer ate is counted. Build side not built for the shard builders, which strip no comments (scmd-bench's database does: "13 database"), and no tokenizer card carries `fit_text` |

## Negative controls

Article 10's controls. Each is a build of the compliance subset under one mutation; the named tests
must go red.

| control | mutation | must turn red |
|---|---|---|
| NC-1 truncated boundary | the spec's boundary omits one source subtree the subset cites | Articles 1, 3 |
| NC-2 host override | a host config supplies a boundary the spec does not | Article 5 |
| NC-3 stripped digest | `deps.jsonl` without its boundary digest | Article 5 |
| NC-4 defaulted BASE | a row with no deps record admitted with `()` | Articles 3, 6 |
| NC-5 constants in `A` | `A` gains one library constant | Article 2 |
| NC-6 unrenamed locals | Article 4's rename switched off | Article 4 |
| NC-7 evaluator default | the evaluator loads its default boundary | Article 8 |
| NC-8 old rules | the corpus_v5b rules (`A` = non-Mathlib, per-host prefixes) | Articles 1, 2, 3, 5 |
| NC-9 comments kept | the builder's comment stripping switched off | Article 13 (target, proof, slot) |
| NC-10 whole-file tokenizer | the corpus names a tokenizer fit to whole source files | Article 13 (tokenizer) |
| NC-11 deleted span | one reference span deleted, the text unchanged | Article 1 (database) |
| NC-12 malformed spans | spans that overlap, fall out of range, or name an unknown id | Article 1 (database) |
| NC-13 name text in a view | the view writes a BASE reference as name text | Article 1 (view) |
| NC-14 foreign database | a view built against a different database (the builder refuses) | Article 5 |
| NC-15 gold by name | gold assembled by name on the duplicate-name fixture | Article 9 |

NC-11…NC-15 (row 7) are shown firing by `tests/unit/test_compliance_database.py`, on the mini
database bundle and on the view layer's hand-built database.

NC-8 is the one that shows the subset is doing its job: under the rules that produced corpus_v5b,
the subset must reproduce corpus_v5b's defect classes.

NC-9 and NC-10 hold today on every existing corpus, in the way NC-8 does. No build strips comments,
and ms16k was fit to whole files. So the amended subset's bundles of corpus_v2, v5b and v5c are red
on all four Article 13 tests (§"Where the existing corpora stand").

## The compliance subset

`tests/fixtures/compliance_subset.json`: a frozen set of mathlib declarations, **chosen, not drawn**,
from the failure classes the corpus_v2 and corpus_v5b reviews measured. It is an input with a sha,
regenerated only by an amendment — the lesson of S15's gold-oracle draw. Each class names its seed
declarations and the outcome the Articles require; `tools/corpus/select_compliance_subset.py`
documents how each class's members were found.

| class | where it was met | required outcome |
|---|---|---|
| no deps record (instances) | v5b 24,630 rows · v2 13,926 · v3 7.28% | slots, or refused `no_deps_record` — never an empty BASE |
| citation inside an automation argument (`aesop (add …)`, `grind […]`) | v5b resolver misses | a reference |
| same-module private helper | v5b | a slot |
| `Init`/core constant written in a proof | Article 2 | a slot, not ambient |
| protected name reached through `open` | `ambient.py` (41,010 names) | the right constant, as a reference |
| dotted declaration namespace; `open … in` / `set_option … in` wrappers | S2, S3 | a reference; the prefix is preserved |
| case-alternative labels; tactic keyword suffix-matching a constant | GAP-M4-001 | not a reference; the gold still verifies |
| field notation on a local (`h.symm`); binder shadowing a constant | FR-2; Appendix A4 | a local index, never a slot |
| environment-only constants (projections, `to_additive`, recursors) | GAP-M2-001 | a slot with a verified type |
| zero-written-premise `simp` proofs | R7; the Lean KB's 97,393-lemma simp set | source references `A` only; the term surplus is reported |
| duplicate declaration names | S16 pre-flight | positional identity holds |
| comment text in a target (`-- Porting note` after `:=`; a `/- … -/` in a statement that carries its proof) | Article 13: rows v2 249 · v5b 409 · v5c 410 (row 6; by marker alone 110 · 270 · 271, a lower bound) | no comment text: stripped and still elaborating, or refused `comment_text` |
| comment text in a gold proof (`-- …`, `#adaptation_note /-- … -/`) | Article 13: rows v2 1,328 · v5b 1,940 · v5c 1,924 | the same |
| comment text in a slot (a class slot's field `/-- … -/`) | Article 13: rows v2 1,252 · v5b 14,856 · v5c 31,865 (row 6; by marker alone 540 · 4,708 · 20,797, a lower bound) | no comment text in any slot |

Amendment row 5 added the last three classes and regenerated the subset, changing its sha from
`bf448a55…` to `77ce3837…`.
- The comment classes read the shard as the model reads it. They are drawn from corpus_v5b's mathlib
  rows, round-robin over comment kinds.
- The thirteen earlier classes are unchanged. With the original inputs, the pre-amendment script
  reproduced the committed fixture byte for byte.

## Where the existing corpora stand

**None of the existing corpora is compliant.** Two measurements, which answer different questions.

**On the compliance subset** — the enforceable Articles, rows of the frozen subset as each shard
shows them (`tools/corpus/compliance_summary.py`, node1, 2026-09-25; bundles and summaries under
`/data/scmd/compliance/<corpus_id>/`). The subset is chosen to be defect-rich, so these are not
corpus-wide rates:

| rows violating | corpus_v5b (129 rows) | corpus_v2 (118 rows; 11 members absent at its older pin) |
|---|---|---|
| Art. 1 — proof spells a constant | 90 | 75 |
| … of which a library constant | 74 | 56 |
| … of which a core constant (`Init`/`Std`/`Lean`; binding since Article 2's closure) | 41 | 37 |
| Art. 1 — target spells a constant (own name excluded) | 115 | 103 |
| Art. 1 — target names itself | 129 (every row) | 118 (every row) |
| Art. 3 — proof writes a constant BASE lacks | 72 | 69 |
| Art. 3 — a THEOREM the elaborator resolved in the row's text is not in BASE (`.ilean`; rows joining the terms report) | 80 of 114 | 70 of 101 |
| … statement vocabulary (class/def/inductive) named and not in BASE — a violation since row 3 | 114 of 114 | 101 of 101 |
| … term references BASE carries, premise role (report-only) | 0.195 | 0.180 |
| Art. 4 — non-canonical locals | 106 | 94 |
| Art. 5 — deps carry no boundary digest | 129 | 118 |
| Art. 6 — emitted without a deps record | 23 | 23 |

The suite is RED on all six on corpus_v5b, which is negative control NC-8 passing: the rules that
produced v5b fail the constitution. Two construction defects the subset surfaced that no earlier
review names: **every target begins with the declaration's own name** (`<name> <binders> : <type>`),
so the statement tells the model which theorem it is; and **a `where`-structure instance puts
field definitions in its TARGET** (`Subalgebra.instSubsemiringClass`'s target carries
`add_mem {s} := add_mem …`), so part of the proof is shown as the statement.

**Corpus-wide** — Articles 1, 2, 3 and 6 on whole corpora:

| corpus | Art. 1 (rows spelling a constant) | Art. 2 (`A`) | Art. 3 (BASE ⊇ boundary) | Art. 6 (rows without a deps record) |
|---|---|---|---|---|
| corpus_v2 | 3.2% (lexical lower bound) | non-compliant: `A` = non-`Mathlib.` | not measured against a term boundary | 13,926 (7.2%) |
| corpus_v5b | 22.5% (re-resolved) · 10.0% (lexical) | non-compliant: per-host prefixes | 16.6% of rows miss an FLT `Theorems`/`Definitions` premise | 24,630 (3.5%) |

The target statement is unlabelled in every existing corpus, so Article 1 is violated on the target
side by construction; the figures above are the proof side only.

**Article 13, on the amended subset.** Subset sha `77ce3837…`, measured on node1 on 2026-09-28.
The bundles and summaries are under `/data/scmd/compliance/<corpus_id>/subset-77ce3837/`. The
2026-09-25 bundles above were left in place. They record no slots and no tokenizer, so the Article 13
suite refuses them.

| rows showing comment text | corpus_v5c (155 rows; 4 absent) | corpus_v5b (159 rows) | corpus_v2 (138 rows; 21 absent at its older pin) |
|---|---|---|---|
| in the target | 12 | 12 | 3 |
| in the gold proof | 15 | 15 | 12 |
| in a slot | 25 | 13 | 6 |
| tokenizer fit to comment-free text | no — ms16k, no `fit_text` | no — ms16k | no — ms16k |

These counts read markers only: the suite's slot and target tests do not see an eaten marker, and
the corpus-wide audit below does (amendment row 6).

All four Article 13 tests are red on all three corpora, as NC-9 and NC-10 require. The other Articles'
tests keep their 2026-09-25 verdicts: corpus_v2 and v5b are red on 1–6, and corpus_v5c is red on
1–4 and green on 5 and 6.

**Article 13, corpus-wide.** Rows carrying comment text in any stream they show, from
`tools/corpus/comment_audit.py` (node1, 2026-09-28). A slot is counted per occurrence and per
distinct token sequence.

| corpus | rows with comment text | target | gold proof (… with a doc comment) | slot occurrences (distinct slots) |
|---|---|---|---|---|
| corpus_v2 | 1,935 (1.00%) | 110 | 1,328 (51) | 553 of 429,538 (158 of 103,100) |
| corpus_v5b | 6,809 (0.97%) | 270 | 1,940 (62) | 4,851 of 3,441,104 (271 of 359,497) |
| corpus_v5c | 22,714 (3.26%) | 271 | 1,924 (61) | 21,829 of 7,581,162 (411 of 452,776) |
| ms16k's fit text | 7,725 of 7,761 files | — | — | 21.11% of 86,148,648 characters |

**Those rows count a comment by its marker, so they are lower bounds (amendment row 6).** The
renderer can eat a marker and ship the prose (Article 13(b)). The same tool, given the records and
deps each shard was built from (`--records --deps`, node1, 2026-09-29), also reads every target and
slot from the source it was rendered from (`scmd.data.compliance.shown_source_comments`). The table
below is the union of the two.
- Gold proofs are unchanged. A proof is copied verbatim, so its markers survive and the lexer sees
  them all.
- Outputs are `/data/scmd/compliance/<corpus_id>/comment_audit-row6.json`, sha256 `a2ecfc4e…`
  (v2), `6814ea4c…` (v5b) and `6a80f99f…` (v5c).
- The overcount probe (a leading doc comment, which the renderer always strips, matching with
  nothing else explaining it) reads 0 on all three.

| corpus | rows with comment text | target | slot occurrences | rows with a slot comment | joined by | not joined (read by marker only) |
|---|---|---|---|---|---|---|
| corpus_v2 | 2,750 (1.43%) | 249 | 1,304 of 429,538 | 1,252 | name (no provenance) | 18 rows ambiguous by name; 8 rows' slots |
| corpus_v5b | 17,021 (2.44%) | 409 | 16,969 of 3,441,104 | 14,856 | provenance ordinal | 178 rows' slots |
| corpus_v5c | **33,837 (4.85%)** | **410** | **35,453** of 7,581,162 | 31,865 | provenance ordinal | none |

corpus_v5c's three figures reproduce, to the unit, those the corpus_v5c review's refutation pass
reached with a different instrument (a head lexer; `doc/corpus-review-2026-09-28.md` §5, claim 1).
The rows that were not joined can only add to corpus_v2's and corpus_v5b's figures.

## Amendments

| # | date | article | change | corpora made non-compliant |
|---|---|---|---|---|
| — | 2026-09-25 | all | adopted (version 1) | all existing corpora — see above |
| 1 | 2026-09-25 | 2 | open question closed: `A` is tactic syntax only; no constant, core included, is ambient (the import-root reading is rejected) | all existing corpora (unchanged — they already failed on library constants) |
| 2 | 2026-09-25 | 3(a)2 | "source ⊆ term" replaced by "boundary = term ∪ source names, labels exempt". The kernel-term report showed the old text fails BY CONSTRUCTION: 1,201 of 8,803 subset declarations name constants their term does not contain — 36.7% structure-instance field labels, 2.1% match-pattern constructors (labels, now exempt), 28.9% premises named but unused (unused `simp` arguments; now slots). Disclosed as a rule change after a measurement: the change adds slots and exempts only syntax positions, so it cannot make a violating row pass | none newly — the old text was unsatisfiable by every corpus |
| 3 | 2026-09-25 | 1, 2, 3, 12 (new) | Maintainer, 2026-09-25: (i) a corpus may DECLARE ambient constants — a version-specific, exact-name list in its spec, each one vocabulary token; a build choice, not a violation. The violation is a constant in neither BASE nor `A`. (ii) One token, one tactic/declaration/constant/term. (iii) The target's vocabulary is part of its depth-1 boundary and so of BASE. (iv) The corpus stores the dependency graph, one row per declaration with its own type; a training view's BASE must hold depth 1, and deeper ancestors are the view's choice. Supersedes row 1's "no constant is ambient" | none newly: every existing corpus already fails Articles 1–3 with an empty declared list, and none declares one |
| 4 | 2026-09-26 | 1, 3, 12; 4 (deferral) | Maintainer, 2026-09-26: (i) depth 1 = what the source WRITES, elaborator-resolved (`.ilean`), statement and proof — measured on the compliance subset at 8.1 / 16 / 132 (mean / p90 / max) per row against 42.4 / 89 / 577 for every kernel-term constant; (ii) the target statement's constants are pointers; (iii) kernel-term surplus is recorded, not mandatory BASE; (iv) the database keeps every ground-truth edge, and leakage rules are view properties — the [S30] no-target-edge rule is re-scoped to the GNN view by a dated `gates.toml` row; (v) core constants the source writes are BASE slots, not declared ambient; (vi) Article 4 is deferred to corpus_v5d, and corpus_v5c discloses it as its one known violation. Restates row 2's "boundary = term ∪ source" as "boundary = source; term recorded" | none newly; corpus_v5c is built under this row |
| 5 | 2026-09-28 | 13 (new); the compliance subset; the bundle format | Maintainer, 2026-09-28. The ruling: corpus_v2 and corpus_v5b were monumental failures, and docstrings in the dataset was the first of three reasons. The rule: no comment or docstring text in any token stream, including the text the tokenizer is fit to (Article 13). The subset gains three classes (`comment_in_target`, `comment_in_proof`, `comment_in_slot`) and is regenerated, sha `bf448a55…` → `77ce3837…`; the thirteen earlier classes reproduce byte for byte. A bundle now records every row's slots and the shard's tokenizer, and a bundle without them is refused. Owed downstream: scmd-bench-v2's compliance terms report must be re-exported over the amended subset's modules, because Article 3's term half refuses a report built for another subset | every existing corpus (v2, v3, v5b, v5c) and every committed tokenizer (ms16k, ms32k and their twins, ms16kv4), each fit to whole source files |
| 6 | 2026-09-29 | 13(b); §The compliance subset (the target and slot classes' figures); §Where the existing corpora stand (Article 13, corpus-wide); the enforcement map | **Erratum: measurements, not rules.** Row 5's corpus-wide figures counted a comment by its marker, and the SOURCE renderer can eat a marker and ship the prose. `strip_attributes` (`scmd/lean/verify.py:101`) stops at a `--` or `/- … -/` head, and `_from_source` (`scmd/data/premise.py:138`) drops that marker as the declaration's written name. Found by the corpus_v5c review (`doc/corpus-review-2026-09-28.md` §5, claim 1). `tools/corpus/comment_audit.py --records --deps` now also reads each target and slot from its source (`shown_source_comments`), and the figures become the union: corpus_v5c 33,837 rows (4.85%), 410 targets and 35,453 slot occurrences, against row 5's 22,714 (3.26%), 271 and 21,829; corpus_v5b 17,021 (2.44%) against 6,809 (0.97%); corpus_v2 2,750 (1.43%) against 1,935 (1.00%). Row 5's figures are kept beside the new ones as lower bounds. No rule, test verdict or corpus standing changes, and the suite's tests still read markers only | none newly: every corpus was already red on all four Article 13 tests |
| 7 | 2026-10-01 | Definitions; 1(a); 2(a)2; 5; 9; 12(a)3; 13(a); the enforcement map; the bundle format; the negative controls | Maintainer, 2026-09-29: *"the choice of a tokenizer is a downstream task."* Adopted 2026-10-01 as drafted (`doc/v5d-rulings-DRAFT-2026-09-29.md`, `2ad62f5`), with two non-denoting span kinds added (`option`, `auxlocal`) after the implementation met them; the code and tests that enforce it land in the same commit (database bundles, `tests/compliance/test_database.py`, NC-11…NC-15, the view audit). (i) **The corpus is a database**, a scmdb release pinned by `database_id`. Every statement, proof, and constant type, value or field list it stores is text in which each constant occurrence is exactly one **reference span**, mapped to one declaration id, with a kind. The kernel terms are stored beside the text. It stores no token ids and no geometry. (ii) **A training set is a view.** A committed **view spec** names the `database_id`, the tokenizer and its fit certificate, the geometry (Lt, Ly, Lp, the K choices, k_max), how each reference kind is written as a token, the filters, the split spec and the distractor policy. (iii) **Article 1 holds at two levels.** In the database, one occurrence is one reference span. In a view, one reference span is one token. Article 2(a)2's one-token rule and 13(a)2's fit certificate move to the view, and a tokenizer without the certificate refuses the view build. (iv) **Identity.** `database_id` folds sources, pins, boundary, declared `A` and the renderer. `view_id` folds `database_id`, the tokenizer, the geometry, the view spec, the split spec and a digest of the view code. A view refuses every database but its pinned one, and a run refuses a shard whose `view_id` differs from its config's. (v) **Compliance subjects.** Corpus-level Articles read a database bundle, which carries no tokenizer key. View-level Articles read a view bundle. Legacy shard bundles keep measuring every corpus built before this row. (vi) **Ownership.** The database (text, reference spans, kernel terms, graph) is scmd-bench's; LeanDLLM builds views. This supersedes the 2026-09-25 split (`corpus/v5c-premise-boundary:doc/corpus-v5-releases.md:356-361`, kept verbatim) | none newly: v2, v3, v5b and v5c have no database, keep their verdicts, and are measured as legacy shards. Every committed tokenizer stays non-compliant as a view's tokenizer, as row 5 already says |
