# corpus_v5d: amendment rows 8–12 after the rulings of 2026-10-03 — DRAFT FOR THE MAINTAINER

**2026-10-03 · node1 · the text below is the text proposed. No row in it is in force; its defaults
are provisional for corpus v5e (status below).**
- The reasoning and the measurements are in `doc/v5d-thesis-review-2026-10-03.md`. That review is
  cited below as **TR**; the constitution as **C**; the v5d-mathlibonly review as **R**.
- A row enters `doc/corpus-constitution.md` only in the commit that carries the tests enforcing it,
  as row 7 did (C §Standing). The tests named below are `planned` until that commit.
- These rows were drafted after the measurements they cite. That is disclosed here (WR-20).
- Where a row depends on an open decision (TR §7), it states the draft's default as **[D#]**.
  Choosing another option changes that clause's text, not the row's structure.
- **Status, 2026-10-04 (maintainer).** The defaults below (D1–D6, D8–D13) are adopted as
  provisional defaults for corpus v5e, and D7 is to be settled by three pre-registered pilot arms.
  Rows 8–12 are to be ruled into the constitution after the v5e pilot. Until then they stay drafts,
  and the v5e gates list them, and Part 2's re-readings of the `[S43d]` keys, as assumed.

Context:
- Q1 and Q2, ruled on 2026-10-03 (R:1059-1128);
- the maintainer's clarification the same day: "names are not supposed to be provided";
- the maintainer's thesis: *"For the context we merely need to understand how objects relate to
  each other and how to assemble them. Their internal structure is less relevant or even
  irrelevant. For the target and its proof, the internal matters. We have to actually build the
  proof."*

---

## Part 1 · The rows

### 1.1 Row 8 — records and errata (no new rule)

| # | date | article | change | corpora made non-compliant |
|---|---|---|---|---|
| 8 | 2026-10-?? | Definitions (Boundary, Term references, Corpus spec); 1(a) | **Records, not rules.** (i) Ruling A2 (maintainer, 2026-10-01): every denoting span kind (`term`, `field_notation`, `leading_dot`, `alias`) defaults to a pointer; a view spec may still choose text, which the audit then counts. The constant a dotted suffix resolves to is therefore depth 1 and a BASE slot. (ii) Ruling A3 (maintainer, 2026-10-01): a view drops FLT's `Theorems.*` shims (`filtered_module`), and the database keeps them. (iii) Errata: "row" names two things, a **database row** (one per declaration, Article 12) and an **example** (one per target, a view's row); "Term references … include the boundary" becomes "overlap the boundary"; "the first piece of a dotted atom" becomes "including each dotted suffix the elaborator resolved" | none newly: this records practice since 2026-10-01 |

**Edits.**
- C:115-116: *"(`.ilean` references; the first piece of a dotted atom; labels exempt)"* becomes
  *"(`.ilean` references, including each dotted suffix the elaborator resolved; labels exempt)"*.
- C:120-121: *"They include the boundary and a surplus"* becomes *"They overlap the boundary (a name
  the source writes and the term lacks, such as an unused `simp` argument, is boundary and not a
  term reference: rows 2 and 4), and they carry a surplus"*.
- C:131-133: a *row* is a database row; an *example* is one target's training instance.
- Article 1(a): add *"Every denoting kind (`term`, `field_notation`, `leading_dot`, `alias`) is
  written as a pointer unless the view spec says `text`, which the audit counts (ruling A2)."*

**Tests.** `test_ruling_a2_writes_a_field_notation_span_as_one_pointer` is already live.

### 1.2 Row 9 — the kernel term is the statement of record (Q1)

| # | date | article | change | corpora made non-compliant |
|---|---|---|---|---|
| 9 | 2026-10-?? | Definitions (Database); 3(a); 4; 12(a)1; row 7(i) | Maintainer, 2026-10-03 (Q1). (i) The **statement of record** of every row, whether a target's statement or a constant's type, is its exact kernel term; every constant in it, explicit or implicit, is a reference to that constant's row. (ii) **Faithful means identity**: any encoding a view shows [D9: hybrid, the L0 print where its verdict meets D10, else the term] parses back to the stored term's digest [D10: `exact` or `alpha`, universe names canonicalised]. A read-back equal only up to definitional unfolding (`defeq_inst`) is not faithful. (iii) The **print is a column**: stored with its read-back verdict and its spans, and never the record. (iv) The **row check** elaborates the stored proof against the kernel type, the binders before the author's colon introduced (`after_colon`), never against a print. Supersedes row 7(i)'s "text … the kernel terms are stored beside the text", which inverts, and the 2026-09-30 `defeq_inst` ruling (scmd-bench `docs/v5d-probes.md`) | v5d-mathlibonly and B-7 as built: their row checks certified prints, and 6,841 `defeq_inst` statements were accepted in v5d-mathlibonly (B-7 is unreleased). The dev view: its targets are prints at any rung |

**Edits.**
- C:110-111, *Database*: "one row per declaration: its kernel term (the record), its text with
  reference spans (a column), and the graph".
- C:227-230, Article 3(a): "The kernel term is the record of what a statement says and what a proof
  uses. The source references record what the proof writes (Article 14)."
- Article 4: add "A statement of record is compared modulo binder names (`alpha`): canonical locals
  rename binders, never terms."
- C:386-388, Article 12(a)1, one sentence for rows 9 and 12: "A row carries that declaration's OWN
  type as its kernel term, each constant it mentions a reference to that constant's row; a
  definition's defining equations, and a structure's, class's or inductive's constructors and
  projections, are rows of their own (row 12)."

**Tests.**
- planned `test_database_statement_of_record_is_a_kernel_term`;
- planned `test_view_encoding_parses_back_to_its_term_digest`;
- **NC-16**: a view that serves a `defeq_inst` print as its target must turn red.

### 1.3 Row 10 — names are never served; the database keeps the plain print (Q2)

| # | date | article | change | corpora made non-compliant |
|---|---|---|---|---|
| 10 | 2026-10-?? | Definitions (Reference token); 1(a); 12(a)3; row 7(ii) | Maintainer, 2026-10-03 (Q2 and its clarification). (i) The database stores, per statement and per signature, its **plain L0 print** with its read-back verdict and spans. No other rung is printed. (ii) **Names are never served.** A view shows a row as its type [D9] with every constant an **index token**. One index denotes one row throughout an example [D1: indices drawn per load from a pool of H ≥ 400, so they carry no identity across examples]. Labels, case tags and options are not constants; they stay text from a declared label vocabulary [D6]. Named arguments are answered separately [D6]. (iii) Which referenced rows also enter an example is the view's **cutoff**. The view spec declares it with its index policy, and each example accounts its rows, tokens and out-of-context indices. (iv) Names stay in the database for decoding, display and the Lean harness. Supersedes the seven-rung render ladder, Article 1(a)'s randomised slot names, and a view writing `⟨c⟩` for a constant the example shows | v5d-mathlibonly: 16.4% of its served statements printed above L0 (B-7, unreleased, uses the same ladder). The dev view: its tokenizer has no `⟨c⟩`, so its slots spell 1,334,336 names (R:773) |

**Edits.**
- Definitions, *Reference token*: add **index token**, "an example-local token denoting one row; a
  slot's index token is its handle". `⟨c⟩` is kept only as a declared control arm.
- C:148-149, Article 1(a): "Slot names presented to the model are randomised (decided 2026-08-01);
  what a slot is *called* carries no information, and only tactic names and declared ambient
  constants may be memorised."
  becomes "No stream a view encodes carries a constant's name: a constant is an index token. Only
  tactic names, notation [D2], a declared label vocabulary [D6] and declared ambient constants [D7]
  have stable tokens."
- C:397-399, Article 12(a)3, and row 7(ii): the view spec also declares its index policy and its
  cutoff.

**Tests.**
- planned `test_view_streams_spell_no_constant_name`, over target, proof, slots and context (NC-13
  extended);
- **NC-17**: index tokens stable across examples turn red under the per-load default;
- **NC-18**: `⟨c⟩` written for a constant the example shows turns red.

### 1.4 Row 11 — a new Article 14: the target is read, the proof is written, the context is related

| # | date | article | change | corpora made non-compliant |
|---|---|---|---|---|
| 11 | 2026-10-?? | 14 (new); Definitions (Boundary, Dependency graph, BASE; new Context, Cutoff); 1 (violation); 3(a); 8; 12(a)3; rows 3(iii), 4(i)–(ii) | Maintainer's thesis, 2026-10-03. **Article 14.** (i) The **target** is read, never written. It is shown whole as its statement of record, every constant an index token; which of the rows it references enter the example is the cutoff's choice [D3]. (ii) The **proof** is written. Its **write-set** is every constant its denoting spans name, as the elaborator resolved them, field suffixes included. The write-set minus `A` is in BASE. (iii) The **context** is every other row of the example, each shown as its view [D8: context rows go into BASE slots up to K; the rest are cut and counted]. The cutoff is a function of the target and BASE only, applied alike to gold and distractor rows, never of the gold proof. (iv) **Depth** is defined on the stored graph, by kernel type references and row 12's edges, never by source names. **The violation** (Article 1) becomes: a constant's name in any stream a view encodes, other than a declared ambient constant's own token [D7]; or a constant the gold proof writes that is in neither BASE nor `A`. An index whose row the example does not show is not a violation; it is counted (Article 7: `out_of_context_indices`). **Article 8**: the evaluator poses the same cutoff and index policy, and admits a proof iff its write-set is in BASE ∪ `A`. Supersedes row 3(iii) (the target's vocabulary as mandatory BASE) and row 4(i)–(ii) for the target statement; row 4(i) stands for the proof | none newly at database level. The dev view's GOLD is a superset of the write-set and stays compliant; `depth1_in_base_frac` is re-read on the write-set |

**Edits.**
- C:114-119, *Boundary*, splits in two:
  - the **write-set** of a target: what its gold proof writes (row 4(i), now for the proof only);
  - the **read-set**: its statement's kernel references.
  The sentence "the model needs those constants to WRITE the target" is deleted, because the target
  is read.
- New entries:
  - **Context**: the rows of an example other than the target;
  - **Cutoff**: the view's rule choosing them from the target and BASE.
- C:123-126, *Dependency graph*: depth k by kernel type references (and row 12's edges).
- C:156, Article 1: the violation as above.
- C:220-225, Article 3(a): "BASE carries the write-set minus `A`." The statement's vocabulary is
  read, so it leaves the mandatory set.
- C:393-394, Article 12(a)3: "Its BASE MUST contain the proof's write-set minus `A`; the target's
  read-set enters by the cutoff."
- C:335-337, Article 8: add the cutoff and the index policy to "one boundary, one `A`".

**Tests and refusals.**
- planned `test_article14_base_carries_the_write_set`, re-derived by the audit from the database's
  occurrence records, not from the builder;
- planned `test_article14_cutoff_ignores_the_gold_proof`;
- **NC-19**: one written constant dropped from BASE turns red;
- **NC-20**: a cutoff fed the gold proof turns red;
- refusal reason `write_set_not_in_base`; context rows the budget cuts are counted (`context_cut`),
  never refused [D8].

**Measured** [TR §6.2]: the write-set is 2 rows at the median (p99 34); with the statement's
read-set it is 20 (p99 90), and 4.2% of examples exceed 64.

### 1.5 Row 12 — concepts are shown as statements, and the sufficiency claim says what is checked

| # | date | article | change | corpora made non-compliant |
|---|---|---|---|---|
| 12 | 2026-10-?? | 3(a)1; 12(a)1; 13(a)1 ("type or body"); row 7(i) ("value or field list"); premise rule v1 | Maintainer's thesis, 2026-10-03, and TR §4 C1–C3. (i) The context shows concepts as **statements, never as bodies**: a definition by its **defining equations** (`f.eq_<n>`, else `f.eq_def`), each a kernel-typed row of its own; a structure, class or inductive by its **constructors' and projections' types**; an instance by its type, which is a relation [D5]. (ii) **A row's content is a function of the constant alone**: a definition shows its equations wherever it is shown, gold or distractor [D4]. (iii) The database records per row **`unfolds`**: the definitions whose equation lemmas the proof term uses, read before premise rule v1 dissolves them. It also states that definitional unfolding (`rfl`, `decide`, `show`, `change`, `dsimp`) leaves no trace. (iv) Article 3(a)1 says **only what is checked**: theorem premises in the top-level proof term are axiomatised; definitions, instances and the premises inside auxiliaries stay real; 4 rows need a premise's body. Extending the check (auxiliaries substituted; definitions opaque except those whose equations the example carries) is planned, not claimed. Supersedes Article 3(a)1's "transparent slot, which carries its body", Article 12(a)1's body clause, row 7(i)'s values and field lists as text, and plan B-2/B-5's value renders as text. A-9 is reshaped, not dropped | v5d-mathlibonly and B-7: equation lemmas exist only where Lean realised them; `value` exists for target modules only; `eq_N` is dissolved; a projection's structure is no edge. The dev view: definitions shown by signature only. FORMAT.md:133-135 must be narrowed |

**Edits.**
- C:232-235, Article 3(a)1: "The kernel term is re-accepted with every theorem-premise of its
  top-level proof term replaced by an axiom of its type. A row the swap refuses is re-checked with
  each single premise left real in turn, and the first that suffices is recorded (`transparent`); if
  none does, with every premise real, and then all are recorded; a row nothing rescues is refused.
  Definitions and instances stay real, so the check proves
  that the premises' statements suffice, not that the bodies are unused."
- C:386-388, Article 12(a)1: the one sentence given under row 9, which carries this row's clause
  (defining equations, constructors and projections as rows of their own).
- C:426-427, Article 13(a)1: "a slot's type or body" becomes "a row's type or equations".
- Premise rule v1: an equation lemma is not dissolved when it is recorded in `unfolds`.

**Tests.**
- planned `test_database_records_the_definitions_a_proof_unfolds`, from the proof DAG's
  equation-lemma constants;
- planned `test_view_slot_content_is_a_function_of_the_constant`;
- planned `test_article3_sufficiency_claim_matches_what_is_checked`;
- **NC-21**: equations shown on gold rows only push the surface-probe AUC over its bound.

**Measured** [TR §1, §4 C1–C2]:
- at least 15.1% of served proofs look inside a definition, and 3.6% through equation lemmas;
- 50.6% of the equation lemmas used exceed 80 tokens;
- among the statement references whose type shape another constant shares, a definition's body
  separates 67% of those whose body the release stores, and data constructors' types separate 72% of
  the class references and 84% of the inductive ones that have a `constructor`-role constructor; the
  additive/multiplicative mirror stays merged. Over ALL type-collapsed references that is 55.4%
  separated, 22.0% merged and 22.6% unmeasured for classes, 51.1% / 9.4% / 39.5% for inductives, and
  59.3% / 28.7% / 12.0% for definitions (no stored body). Unmeasured: the constructors of Prop-valued
  classes and inductives (`Fact.mk`, `And.intro`) are filed under role `premise`, which M3 did not read.

---

## Part 2 · `[S43d]`: what each key would become

No bound moves here. Each "re-read" is a dated `gates.toml` row the maintainer takes, with the
measurement it follows disclosed.

| key | today | under rows 9–12 |
|---|---|---|
| `db_render_fail_frac_max` = 0.005 | no accepted render at any rung of the ladder | superseded. There is no ladder, and the record (the term) always exists. The L0 read-back rate (82.0%; 80.1% under D10's identity) becomes report-only |
| `db_row_check_refused_frac_max` = 0.01 | `theorem _ <canonical stmt> := …` | re-read: the row check against the kernel type (row 9 (iv)) |
| `depth1_in_base_frac` = 1.0 | from print and proof spans | re-read on the write-set (row 11 (ii)) |
| `gold_render_oracle_frac` = 1.0 | decodes the print target; accepts `defeq_inst` | re-read: decodes the target's view; identity only |
| `reference_token_violations_max`, `pointer_without_reference_max` | over print spans and `⟨c⟩` | re-read over index tokens: the term's constant nodes and the proof's spans |
| `gold_slot_universe_equal_frac` | slot = `sig` print | re-read: a row's content is a function of the constant (row 12 (ii)) |
| `surface_probe_auc_max` = 0.55 | four print-feature probes | re-read over views; add a probe for "the slot carries equations" |
| `unassemblable_rows_max` (K ≤ 64) | gold must fit K | re-read with the cutoff's K; 4.2% of W ∪ R1 exceed 64 |
| `tokenizer_fit_certified`, `unk_rows_max` | — | rule unchanged; the stream changes, so the tokenizer is refit |
| `train_exact_alpha_dups_max`, `cross_split_exact_twins_max`, `frozen_eval_population_leak_max` | keyed on statement text and span constants | re-keyed on the `alpha` digests |
| `novel_premises_lexicographic_p_min` | rank test | unchanged; A-15 is a separate ruling |
| `view_comment_rows_max`, `db_noncanonical_locals_max`, `db_comment_chars_max` | — | unchanged; they apply to proofs and the print column |
| `collapsed_concepts_per_row` (report-only) | identical slot texts | becomes the measure of TR §4 C1, over views |

## Part 3 · Open rulings, with the default each row assumes

| # | decision | default | the rows whose text it changes |
|---|---|---|---|
| D1 | index-token stability | per-load pool, H ≥ 400 | 10 |
| D2 | notation | syntax, with the identity it carries disclosed (39.1% of the constant spans in L0 prints that read back are notation) | 10 |
| D3 | the target's implicit constants | the cutoff decides; out-of-context indices counted | 11 |
| D4 | equations and the gold tell | every shown definition carries its equations | 12 |
| D5 | instance bodies, `decide`, rfl-only rows | instances as relations; rfl/decide rows bucketed `definitional` | 12 |
| D6 | labels, named arguments, case tags, options | a declared label vocabulary kept as text; named arguments answered separately | 10 |
| D7 | a declared named core | must be ruled (2026-10-04: to be settled by three pre-registered pilot arms: none, Lean core, top-100) | 10, 11 |
| D8 | where context rows go | BASE slots up to K; the rest cut and counted | 11 |
| D9 | target encoding | hybrid: the L0 print where its verdict meets D10, else the term (measured on targets only) | 9, 10 |
| D10 | what identity accepts | `exact` and `alpha`, universe names canonicalised | 9 |
| D11 | when the `[S43d]` re-readings are dated | with row 9 | Part 2 |
| D12 | B-7's order | one rebuild carrying rows 9, 10 and 12's builder work (2026-10-04: run 6 died in node1's power loss of 2026-10-03 16:59 UTC; run 7 resumes B-7 as built, its elab and export keys unchanged, which is A-16's first option; the one rebuild follows it) | — |
| D13 | when the opaque-definition check is built | after B-7 | 12 (iv) |

## Part 4 · How the nameless-types study and the tokenizer proposal map

| proposal | under rows 8–12 |
|---|---|
| NT [A1] handles | subsumed: a slot's index token is its handle (row 10). The conflict with row 4(ii) ends, because row 11 makes the target's constants index tokens too |
| NT [A2] `⟨c⟩` | superseded for every constant the example shows (row 10). An out-of-context index replaces it, counted (row 11); `⟨c⟩` remains a control arm |
| NT [A3] full telescopes | satisfied by the kernel term (row 9) |
| NT [A4] canonical locals | unchanged (Article 4); the record is compared modulo binder names (row 9) |
| NT "keep the source rendering" (NT:453-459) | kept where it is exact: D9's hybrid serves the L0 print when its verdict meets D10 |
| TOK Q2 field suffixes | ruling A2 (row 8): a resolved suffix is written, so it is in the write-set (row 11) |
| TOK Q3/Q4/Q10 labels, callee-bound names, other identifiers | D6 |
| TOK Q5 [A1]–[A4] | as above |
| TOK Q6 declared ambient list | D7 |
| TOK Q7 `⟨self⟩` | the target is a row of its own example, so a recursive proof writes the target's own index |
| TOK Q13 premises with no statement record | resolved by row 9: every constant has its kernel type |
| TOK Q14 and gate 3 (`spelled_constants` = 0 in target, proof and slot types) | row 10's test |
