"""Does a TYPED premise representation rank better than the lexical one? Pinned.

`tests/fixtures/signature_ranking.json`, from `tools/measure/signature_ranking.py`. Report-only:
it moves no gate, adopts nothing, and GAP-M2-002's re-decision against verified pass@1 remains
owed. The objective was pre-registered in the producing script's docstring before the run (WR-20).

The result has two halves that must be read together, and the tests below assert both, because
quoting either alone misrepresents it:

  * the typed representation ALONE is a much WORSE retriever than the lexical one, and
  * the UNION of the two is better than lexical on every reported metric.
"""
from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
D = json.loads((REPO / "tests" / "fixtures" / "signature_ranking.json").read_text(encoding="utf-8"))
ARMS = D["arms"]

DEPTHS = (4, 8, 16, 32, 0)          # 0 = the whole key path


def test_the_control_reproduces_the_committed_figures_exactly():
    """8698.15 and -21.8217, to the digit. NOTHING BELOW IS READABLE WITHOUT THIS.

    The arms differ from the control only in the document representation — `Bm25Index`'s `terms`
    callable — while `sweep`, `ranks_of`'s pessimistic tie policy, `discriminability` and the
    50-cell grid run unmodified. That is what makes a difference attributable to the
    representation. If the control drifts, the harness moved and every arm is measuring something
    else.
    """
    c = D["control_check"]
    assert c["measured_mean_rank"] == c["committed_mean_rank"] == 8698.15
    assert c["measured_gap"] == c["committed_gap"] == -21.8217
    assert c["reproduces"] is True


def test_the_typed_representation_alone_is_a_much_worse_retriever():
    """28,231 at its best against the control's 8,698 — 3.2x worse.

    Not a surprise once the census is in hand: 65.3% of every path is `star` (dropped as a
    stopword), and the conclusion head is `Eq/3` for 40% of the universe, so the highest-idf
    positions of a typed document are shared by tens of thousands of premises. A key path
    identifies a SHAPE, and shape is a weak retrieval key on its own.

    Read the scope of this claim carefully: what was measured is DiscrTree keys as a BAG OF BM25
    TERMS. A discrimination tree is a prefix trie with unification semantics, and flattening it to
    a bag discards exactly the structure that makes `exact?` work. This result does not license
    "typed premise retrieval does not work" — see the note in `doc/signature-tokenization.md`.
    """
    best_sig = min(ARMS[f"signature_d{d}"]["best"]["mean_rank"] for d in DEPTHS)
    assert best_sig > 25000
    assert best_sig > 3.0 * ARMS["lexical"]["best"]["mean_rank"]


def test_the_hybrid_beats_lexical_on_the_pre_registered_primary_objective():
    """7532.51 against 8698.15 — a 13.4% reduction in mean-rank-of-true-deps.

    The primary objective, fixed in advance. The hybrid arm was declared before the run precisely
    because a hybrid that wins is the likeliest outcome and the least useful one to discover
    afterwards.
    """
    lex = ARMS["lexical"]["best"]["mean_rank"]
    hyb = ARMS["hybrid_d0"]["best"]["mean_rank"]
    assert hyb == 7532.51
    assert lex == 8698.15
    assert (lex - hyb) / lex > 0.13


def test_the_hybrid_improves_monotonically_with_key_depth():
    """8598.09 -> 8270.93 -> 8122.58 -> 7808.47 -> 7532.51 over d4/d8/d16/d32/full.

    Monotone, with no interior optimum in depth — so the depth that ranks best is the deepest, and
    it is NOT the depth that fits free in a premise slot (that is d8, at 14.50 tokens). Ranking
    quality and token cost pull in opposite directions here, which is the trade the encoder
    decision has to make rather than a coincidence to exploit.
    """
    seq = [ARMS[f"hybrid_d{d}"]["best"]["mean_rank"] for d in (4, 8, 16, 32, 0)]
    assert seq == sorted(seq, reverse=True), seq
    assert all(s < 8698.15 for s in seq), "every hybrid depth beats the control"


def test_head_and_tail_agree_here_which_is_what_gap_m2_002_said_they_did_not():
    """recall@10 0.2356 -> 0.2511 and recall@64 0.4095 -> 0.4320, both WITH the mean rank.

    GAP-M2-002's sharpest complaint is that the pre-registered objective and the head of the
    ranking DISAGREE — recall@10 peaks at k1=3.0 and falls to 0.2356 at the selected k1=20 while
    mean rank keeps improving — and that `retrieval-hard` draws from the head. Adding the typed
    channel moves mean rank, recall@10 and recall@64 the SAME direction, so this particular
    improvement does not have to be traded against the tier's own draw.
    """
    lex, hyb = ARMS["lexical"]["best"], ARMS["hybrid_d0"]["best"]
    assert hyb["mean_rank"] < lex["mean_rank"]
    assert hyb["recall_at_10"] > lex["recall_at_10"]
    assert hyb["recall_at_64"] > lex["recall_at_64"]


def test_the_gap_widens_negative_which_is_the_good_direction_for_r2():
    """-21.8217 -> -32.8680.

    A negative gap means the top-16 hard negatives outscore the gold premises, i.e. the tier is NOT
    filterable by the retriever's own score — which is what §7.1 wants of `retrieval-hard` and what
    `CLAUDE.md` records as "the good direction for R2". The hybrid makes the tier harder in that
    sense rather than easier. Report-only: `discriminability_gap_report_only = true`.
    """
    assert ARMS["lexical"]["discriminability"]["gap"] == -21.8217
    assert ARMS["hybrid_d0"]["discriminability"]["gap"] < -32.0


def test_a_shallow_typed_representation_has_an_interior_k1_optimum():
    """GAP-M2-002 is about the LEXICAL representation, and it does not generalise.

    The gap records that `k1` improves monotonically to the no-saturation limit "at every grid
    width tried", and the lexical arm reproduces that here (argmin at the boundary k1=20). But
    `signature_d4` picks k1=6.0 and `signature_d8` picks k1=10.0 — interior points of the same
    grid. So the missing optimum is a property of lexical term statistics over Lean, not of the
    corpus as such, which narrows the gap's own diagnosis.
    """
    assert ARMS["lexical"]["best"]["k1"] == 20.0
    assert ARMS["signature_d4"]["best"]["k1"] == 6.0
    assert ARMS["signature_d8"]["best"]["k1"] == 10.0


def test_the_hybrid_arm_ranks_the_full_universe_and_the_signature_arm_does_not():
    """100,853 documents against 100,852 — the like-for-like comparison is the hybrid's.

    A smaller universe makes every rank smaller for a reason unrelated to the representation. The
    difference is one document here, so it changes nothing; the assertion exists so that a future
    run whose key extraction covered materially less cannot be read as a ranking improvement.
    """
    p = D["populations"]
    assert p["premise_documents"] == 100853
    assert p["premise_documents_with_keys"] >= p["premise_documents"] - 5
    assert p["queries_with_keys"] == 1972
    assert p["sweep_queries"] == 500
