# corpus_v5d: amendment row 7 and the `[S43d]` pre-registration — DRAFT FOR THE MAINTAINER

**2026-09-29 · node1 · the text below is the exact text proposed. Nothing in it is in force.**
- Row 7 enters `doc/corpus-constitution.md` only in the same commit as the tests that enforce it
  (§Standing).
- `[S43d]` enters `config/gates.toml` as the first commit of `corpus/v5d-view`, and that commit IS
  the pre-registration. Its window is open because no v5d database exists: scmd-bench's text layer
  is not built yet.

This draft is committed so its wording has a timestamp before any v5d machinery measures anything.
- The phase B-0 probes (the delaborator round trip, elaboration cost) run after this commit.
- A bound moved after a probe is disclosed as moved after a measurement.

Context: `doc/corpus-review-2026-09-28.md` (why v5c fails), amendment rows 5–6 (Article 13), and the
maintainer's rulings of 2026-09-29:
- the corpus is **tokenizer-agnostic**; "the choice of a tokenizer is a downstream task";
- statements are rendered from kernel terms, and proofs come from re-elaborated info trees;
- the pin is v4.33.1, the same sources as v5c;
- Article 4 is in v5d.

---

## Part 1 · Amendment row 7: the corpus is a tokenizer-agnostic database

### 1.1 The row, as it would enter §Amendments

| # | date | article | change | corpora made non-compliant |
|---|---|---|---|---|
| 7 | 2026-09-?? | Definitions; 1(a); 2(a)2; 5; 9; 12(a)3; 13(a); the enforcement map; the bundle format; the negative controls | Maintainer, 2026-09-29: *"the choice of a tokenizer is a downstream task."* (i) **The corpus is a database**, a scmdb release pinned by `database_id`. Every statement, proof, and constant type, value or field list it stores is text in which each constant occurrence is exactly one **reference span**, mapped to one declaration id, with a kind. The kernel terms are stored beside the text. It stores no token ids and no geometry. (ii) **A training set is a view.** A committed **view spec** names the `database_id`, the tokenizer and its fit certificate, the geometry (Lt, Ly, Lp, the K choices, k_max), how each reference kind is written as a token, the filters, the split spec and the distractor policy. (iii) **Article 1 holds at two levels.** In the database, one occurrence is one reference span. In a view, one reference span is one token. Article 2(a)2's one-token rule and 13(a)2's fit certificate move to the view, and a tokenizer without the certificate refuses the view build. (iv) **Identity.** `database_id` folds sources, pins, boundary, declared `A` and the renderer. `view_id` folds `database_id`, the tokenizer, the geometry, the view spec, the split spec and a digest of the view code. A view refuses every database but its pinned one, and a run refuses a shard whose `view_id` differs from its config's. (v) **Compliance subjects.** Corpus-level Articles read a database bundle, which carries no tokenizer key. View-level Articles read a view bundle. Legacy shard bundles keep measuring every corpus built before this row. (vi) **Ownership.** The database (text, reference spans, kernel terms, graph) is scmd-bench's; LeanDLLM builds views. This supersedes the 2026-09-25 split (`corpus/v5c-premise-boundary:doc/corpus-v5-releases.md:356-361`, kept verbatim) | none newly: v2, v3, v5b and v5c have no database, keep their verdicts, and are measured as legacy shards. Every committed tokenizer stays non-compliant as a view's tokenizer, as row 5 already says |

### 1.2 The Article edits, exactly

**Definitions.**
- *Reference* keeps its meaning (a token) and is renamed **reference token**. Its list grows:
  - a slot pointer `V + j`;
  - a local index;
  - a **handle** (a per-row slot name inside a slot's type);
  - the **anonymous constant** `⟨c⟩`;
  - a declared ambient constant's own token.
- New entries:
  - **Reference span.** A span of stored text, in code points, mapped to one declaration id (or to
    one local), with a kind:
    - `term`, `field_notation`, `leading_dot`, `alias` — these denote a constant;
    - `label`, `pattern`, `named_arg`, `notation`, `tactic_arg` — these do not.
  - **Database.** A scmdb release: one row per declaration, text with reference spans, kernel terms,
    and the graph (Article 12). It is identified by `database_id`.
  - **View** and **view spec.** A training set, and the committed file that names everything a view
    decides. A view is identified by `view_id`.
- *Corpus spec* becomes the database spec, which is the scmd-bench corpus TOML plus its renderer
  options.

**Article 1(a).** A new second paragraph:
> Article 1 holds at two levels. In a **database**, every constant occurrence in stored text is
> exactly one reference span, and no constant is spelled outside one. In a **view**, every reference
> span that denotes a constant is exactly one reference token of a kind the view spec declares. A
> non-denoting span is syntax and stays text.

The violation clause ("a constant in neither BASE nor `A`") is unchanged. So is the rule that target
constants are pointers (row 4(ii)).

**Article 2(a)2.** "Each declared constant is one vocabulary token" becomes: "each declared
constant is one token in every view built from the corpus". The planned test becomes a view test.

**Article 5(a).** "The tokenizer, the geometry …" moves from the corpus spec to the **view spec**.
- The database spec and the view spec are separate committed files. Neither may be host
  configuration.
- A view build refuses a database whose `database_id` differs from its spec's. A run refuses a
  shard whose `view_id` differs from its config's.

**Article 9.** A new sentence: "In a database, rows are keyed by declaration id. In a view, rows are
positional, and `prov` is the target's declaration id."

**Article 12(a)3.** A new sentence: "A view spec records its `database_id`, tokenizer and fit
certificate, geometry, reference-token policy per span kind, filters, split spec and distractor
policy (row 7)."

**Article 13(a).**
- 1 covers the text a database stores and every stream a view encodes. In a database, comments are
  blanked at re-elaboration, as `strip_comments` does: columns kept.
- 2 and (d) are view-level: the tokenizer certificate belongs to the view's tokenizer.

**Enforcement map.** Articles 1, 2, 5 and 13 get a corpus row and a view row. The new rows read "live
over the fixture; no v5d database exists yet", the same honesty as Article 3's term half today.

**Negative controls.** New rows NC-11 to NC-15; each must turn its Article red:

| id | mutation | Article |
|---|---|---|
| NC-11 | one reference span deleted, the text unchanged | 1, database |
| NC-12 | spans that overlap, fall out of range, or name an unknown id | 1, database |
| NC-13 | the view writes a BASE reference as name text | 1, view |
| NC-14 | a view built against a different database (the builder refuses) | 5 |
| NC-15 | gold assembled by name on the duplicate-name fixture | 9 |

### 1.3 The code and tests that ship with it (one commit)

- **`scmd/data/compliance.py`.**
  - `Ref(start, end, const_id, kind, flags)`.
  - `RowView` gains reference-span fields, where `None` means unread, and `database_id`.
  - `reference_violations`: overlapping, out-of-range, empty or unknown-id spans.
  - `unreferenced_constants`: sentinels every span, then runs the existing resolver.
  - `view_token_violations`.
- **`tools/corpus/compliance_bundle.py`.**
  - A bundle `kind` of `shard`, `view` or `database`.
  - Refusals: a database bundle with a tokenizer key; a view or shard bundle without one; a
    database bundle without `database_id` or spans.
- **`tests/compliance/test_database.py`** (new). It fails rather than skips without a subject. It
  first runs over a hand-built fixture, `tests/fixtures/compliance_database_bundle_mini.json`, and
  over the real database once scmd-bench releases the 145-module subset in the new format.
- **`tests/compliance/test_constitution.py`** becomes kind-aware. The legacy verdicts are unchanged.
- **`tests/unit/`**: each new check is shown firing on a mutated view and quiet on a clean one.

### 1.4 How the nameless-types study maps (`c11a308`, another session's; not edited)

| proposal | after row 7 |
|---|---|
| [A1] handles | a view choice, representable. Handles inside the TARGET still conflict with row 4(ii) and would need their own ruling |
| [A2] `⟨c⟩` | a view choice, representable. Adopting it as Article 1's rule for depth-2 constants inside slot types is a ruling row 7 does not take |
| [A3] faithful telescopes | satisfied by term rendering: the delaborated type carries every binder |
| [A4] canonical locals | database work: scmd-bench's re-elaboration pass (plan B-4), verified by re-elaborating the renamed row |

---

## Part 2 · `[S43d]`: the corpus_v5d freeze, pre-registered

Two populations are gated:
- **the database**, scmd-bench's scmdb/4 release;
- **the first training view** built from it.

Every row is chosen so it cannot be green by construction. Its instrument is a code path the builder
does not use, or Lean itself.

```toml
[S43d]
module = "M2"
title = "corpus_v5d — a tokenizer-agnostic declaration database, and the first view of it"
required_tiers = ["unit", "cpu", "lean", "measure"]
required_measurements = [
  # the database (scmd-bench scmdb/4; read through the vendored reader)
  "v5d.database_id", "v5d.db_verify_ok", "v5d.db_render_fail_frac", "v5d.db_elab_failed_frac",
  "v5d.db_elab_mismatch", "v5d.db_strip_fail_frac", "v5d.db_row_check_refused_frac",
  "v5d.db_ilean_agreement_frac", "v5d.db_env_type_agreement_frac", "v5d.db_comment_chars",
  "v5d.db_text_provenance_occurrences", "v5d.db_noncanonical_locals",
  # the view
  "v5d.view_id", "v5d.accounting_identity", "v5d.depth1_in_base_frac",
  "v5d.gold_render_oracle_frac", "v5d.reference_token_violations",
  "v5d.pointer_without_reference", "v5d.view_comment_rows", "v5d.tokenizer_fit_certified",
  "v5d.unk_rows", "v5d.unassemblable_rows", "v5d.train_exact_alpha_dups",
  "v5d.cross_split_exact_twins", "v5d.frozen_eval_population_leak",
  "v5d.gold_slot_universe_equal_frac", "v5d.surface_probe_auc_max",
  "v5d.novel_premises_lexicographic_p",
  # report-only
  "v5d.train_structural_dups", "v5d.role_composition", "v5d.machine_generated_proof_token_frac",
  "v5d.collapsed_concepts_per_row", "v5d.theorem_shim_share"]
do_not_proceed_if = """
The database does not verify, or its release is not the one this block pins. Or any fidelity row
misses 1.0: .ilean agreement, environment-type agreement, the depth-1 recomputation, or the gold
oracle on the pinned 1,000. Each is a statement that the database or the view is not what the
source is. Or a comment character survives anywhere, or a text-provenance occurrence exists. Those
two are the defects v5d exists to remove (review reasons 1 and 2; the 60,675 text-fallback
pointers). Or the report's first paragraph omits the machine-generated share of proof tokens
(review action A10).
"""
[S43d.thresholds]
# ── THE DATABASE. Refusal bounds proposed before the B-0 probes; a bound moved after a probe is
#    disclosed as moved after a measurement.
db_verify_ok = true                    # every scmdb/4 check, re-derived by the reader alone
db_render_fail_frac_max = 0.005        # targets with no accepted render at L0..L2
db_elab_failed_frac_max = 0.001        # modules that do not re-elaborate (after one retry alone)
db_elab_mismatch_max = 0               # a re-elaborated constant whose TYPE differs from its olean
db_strip_fail_frac_max = 0.001         # proofs whose comment-blanked text no longer elaborates
# The row check elaborates `theorem _ <canonical stmt> := <canonical blanked proof>` per target
# (plan B-4). A refusal is a row the renamed, rendered, stripped text cannot state. The bound is a
# RULE, not a fit: above it the build stops and the refusals are classified before any release.
db_row_check_refused_frac_max = 0.01
db_ilean_agreement_frac = 1.0          # recomputed .ilean == the workspace's, per module
db_env_type_agreement_frac = 1.0
db_comment_chars_max = 0               # Article 13, in every render and every blanked proof
db_text_provenance_occurrences_max = 0 # no reference span comes from text matching
db_noncanonical_locals_max = 0         # Article 4
# ── THE VIEW
depth1_in_base_frac = 1.0              # recomputed from database spans by view/audit.py, not the builder
gold_render_oracle_frac = 1.0          # Lean tier: decoded gold vs decoded target at the pin, pinned 1,000
reference_token_violations_max = 0     # one span = one token of a declared kind
pointer_without_reference_max = 0      # a pointer exists only where a span does (no text fallback)
view_comment_rows_max = 0
tokenizer_fit_certified = true         # the view's tokenizer card carries fit_text (Article 13(a)2)
unk_rows_max = 0
unassemblable_rows_max = 0             # every |gold| <= max(k_choices); v5c had 8,661 that could not be
train_exact_alpha_dups_max = 0         # alpha-equal (statement, proof) pairs within training
cross_split_exact_twins_max = 0        # v5c: 35.3% of `file` held-out had an exact twin in training
frozen_eval_population_leak_max = 0    # joined by module-qualified key; renames included
gold_slot_universe_equal_frac = 1.0    # gold and distractor slots come from one renderer
# Surface separability: for each pre-registered probe (the review's bank regex, "rest begins
# ` : `", slot length, count of reference tokens), AUC of gold vs distractor slots at the curriculum
# endpoint, seed 0, 20,000 rows. v5c's bank regex reached P(gold | match) = 0.965.
surface_probe_auc_max = 0.55
# `novel_premises` is a seeded draw on a rarity signal with a seeded-hash tie-break. The rule is
# checked, not assumed: a rank test that the held-out names are not a lexicographic slice (v5c and
# corpus_v2 held out A–E).
novel_premises_lexicographic_p_min = 0.01
# ── REPORT-ONLY, and each says why
train_structural_dups_report_only = true        # a bound needs a ruling on templated families
role_composition_report_only = true
machine_generated_proof_token_frac_report_only = true   # A10: disclosed, never gated
collapsed_concepts_per_row_report_only = true
theorem_shim_share_report_only = true            # bounded by the A3 ruling when it is taken
```

### 2.1 What the block does not claim

- No v5d database exists, and no view exists.
- Nothing here says the corpus trains a better model. The corpus_v5c review claims only that v5c is
  not what its gates said it was.
- The report-only rows are not bounds. A bound on templated families or the shim share needs a
  ruling (A3), and would be added as a dated change.

### 2.2 Rulings still open. None blocks the build, and each blocks the freeze

| | ruling | the default the draft assumes |
|---|---|---|
| A2 | field notation (`h.symm`): Article 1(a) against the first-piece rule | the database stores it either way; the first view keeps it as text and discloses it as Article 1's residual |
| A3 | the theorem shims (29,017 v5c rows, one template) | rendered, not elaborated; the first view drops them, itemised |
| A4 | the split rule | a seeded rarity draw; FLT families whole; α-classes never straddle |
| Lp | a gold slot longer than Lp | refused, never truncated (21,687 v5c premises lost their conclusion at Lp) |
| [A1]/[A2] | handles in the target; `⟨c⟩` as the depth-2 rule | handles only inside slot types; `⟨c⟩` a declared view choice |
