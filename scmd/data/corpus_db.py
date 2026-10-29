"""THE CORPUS DATABASE'S DOCUMENTATION — one definition, written INTO the database and rendered to
`doc/corpus-database.md` from the same data.

`tools/corpus/shard_metrics.py --export sqlite` writes `atlas.sqlite` beside a shard: one table,
`rows`, one row per shard example, 111 columns. Until this module existed the only description of
those columns was scattered across `scmd/data/atlas.py`'s comments and `shard_metrics.py`'s
docstrings, and the file itself said nothing — a `SELECT` returned integer codes with no way to
learn what they meant from inside SQLite.

Everything a reader needs now ships IN the file, as tables prefixed `_`:

    _readme     the conventions, in prose, one paragraph per row
    _columns    every column of `rows`: group, type, unit, what it measures, what -1 means
    _codes      every integer code that is not a dictionary index (role, subject_kind, splits, …)
    _lookup     every dictionary: (column, code, value) for library/module/theory/topic/…
    _groups     the column groups, in reading order
    _meta       this database's provenance (corpus_id, records sha, geometry, join witness, …)
    _examples   worked queries, each one run by the test suite
    rows_labeled  a VIEW: `rows` with every coded column decoded to text

TWO COPIES OF A RULE ARE TWO RULES. The code tables are not re-typed here — `role`, `subject_kind`
and `charge_basis` are read from `scmd.data.atlas`, which is what computes them. And
`tests/unit/test_corpus_db.py` fails if a column the export writes has no entry here, if an entry
names a column the export does not write, or if the committed markdown differs from `markdown()`.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Final, Mapping

from scmd.data.atlas import CHARGE_BASIS, COLUMNS, METRICS_U16_COLUMNS, ROLES, SUBJECT_KIND

#: Bumped whenever a documented meaning changes. Written into `_meta`.
DOC_VERSION: Final[int] = 1


@dataclass(frozen=True)
class Col:
    group: str
    unit: str
    doc: str
    #: What `-1` means in this column, or "" if the column never carries it.
    missing: str = ""


# ── the -1 blocks, stated once and referenced by every column in the block ──────────────────────
_NO_DEPS = ("no `deps.jsonl` record for this declaration (on corpus_v5b: 24,659 rows, essentially "
            "the `instance` declarations) — NOT an empty BASE")
_NO_SPANS = ("no tactic spans to read a charge from — a term-mode proof (`charge_basis = 0`; "
             "164,651 rows on corpus_v5b)")
_NO_ALIGN = "the premise-occurrence alignment refused this row (never happens on corpus_v5b)"

GROUPS: Final[tuple[tuple[str, str], ...]] = (
    ("identity", "Which example this is, and how it was joined to its declaration."),
    ("origin", "Where the declaration comes from: library, module, theory, subject, role."),
    ("shard", "Budgets read from the shard itself, in TOKENS of the shard's tokenizer. These are "
              "what a geometry decision (lt/ly/lp/k_max) selects on."),
    ("statement", "The target statement, read from its pretty-printed type (`pp_type`) — "
                  "characters, atoms, bracket structure, the binder telescope."),
    ("proof", "The gold proof, from its source text and the extractor's tactic spans."),
    ("base", "The premise set (BASE) as the source-level dependency resolution produced it, and "
             "the cited premises' own sizes and locality."),
    ("sufficiency", "What the gold proof CHARGES (the elaborator's used constants) against what "
                    "BASE offers — the per-row proxy for 'is the gold proof solvable from BASE'."),
    ("splits", "Which side of each held-out split the row is on."),
    ("decoded", "Text copies of dictionary-coded columns, for reading without a join."),
)

C = Col
COLUMN_DOCS: Final[dict[str, Col]] = {
    # ── identity ──
    "row": C("identity", "index", "Shard row index, 0-based, in `decls.txt` order. PRIMARY KEY. The "
             "same integer indexes `metrics.u16`, `atlas.npz` and every shard array."),
    "decl": C("identity", "text", "The declaration's full Lean name. NOT unique: a name declared in "
              "several places appears once per row (see `row_dup_rank`, `n_rows_same_name`)."),
    "atlas_row": C("identity", "index", "Row of the per-declaration atlas this example was joined "
                   "to (the atlas indexes every declaration of `records.jsonl`, not only examples).",
                   "the row could not be joined (0 rows on corpus_v5b)"),
    "join_mode": C("identity", "code", "How the row was joined to its declaration; see `_codes`. "
                   "`0` (exact, through the shard's own `prov` ordinal) on every corpus_v5b row.",
                   "unjoined"),
    "row_dup_rank": C("identity", "count", "Among rows carrying the same `decl` name, this row's "
                      "position (0 = first). Non-zero only on the duplicate-name stratum."),
    "n_rows_same_name": C("identity", "count", "How many rows carry this `decl` name (1 = unique)."),
    "char_start": C("identity", "bytes", "Byte offset of the declaration in its source file — the "
                    "ordering key a per-module census needs."),
    # ── origin ──
    "library": C("origin", "dict", "Source library: `flt_definitions`, `flt_p2m`, `flt_theorems`, "
                 "`mathlib`. Decode with `_lookup` or read `library_s`."),
    "module": C("origin", "dict", "The Lean module the declaration lives in (`module_s`)."),
    "keyword": C("origin", "dict", "The declaring keyword as written: `theorem`, `lemma`, "
                 "`instance`, … (`keyword_s`)."),
    "theory": C("origin", "dict", "The module's first segment below its library root "
                "(`Mathlib.Analysis.X` -> `Analysis`). Right for mathlib; for FLT solution files it "
                "is `Sol` for almost everything — use `subject` there (`theory_s`)."),
    "topic": C("origin", "dict", "One level finer than `theory` (`Analysis.Calculus`) (`topic_s`)."),
    "subject": C("origin", "dict", "The finest subject axis the module path asserts: the FLT area "
                 "of a solution/shim file, the OBJECT of a definition file, mathlib's top level. "
                 "Values of different `subject_kind` are not commensurable (`subject_s`)."),
    "subject_kind": C("origin", "code", "Which rule produced `subject`; see `_codes`."),
    "solution_key": C("origin", "dict", "The FLT PROBLEM a row belongs to: the stem shared by a "
                      "solution file, its shim and every local helper inside it. Empty string for "
                      "mathlib. The unit a leakage-safe split needs (`solution_key_s`)."),
    "role": C("origin", "code", "Structural role of the declaration; see `_codes`."),
    "is_standalone": C("origin", "bool", "1 = a top-level result: `role != 2` (not a helper inside "
                       "a solution file) and not private. NOT the same as having no premises."),
    "is_private": C("origin", "bool", "Declared `private` (file-local; no other module can cite it)."),
    "is_thm": C("origin", "bool", "The extractor classed the declaration as a theorem (1 on every "
                "corpus_v5b row: examples are theorems, lemmas and Prop-valued instances)."),
    "file_ok": C("origin", "bool", "The extractor's verdict on the whole FILE the declaration came "
                 "from (1 = elaborated cleanly)."),
    "n_file_problems": C("origin", "count", "Problems the extractor recorded for that file."),
    "n_opens": C("origin", "count", "`open` directives in scope at the declaration — every "
                 "unqualified name in its statement resolves through them."),
    # ── shard budgets (metrics.u16; clamped at 65535, which no corpus_v5b value reaches) ──
    "target_len": C("shard", "tokens", "Tokens in the TARGET statement as the shard encodes it — "
                    "the `lt` budget."),
    "proof_len": C("shard", "tokens", "Tokens in the gold proof as the shard encodes it — the `ly` "
                   "budget."),
    "n_premises": C("shard", "count", "BASE slots the row carries: its gold premises (the `k_max` "
                    "budget). Distractors are drawn per epoch and are NOT counted here."),
    "max_premise_len": C("shard", "tokens", "Longest slot REST in tokens, AFTER the build's own "
                         "truncation to `lp - name_lp` (248 on corpus_v5b) — so it answers 'would a "
                         "narrower lp truncate this row', never 'how long was the premise'."),
    "sum_premise_len": C("shard", "tokens", "All slot RESTs summed — what packing the BASE would cost."),
    "n_spans": C("shard", "count", "Tactic spans the shard row carries (0 = none, e.g. term mode)."),
    "n_prem_uses": C("shard", "count", "Premise citations in the proof WITH REPETITION: every proof "
                     "token that is a pointer into BASE."),
    "n_prem_uses_distinct": C("shard", "count", "DISTINCT BASE slots the proof points at — the slots "
                              "the proof actually supervises."),
    "n_gold_unpointed": C("shard", "count", "Gold slots the proof never points at: "
                          "`n_premises - n_prem_uses_distinct`."),
    # ── statement (pretty-printed type) ──
    "stmt_chars": C("statement", "chars", "Characters of the TARGET as the shard encodes it (source "
                    "text). `type_chars` measures the pretty-printed type instead; the two are "
                    "different surfaces.", "no statement source (1 row on corpus_v5b)"),
    "type_chars": C("statement", "chars", "Characters of the pretty-printed type."),
    "type_lines": C("statement", "count", "Lines of the pretty-printed type."),
    "type_atoms": C("statement", "count", "Lexer atoms (identifiers, symbols, literals) in the type."),
    "type_distinct_atoms": C("statement", "count", "Distinct atoms in the type."),
    "type_depth": C("statement", "count", "Maximum bracket nesting depth of the type."),
    "type_nodes": C("statement", "count", "Subterms as written: bracket groups plus the maximal "
                    "token runs between them."),
    "type_dag_nodes": C("statement", "count", "Distinct subterms (equal normalised text counted "
                        "once). `1 - type_dag_nodes/type_nodes` is the type's repeated structure — "
                        "a LOWER bound on sharing in the real term."),
    "type_truncated": C("statement", "bool", "The type exceeded the 20,000-character scan cap and the "
                        "structural columns describe its prefix."),
    "n_binder_explicit": C("statement", "count", "Explicit `( )` binders in the leading telescope."),
    "n_binder_implicit": C("statement", "count", "Implicit `{ }` binders."),
    "n_binder_instance": C("statement", "count", "Instance `[ ]` binders."),
    "n_binder_strict_implicit": C("statement", "count", "Strict-implicit `⦃ ⦄` binders."),
    "n_arrows": C("statement", "count", "Anonymous hypotheses `P → …` at top level (named arrow "
                  "binders are counted as binders instead)."),
    "concl_chars": C("statement", "chars", "Characters of the conclusion after the telescope."),
    "concl_depth": C("statement", "count", "Bracket depth of the conclusion."),
    # ── proof ──
    "proof_chars": C("proof", "chars", "Characters of the gold proof source."),
    "prem_occ_chars": C("proof", "chars", "Characters the proof spends on premise CITATIONS "
                        "(the source-level occurrences of BASE names).", _NO_ALIGN),
    "proof_chars_skeleton": C("proof", "chars", "`proof_chars - prem_occ_chars`: the proof's size "
                              "with every premise citation counted as 0 characters — invariant to "
                              "how long the cited names happen to be.", _NO_ALIGN),
    "n_prem_occ_src": C("proof", "count", "Premise occurrences found in the proof SOURCE. Differs "
                        "from `n_prem_uses` (the shard's pointers) by what the build canonicalises "
                        "and drops.", _NO_ALIGN),
    "n_prem_occ_non_term": C("proof", "count", "Occurrences that matched a premise name but are not "
                             "term references (case labels, `name :=` bindings) — never rewritten.",
                             _NO_ALIGN),
    "proof_lines": C("proof", "count", "Lines of the proof."),
    "proof_atoms": C("proof", "count", "Lexer atoms in the proof (comments stripped)."),
    "proof_max_indent": C("proof", "count", "Deepest indentation, in spaces."),
    "has_tactic_proof": C("proof", "bool", "The proof is a `by` block (the extractor's flag)."),
    "is_term_mode": C("proof", "bool", "The proof is a term, not a `by` block."),
    "is_degenerate": C("proof", "bool", "The build's own degenerate-proof screen fires (the same "
                       "function the build drops rows with, so the two agree by construction)."),
    "has_sorry": C("proof", "bool", "The proof text contains `sorry`, `admit` or `stop` as a whole "
                   "token (a textual check; `shard.emitted_sorry_count` is the gated one)."),
    "has_native_decide": C("proof", "bool", "The proof uses `native_decide` (trusted compilation, "
                           "not kernel checking)."),
    "n_tactics": C("proof", "count", "Tactic spans the extractor recorded."),
    "tactic_max_depth": C("proof", "count", "Deepest tactic nesting."),
    "n_tactic_kinds": C("proof", "count", "Distinct tactic kinds used."),
    "n_tac_have": C("proof", "count", "Tactics of family `have` (have, suffices, obtain, set, let)."),
    "n_tac_rw": C("proof", "count", "Family `rw` (rw, rewrite, simp_rw, erw, subst, conv)."),
    "n_tac_simp": C("proof", "count", "Family `simp` (simp, simpa, norm_num, push_cast, norm_cast, "
                    "field_simp, ring_nf)."),
    "n_tac_auto": C("proof", "count", "Family `auto` (aesop, decide, omega, linarith, nlinarith, "
                    "positivity, polyrith, tauto, gcongr, bound, fun_prop, measurability, continuity)."),
    "n_tac_case": C("proof", "count", "Family `case` (cases, rcases, rintro, induction, match, "
                    "interval_cases, by_cases, constructor, refine, fin_cases)."),
    "n_tac_close": C("proof", "count", "Family `close` (exact, apply, refine', assumption, rfl, "
                     "trivial, ring, linear_combination)."),
    "n_tac_intro": C("proof", "count", "Family `intro` (intro, intros, ext, funext, use, exists, "
                     "left, right)."),
    "n_tac_other": C("proof", "count", "Tactics in no family above — the residue, shown rather "
                     "than implied."),
    # ── BASE, from the dependency resolution ──
    "has_deps_record": C("base", "bool", "A `deps.jsonl` record exists. 0 => every other column "
                         "of this group is -1."),
    "n_deps": C("base", "count", "Premises the source-level resolution found (BASE's gold content "
                "before the build's filters; compare `n_premises`).", _NO_DEPS),
    "n_ambient": C("base", "count", "Resolved names that belong to the ambient theory A — free to "
                   "the model, never premises.", _NO_DEPS),
    "n_unresolved": C("base", "count", "Written identifiers that named nothing in the environment "
                      "(locals, binders, `this`, tactic configuration).", _NO_DEPS),
    "n_confirmed": C("base", "count", "Deps the elaborator's own used-constants confirm.", _NO_DEPS),
    "n_unconfirmed": C("base", "count", "Deps NOT in used-constants — legitimate (a `simp [foo]` "
                       "argument that never fires) and expected non-zero.", _NO_DEPS),
    "n_ambiguous": C("base", "count", "Deps whose token matched several constants, resolved by "
                     "preference or tie-break rather than uniquely.", _NO_DEPS),
    "n_shadowed": C("base", "count", "Binder names that WOULD have resolved to a premise had the "
                    "binder been ignored — each one a local a naive extractor would put in BASE.",
                    _NO_DEPS),
    "n_dot_on_local": C("base", "count", "`x.foo` field notation on a local: a constant reached "
                        "through the local's type, excluded from deps.", _NO_DEPS),
    "n_used_constants": C("base", "count", "Distinct constants in the union of the proof's "
                          "`spans[].used_constants`.", _NO_DEPS),
    "n_prem_indexed": C("base", "count", "Cited premises the corpus index knows (so their size is "
                        "known).", _NO_DEPS),
    "n_prem_unindexed": C("base", "count", "Cited premises the index does not know — counted, never "
                          "averaged as zero.", _NO_DEPS),
    "prem_chars_sum": C("base", "chars", "Pretty-printed type characters summed over indexed "
                        "premises.", _NO_DEPS),
    "prem_chars_max": C("base", "chars", "Longest indexed premise type, in characters.", _NO_DEPS),
    "prem_atoms_sum": C("base", "count", "Atoms summed over indexed premise types.", _NO_DEPS),
    "prem_atoms_max": C("base", "count", "Most atoms in one indexed premise type.", _NO_DEPS),
    "n_prem_thm": C("base", "count", "Indexed premises that are theorems.", _NO_DEPS),
    "n_prem_same_module": C("base", "count", "Indexed premises from the target's own module.", _NO_DEPS),
    "n_prem_same_theory": C("base", "count", "Indexed premises from the target's `theory`.", _NO_DEPS),
    "n_prem_same_library": C("base", "count", "Indexed premises from the target's library.", _NO_DEPS),
    "n_prem_cross_library": C("base", "count", "Indexed premises from another library.", _NO_DEPS),
    "prem_max_distance": C("base", "count", "Farthest premise, in module-path segments not shared "
                           "(0 same module, 2 sibling, >= 4 another theory).", _NO_DEPS),
    # ── sufficiency ──
    "charge_basis": C("sufficiency", "code", "Where the charge columns come from; see `_codes`."),
    "n_charged": C("sufficiency", "count", "Distinct constants the proof charges (union of "
                   "`spans[].used_constants`).", _NO_SPANS),
    "n_charged_premise": C("sufficiency", "count", "Charged constants that are premises.", _NO_SPANS),
    "n_charged_outside_base": C("sufficiency", "count", "Charged premises NOT in BASE. Over-counts "
                                "(instances, projections, `decide` arrive here): read as a "
                                "ranking, not a rate.", _NO_SPANS),
    "n_deps_uncharged": C("sufficiency", "count", "BASE premises the proof never charges "
                          "(legitimate: an unfired `simp` argument).", _NO_SPANS),
    "n_charged_thm": C("sufficiency", "count", "Charged premises that are theorems.", _NO_SPANS),
    "n_thm_outside_base": C("sufficiency", "count", "Charged theorems NOT in BASE — the sharper "
                            "reading of `n_charged_outside_base`.", _NO_SPANS),
    "n_thm_outside_base_manual": C("sufficiency", "count", "The same, charged by NON-automation "
                                   "spans only (a `simp`/`aesop` step charges its whole default set, "
                                   "which is ambient). The sharpest rung: a theorem missing here is a "
                                   "defect of the extraction.", _NO_SPANS),
    # ── sufficiency, v3 (2026-09-25): premises CITED but not in BASE, re-resolved offline ──
    "n_resolved_outside_base": C("sufficiency", "count", "Premise-universe constants the proof "
                                 "names (re-resolved offline under the name table's boundary, "
                                 "`scmd.data.premise_audit`) that the recorded BASE does not carry — "
                                 "each one reaches the model as spelled-out vocabulary, never a "
                                 "pointer. Lexer-based: the FLT class is exact on hand-check, the "
                                 "Mathlib class about half noise.", _NO_DEPS),
    "n_resolved_outside_base_flt": C("sufficiency", "count", "The same, restricted to FLT "
                                     "`Theorems.*`/`Definitions.*` constants — the class corpus_v5b's "
                                     "deps resolution classified ambient (it ran under `(Mathlib., "
                                     "P2M.)`).", _NO_DEPS),
    "n_private_cited": C("sufficiency", "count", "Same-module private helpers the proof cites. M1's "
                         "resolver sends them to ambient, so none is in BASE unless patched.",
                         _NO_DEPS),
    "has_patch": C("sufficiency", "bool", "The deps record was extended by "
                   "`tools/corpus/deps_patch.py` (corpus_v5c's repair)."),
    "n_literal_outside_base": C("sufficiency", "count", "Distinct premise-universe names still "
                                "WRITTEN in the shard's proof — what the model is actually shown "
                                "(`tools/corpus/cited_outside_base.py --row-counts`). A LOWER bound: "
                                "a shard row carries no `open` list.",
                                "the export was run without `--literal-counts`"),
    # ── splits ──
    "split_file": C("splits", "code", "The `file` split: 0 train, 1 held out; see `_codes`.",
                    "the name is absent from `splits.json`"),
    "split_temporal": C("splits", "code", "The `temporal` split: 0 train, 1 held out.",
                        "the name is absent from `splits.json`"),
    "split_novel_premises": C("splits", "code", "The `novel_premises` split: 0 train, 1 held out.",
                              "the name is absent from `splits.json`"),
}

#: The decoded text columns the export writes beside each dictionary column.
DICT_COLUMNS: Final[tuple[str, ...]] = ("library", "module", "keyword", "theory", "topic", "subject",
                                         "solution_key")
for _k in DICT_COLUMNS:
    COLUMN_DOCS[f"{_k}_s"] = Col("decoded", "text", f"`{_k}` decoded to its string.")

_BOOL = {0: "no", 1: "yes"}
_SPLIT = {-1: "unassigned — the name is absent from splits.json", 0: "train", 1: "held out (test side)"}
CODES: Final[dict[str, Mapping[int, str]]] = {
    "role": ROLES,
    "subject_kind": SUBJECT_KIND,
    "charge_basis": CHARGE_BASIS,
    "join_mode": {-1: "unjoined", 0: "exact — through the shard's `prov` declaration ordinal",
                  1: "by name, and the name is unique", 2: "by name, and the name is ambiguous — "
                  "attributed to its FIRST declaration"},
    "split_file": _SPLIT, "split_temporal": _SPLIT, "split_novel_premises": _SPLIT,
    **{k: _BOOL for k, c in COLUMN_DOCS.items() if c.unit == "bool"},
}

README: Final[tuple[tuple[str, str], ...]] = (
    ("what", "One row per training example of a corpus shard, in `decls.txt` order: where the "
             "declaration comes from, how big its statement, proof and premises are, how complex "
             "they are, and which split it is on. The shard's token arrays are NOT in this file; "
             "`row` indexes them."),
    ("start here", "`SELECT * FROM _columns ORDER BY position` lists every column with its meaning. "
                   "`SELECT * FROM rows_labeled LIMIT 5` shows rows with every code decoded. "
                   "`SELECT * FROM _examples` has worked queries."),
    ("-1 never means zero", "It means NOT MEASURABLE for this row, and `_columns.missing` says why "
                            "for each column. Filter it out (`WHERE n_deps >= 0`) before averaging."),
    ("codes", "Columns of unit `dict` index a dictionary: decode through `_lookup` or read the `*_s` "
              "text column. Columns of unit `code` or `bool` decode through `_codes`."),
    ("units", "`tokens` are ids of the shard's tokenizer (`_meta.tokenizer_id`); `chars` count "
              "characters of source or pretty-printed text; `count` is a plain count."),
    ("two statement surfaces", "`stmt_chars` and `target_len` measure the statement AS THE SHARD "
                               "ENCODES IT (source text). The `type_*` columns read the "
                               "PRETTY-PRINTED type. They are different texts."),
    ("two premise counts", "`n_deps` is what source-level resolution found; `n_premises` is what the "
                           "shard row carries after the build's filters. Premise USES are "
                           "`n_prem_uses` (with repetition) and `n_prem_uses_distinct`."),
    ("no complexity index", "Deliberately: a weighting chosen here would be fitted to the corpus it "
                            "then describes. The components ship; combine them and say how."),
    ("not here", "The assembled BASE size: distractors are drawn per epoch and never stored, so it is "
                 "the run's k_max, not a row property."),
    ("provenance", "`_meta` carries corpus_id, the records/deps/decls hashes and the join witness. A "
                   "database whose `_meta.corpus_id` differs from the shard's manifest is not this "
                   "shard's database."),
)

EXAMPLES: Final[tuple[tuple[str, str], ...]] = (
    ("Rows citing a premise outside BASE, by library (the corpus_v5b defect; skipping -1)",
     "SELECT library_s, COUNT(*) AS n, SUM(n_resolved_outside_base > 0) AS outside, "
     "SUM(n_resolved_outside_base_flt > 0) AS flt, SUM(n_private_cited > 0) AS private "
     "FROM rows WHERE n_resolved_outside_base >= 0 GROUP BY 1"),
    ("Rows per library and role",
     "SELECT library_s, role, COUNT(*) AS n FROM rows GROUP BY 1, 2 ORDER BY 1, 2"),
    ("Standalone mathlib theorems that fit a 512-token statement and 1024-token proof",
     "SELECT COUNT(*) FROM rows WHERE library_s = 'mathlib' AND is_standalone = 1 "
     "AND target_len <= 512 AND proof_len <= 1024"),
    ("Proof size with premise citations counted as zero, by library (skipping -1)",
     "SELECT library_s, AVG(proof_chars_skeleton) FROM rows WHERE proof_chars_skeleton >= 0 "
     "GROUP BY 1"),
    ("The FLT subjects with the most solution-file helpers",
     "SELECT subject_s, COUNT(*) AS n FROM rows WHERE role = 2 GROUP BY 1 ORDER BY n DESC LIMIT 10"),
    ("Held-out file split, by library",
     "SELECT library_s, split_file, COUNT(*) FROM rows GROUP BY 1, 2"),
    ("Rows whose gold proof charges a theorem not in BASE, by a hand-written step",
     "SELECT COUNT(*) FROM rows WHERE n_thm_outside_base_manual > 0"),
    ("Decode a column through the lookup table instead of the _s copy",
     "SELECT l.value, COUNT(*) FROM rows r JOIN _lookup l ON l.column_name = 'theory' "
     "AND l.code = r.theory GROUP BY 1 ORDER BY 2 DESC LIMIT 10"),
)


def column_order(keys) -> list[str]:
    """Documented order: by group, then as `COLUMN_DOCS` lists them; unknown keys last."""
    rank = {g: i for i, (g, _) in enumerate(GROUPS)}
    pos = {k: i for i, k in enumerate(COLUMN_DOCS)}
    return sorted(keys, key=lambda k: (rank.get(COLUMN_DOCS[k].group, 99) if k in COLUMN_DOCS else 99,
                                       pos.get(k, 10**6), k))


def exported_columns() -> list[str]:
    """Every column `shard_metrics.py --export sqlite` writes into `rows`, derived from the
    definitions that produce them — so the doc test compares against the writer, not a copy."""
    atlas = [c for c, _ in COLUMNS if c != "decl_ord"]
    return ["row", "decl", *atlas, *METRICS_U16_COLUMNS, "join_mode", "atlas_row", "row_dup_rank",
            "n_rows_same_name", "split_file", "split_temporal", "split_novel_premises",
            "n_literal_outside_base", *(f"{k}_s" for k in DICT_COLUMNS)]


def write_doc_tables(con, *, columns: list[tuple[str, str]], tables: Mapping[str, list],
                     meta: Mapping[str, object]) -> None:
    """Write the `_`-tables and the `rows_labeled` view into an open sqlite connection.

    `columns` is `rows`' actual `(name, sql_type)` list in table order; a column without a doc is
    an ERROR here, not a blank row — undocumented is how this file got to 111 silent columns.
    """
    undocumented = [n for n, _ in columns if n not in COLUMN_DOCS]
    if undocumented:
        raise ValueError(f"columns written without documentation: {undocumented}")
    cur = con.cursor()
    cur.execute("CREATE TABLE _readme (topic TEXT PRIMARY KEY, text TEXT)")
    cur.executemany("INSERT INTO _readme VALUES (?, ?)", README)
    cur.execute("CREATE TABLE _groups (grp TEXT PRIMARY KEY, position INTEGER, description TEXT)")
    cur.executemany("INSERT INTO _groups VALUES (?, ?, ?)",
                    [(g, i, d) for i, (g, d) in enumerate(GROUPS)])
    cur.execute("CREATE TABLE _columns (name TEXT PRIMARY KEY, position INTEGER, grp TEXT, "
                "sql_type TEXT, unit TEXT, description TEXT, missing TEXT, decode TEXT)")
    order = {n: i for i, n in enumerate(column_order([n for n, _ in columns]))}
    rows = []
    for name, sqlt in columns:
        c = COLUMN_DOCS[name]
        decode = ("_lookup" if name in DICT_COLUMNS else "_codes" if name in CODES else "")
        rows.append((name, order[name], c.group, sqlt, c.unit, c.doc, c.missing or None, decode or None))
    cur.executemany("INSERT INTO _columns VALUES (?, ?, ?, ?, ?, ?, ?, ?)", rows)
    cur.execute("CREATE TABLE _codes (column_name TEXT, code INTEGER, label TEXT, "
                "PRIMARY KEY (column_name, code))")
    cur.executemany("INSERT INTO _codes VALUES (?, ?, ?)",
                    [(col, int(k), v) for col, m in CODES.items() for k, v in m.items()
                     if col in dict(columns)])
    cur.execute("CREATE TABLE _lookup (column_name TEXT, code INTEGER, value TEXT, "
                "PRIMARY KEY (column_name, code))")
    for col in DICT_COLUMNS:
        tab = tables.get(col) or []
        cur.executemany("INSERT INTO _lookup VALUES (?, ?, ?)",
                        [(col, i, v) for i, v in enumerate(tab)])
    cur.execute("CREATE TABLE _meta (key TEXT PRIMARY KEY, value TEXT)")
    cur.executemany("INSERT INTO _meta VALUES (?, ?)",
                    [(k, v if isinstance(v, str) else json.dumps(v, sort_keys=True))
                     for k, v in {**meta, "doc_version": DOC_VERSION}.items()])
    cur.execute("CREATE TABLE _examples (title TEXT PRIMARY KEY, query TEXT)")
    cur.executemany("INSERT INTO _examples VALUES (?, ?)", EXAMPLES)
    have = dict(columns)
    coded = [c for c in CODES if c in have]
    joins = " ".join(f'LEFT JOIN _codes c_{c} ON c_{c}.column_name = \'{c}\' AND c_{c}.code = r."{c}"'
                     for c in coded if COLUMN_DOCS[c].unit == "code")
    labels = ", ".join(f'c_{c}.label AS "{c}_label"' for c in coded if COLUMN_DOCS[c].unit == "code")
    cur.execute(f"CREATE VIEW rows_labeled AS SELECT r.*, {labels} FROM rows r {joins}")
    con.commit()


#: The `ref` table (corpus_v5c, maintainer ruling 4 + Article 12, 2026-09-26): "the database should
#: contain as much ground truth information as possible". One row per reference Lean's elaborator
#: resolved inside a declaration's statement or gold proof (`.ilean`, via
#: `tools/corpus/ilean_occurrences.py`). Keyed by `decl_ord` — the declaration's index among ALL
#: declarations of `records.jsonl`, the same integer as the atlas's `decl_ord` and the shard's `prov`
#: — never by name (Article 9). `source` is the SLOT for the declaration base's kernel-term
#: references (scmdb, joined by full name + that base's `database_id`): a row with `source =
#: 'kernel'` is a constant the kernel term uses and the source does not write — disclosed surplus,
#: never BASE by default (ruling 1).
REF_COLUMNS: Final[tuple[tuple[str, str, str], ...]] = (
    ("decl_ord", "INTEGER", "The citing declaration: its index among all declarations of "
                            "records.jsonl (join to `rows.decl_ord`, or to the atlas)."),
    ("const", "TEXT", "The constant referenced, demangled (a private helper under its user name)."),
    ("where", "TEXT", "`statement` or `proof`."),
    ("char_start", "INTEGER", "Codepoint offset of the reference: into `proof_source` for a proof "
                              "reference, into `stmt_source` for a statement reference."),
    ("char_end", "INTEGER", "End offset, exclusive, in the same coordinates."),
    ("first_piece", "INTEGER", "1 if the reference is a WRITTEN name's first piece — what depth-1 "
                               "BASE is built from; 0 for field notation after a `.` or a "
                               "case-alternative label."),
    ("source", "TEXT", "`ilean` (the elaborator's resolution of the source); `kernel` is reserved "
                       "for the declaration base's kernel-term surplus."),
)


def write_ref_table(con, refs) -> int:
    """Create and fill `ref` from `(decl_ord, const, where, char_start, char_end, first_piece,
    source)` tuples, plus its documentation table `_ref_columns`. Returns the row count."""
    cur = con.cursor()
    cur.execute("CREATE TABLE ref (" + ", ".join(f'"{n}" {t}' for n, t, _ in REF_COLUMNS) + ")")
    n = 0
    batch = []
    for r in refs:
        batch.append(r)
        if len(batch) >= 100_000:
            cur.executemany("INSERT INTO ref VALUES (?, ?, ?, ?, ?, ?, ?)", batch)
            n += len(batch)
            batch = []
    if batch:
        cur.executemany("INSERT INTO ref VALUES (?, ?, ?, ?, ?, ?, ?)", batch)
        n += len(batch)
    cur.execute("CREATE INDEX ix_ref_decl ON ref(decl_ord)")
    cur.execute("CREATE INDEX ix_ref_const ON ref(const)")
    cur.execute("CREATE TABLE _ref_columns (name TEXT PRIMARY KEY, position INTEGER, "
                "sql_type TEXT, description TEXT)")
    cur.executemany("INSERT INTO _ref_columns VALUES (?, ?, ?, ?)",
                    [(nm, i, t, d) for i, (nm, t, d) in enumerate(REF_COLUMNS)])
    con.commit()
    return n


def markdown() -> str:
    """`doc/corpus-database.md`, rendered from this module. Host- and corpus-independent: the
    figures of one corpus live in that database's `_meta`, not here."""
    out = ["# The corpus database (`atlas.sqlite`)", "",
           "Generated from `scmd/data/corpus_db.py` — do not edit by hand; "
           "`tests/unit/test_corpus_db.py` fails if this file and the module disagree. "
           "The same text is written INTO every database as the `_readme`, `_columns`, `_codes` and "
           "`_examples` tables, so the file documents itself.", "",
           "Written by `tools/corpus/shard_metrics.py --shard <shard> --atlas <atlas> --join exact "
           "--export sqlite`, beside the shard: `atlas.sqlite` (this), `atlas.npz` + `atlas.json` "
           "(the same columns as numpy arrays), `metrics.u16` + `metrics.json`.", "",
           "## Conventions", ""]
    for topic, text in README:
        out.append(f"- **{topic}.** {text}")
    out += ["", "## Tables", "",
            "| table | contents |", "|---|---|",
            "| `rows` | one row per shard example; the columns below |",
            "| `rows_labeled` | view: `rows` plus a `<column>_label` text for every `code` column |",
            "| `_columns` | this document's column table, per column |",
            "| `_codes` | labels of every `code`/`bool` column |",
            "| `_lookup` | every dictionary: `(column_name, code, value)` |",
            "| `_groups`, `_readme`, `_examples` | groups, conventions, worked queries |",
            "| `_meta` | this database's provenance: corpus_id, hashes, geometry, join witness |",
            "| `ref` | (corpus_v5c on) one row per resolved reference in a statement or gold proof — "
            "below |",
            "| `_ref_columns` | the `ref` table's column documentation |", ""]
    cols = column_order(exported_columns())
    for g, desc in GROUPS:
        members = [c for c in cols if COLUMN_DOCS[c].group == g]
        if not members:
            continue
        out += [f"## `{g}` — {desc}", "", "| column | unit | meaning | -1 means |", "|---|---|---|---|"]
        for c in members:
            d = COLUMN_DOCS[c]
            doc = d.doc.replace("|", "\\|")
            out.append(f"| `{c}` | {d.unit} | {doc} | {d.missing or '—'} |")
        out.append("")
    out += ["## `ref` — every resolved reference (corpus_v5c, Article 12)", "",
            "Written by `shard_metrics.py --export sqlite --refs <occurrences.jsonl>`. One row per "
            "identifier Lean's elaborator resolved in a statement or gold proof; keyed by "
            "`decl_ord`, never by name.", "",
            "| column | type | meaning |", "|---|---|---|"]
    for nm, t, d in REF_COLUMNS:
        out.append(f"| `{nm}` | {t} | {d.replace('|', chr(92) + '|')} |")
    out += ["", "## Codes", ""]
    for col, m in CODES.items():
        if COLUMN_DOCS[col].unit == "bool":
            continue
        out += [f"**`{col}`**", "", "| code | meaning |", "|---|---|"]
        out += [f"| {k} | {v} |" for k, v in m.items()]
        out.append("")
    out += ["Every `bool` column is `0` = no, `1` = yes.", "", "## Worked queries", ""]
    for title, q in EXAMPLES:
        out += [f"**{title}**", "", "```sql", q, "```", ""]
    return "\n".join(out)
