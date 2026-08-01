"""§7.1's `retrieval-hard` tier: the index against the definition, and the exclusion postcondition.

`config/gates.toml` names two things with no tolerance at all — BM25 must agree with brute force to
1e-9, and a true dependency must never appear in a hard-negative list — so both are asserted here on
the function rather than inferred from the corpus pass that reports them.
"""

from __future__ import annotations

import math

import pytest

from scmd.data.bm25 import (LUCENE, RSJ, Bm25Index, Bm25Params, brute_force_score, build_index,
                            best_cell, discriminability, idf, statement_terms, sweep)

DOCS = {
    "Nat.succ_le_iff": "Nat.succ_le_iff {m n : ℕ} : n + 1 ≤ m ↔ n < m",
    "Nat.lt_irrefl": "Nat.lt_irrefl (n : ℕ) : ¬n < n",
    "Nat.add_comm": "Nat.add_comm (n m : ℕ) : n + m = m + n",
    "Finset.sum_le_sum": ("Finset.sum_le_sum {s : Finset ι} (h : ∀ i ∈ s, f i ≤ g i) : "
                          "∑ i ∈ s, f i ≤ ∑ i ∈ s, g i"),
    "Topology.isOpen_union": ("Topology.isOpen_union {s t : Set X} (hs : IsOpen s) "
                              "(ht : IsOpen t) : IsOpen (s ∪ t)"),
    "Topology.isOpen_inter": ("Topology.isOpen_inter {s t : Set X} (hs : IsOpen s) "
                              "(ht : IsOpen t) : IsOpen (s ∩ t)"),
}
QUERY = "scmd_target {m n : ℕ} (h : n < m) : n + 1 ≤ m"


# ── the tokenisation ─────────────────────────────────────────────────────────────────────────────

def test_a_dotted_name_contributes_itself_its_namespace_and_its_words():
    """Mathlib names spell the statement out, so the words are most of what a lexical view sees."""
    t = statement_terms("Nat.succ_le_iff")
    assert set(t) == {"Nat.succ_le_iff", "Nat", "succ", "le", "iff", "succ_le_iff"}


def test_one_occurrence_counts_once_per_piece():
    """`Nat.succ_le_iff` decomposes by dot AND by word, and both produce `Nat`.

    Counting it twice would make a dotted name score as though the namespace were written twice —
    a property of the decomposition rather than of the statement.
    """
    assert statement_terms("Nat.succ_le_iff").count("Nat") == 1
    # Two genuine occurrences still count twice: the tf term is the whole point of BM25.
    assert statement_terms("Nat.foo Nat.bar").count("Nat") == 2


def test_binder_names_are_dropped_and_operators_are_not():
    """The same rule `splits.shingles` uses, and for the same reason it was needed there.

    `theorem foo (a : α)` and `theorem foo (b : α)` are the same theorem; `≤` and `<` are not the
    same relation, and both are one character.
    """
    t = statement_terms("(a b : α) : a ≤ b")
    assert "a" not in t and "b" not in t
    assert "≤" in t and ":" in t


# ── the definition ───────────────────────────────────────────────────────────────────────────────

def test_the_index_agrees_with_brute_force_to_1e_9_on_every_document():
    """`bm25_vs_bruteforce_tol = 1e-9`, asserted on every (query, document) pair of the fixture."""
    ix = build_index(DOCS)
    q = statement_terms(QUERY)
    scores = ix.score_all(q)
    for name in ix.names:
        want = brute_force_score(q, ix.doc_terms(ix.index_of[name]), df=ix.df, n_docs=ix.n_docs,
                                 avgdl=ix.avgdl, params=ix.params)
        assert abs(float(scores[ix.index_of[name]]) - want) < 1e-9, name


@pytest.mark.parametrize("k1,b", [(0.0, 0.0), (0.6, 1.0), (1.2, 0.75), (2.0, 0.0), (3.0, 0.5)])
def test_the_agreement_holds_across_the_swept_grid(k1, b):
    """`k1` and `b` change the weight, never the postings — so the parity must be parameter-free."""
    ix = build_index(DOCS)
    p = Bm25Params(k1=k1, b=b)
    q = statement_terms(QUERY)
    scores = ix.score_all(q, params=p)
    for name in ix.names:
        want = brute_force_score(q, ix.doc_terms(ix.index_of[name]), df=ix.df, n_docs=ix.n_docs,
                                 avgdl=ix.avgdl, params=p)
        assert abs(float(scores[ix.index_of[name]]) - want) < 1e-9, (name, k1, b)


def test_gathering_once_and_re_weighting_equals_scoring_from_scratch():
    """The sweep's optimisation, asserted rather than assumed."""
    ix = build_index(DOCS)
    q = statement_terms(QUERY)
    g = ix.gather(q)
    for p in (Bm25Params(k1=0.6, b=0.0), Bm25Params(k1=2.0, b=1.0),
              Bm25Params(k1=1.2, b=0.75, idf_scheme=RSJ)):
        a = ix.score_all(q, params=p, gathered=g)
        b = ix.score_all(q, params=p)
        assert max(abs(a - b)) < 1e-12


def test_a_query_no_document_shares_a_term_with_scores_zero_everywhere():
    ix = build_index(DOCS)
    assert float(max(ix.score_all(["zzz_no_such_term"]))) == 0.0
    assert ix.top(["zzz_no_such_term"], 3) != []          # eligible, not excluded


# ── the idf clamp ────────────────────────────────────────────────────────────────────────────────

def test_the_unclamped_idf_goes_negative_and_the_clamp_is_what_stops_it():
    """Over Lean signatures this is structural, not a stopword rounding error.

    `:` and `(` are in most of the corpus, so under the unclamped RSJ form a document is PENALISED
    for containing the query's commonest symbols and the ranking inverts where it matters least and
    most often.
    """
    assert math.log((10 - 9 + 0.5) / (9 + 0.5)) < 0                  # df = 9 of 10
    assert idf(9, 10, Bm25Params(idf_scheme=RSJ)) == 0.0             # floored
    assert idf(9, 10, Bm25Params(idf_scheme=LUCENE)) > 0.0
    ix = build_index(DOCS)
    assert ix.negative_idf_terms() > 0                               # the reason the clamp exists


def test_lucene_idf_is_strictly_decreasing_in_df():
    p = Bm25Params(idf_scheme=LUCENE)
    xs = [idf(df, 1000, p) for df in (1, 10, 100, 500, 900, 999)]
    assert all(a > b > 0 for a, b in zip(xs, xs[1:]))


def test_an_unknown_idf_scheme_is_an_error_and_not_a_default():
    with pytest.raises(ValueError, match="unknown idf scheme"):
        idf(1, 10, Bm25Params(idf_scheme="okapi"))


# ── the exclusion postcondition ──────────────────────────────────────────────────────────────────

def test_excluded_documents_cannot_be_selected_even_when_they_are_the_top_k():
    """`gold_in_hard_negatives_max = 0`, and the mechanism is `-inf` before the selection.

    Taking the top `k + |exclude|` and filtering afterwards is correct only while every excluded
    name lands in that window. The row where it does not is a training example whose distractor is
    the answer, so the property has to be structural.
    """
    ix = build_index(DOCS)
    q = statement_terms(QUERY)
    assert ix.top(q, 1)[0][0] == "Nat.succ_le_iff"
    got = [n for n, _ in ix.top(q, len(DOCS), exclude=["Nat.succ_le_iff", "Nat.lt_irrefl"])]
    assert "Nat.succ_le_iff" not in got and "Nat.lt_irrefl" not in got
    assert len(got) == len(DOCS) - 2


def test_excluding_every_document_returns_nothing_rather_than_padding():
    ix = build_index(DOCS)
    assert ix.top(statement_terms(QUERY), 3, exclude=list(DOCS)) == []


def test_no_gold_premise_leaks_into_a_hard_negative_list_over_the_whole_fixture():
    """The gate as the corpus pass measures it, on rows rather than on the function."""
    ix = build_index(DOCS)
    queries = [(n, t, [n]) for n, t in DOCS.items()]
    d = discriminability(ix, queries, params=ix.params, hard_k=3)
    assert d.leaks == []
    assert d.as_dict()["n_gold_in_hard"] == 0


def test_the_target_itself_is_never_its_own_hard_negative():
    """A theorem is its own best lexical match, and a cited target IS in the premise universe."""
    ix = build_index(DOCS)
    q = statement_terms(DOCS["Nat.add_comm"])
    assert ix.top(q, 1)[0][0] == "Nat.add_comm"
    assert "Nat.add_comm" not in [n for n, _ in ix.top(q, 5, exclude=["Nat.add_comm"])]


# ── ranking and the sweep ────────────────────────────────────────────────────────────────────────

def test_ranks_are_one_based_and_tie_broken_against_the_premise_being_measured():
    """An optimistic tie-break would let a parameterisation that scores everything alike report 1."""
    ix = build_index(DOCS)
    q = statement_terms(QUERY)
    assert ix.ranks_of(q, ["Nat.succ_le_iff"]) == [1]
    flat = [0.0] * ix.n_docs
    assert ix.ranks_of(q, list(DOCS), scores=flat) == [ix.n_docs] * len(DOCS)


def test_the_sweep_covers_the_grid_and_the_best_cell_tie_breaks_deterministically():
    ix = build_index(DOCS)
    queries = [("scmd_target", QUERY, ["Nat.succ_le_iff"])]
    cells = sweep(ix, queries, k1s=(0.9, 1.2), bs=(0.0, 0.75))
    assert len(cells) == 4
    assert all(c.n_ranked == 1 for c in cells)
    assert best_cell(cells).mean_rank == min(c.mean_rank for c in cells)
    # every cell ranks the true dep first here, so the tie-break is what decides — and it must be
    # the smallest (k1, b) rather than whichever the dict happened to yield first.
    assert (best_cell(cells).k1, best_cell(cells).b) == (0.9, 0.0)


def test_a_target_with_no_indexed_dependency_contributes_nothing_rather_than_a_zero_rank():
    ix = build_index(DOCS)
    cells = sweep(ix, [("t", QUERY, ["Not.In.Index"])], k1s=(1.2,), bs=(0.75,))
    assert cells[0].n_ranked == 0 and cells[0].mean_rank == 0.0


def test_hard_negatives_outscore_random_draws_on_a_corpus_built_to_have_a_topic():
    """`score(retrieval-hard) > score(random)` — the direction the tier exists for."""
    ix = build_index(DOCS)
    d = discriminability(ix, [("t", QUERY, ["Nat.succ_le_iff"])], params=ix.params, hard_k=2)
    assert d.hard_over_random > 0.0
    assert d.gold_mean > d.hard_mean          # and the gap is real here, as the report will show


def test_the_index_is_deterministic_in_the_mapping_it_was_built_from():
    """Dict order must not reach the ranking. Same documents, different insertion order."""
    a = build_index(DOCS)
    b = Bm25Index({k: DOCS[k] for k in reversed(list(DOCS))})
    assert a.names == b.names
    q = statement_terms(QUERY)
    assert max(abs(a.score_all(q) - b.score_all(q))) < 1e-12
