"""The DiscrTree-NATIVE retrieval experiment. Pinned, and it is a negative result.

`tests/fixtures/signature_match.json`, from `tools/measure/signature_match.py`. Report-only.

WHY IT MATTERS THAT THIS ONE IS NEGATIVE. `signature_ranking.py` measured `DiscrTree` keys as a bag
of BM25 terms and found them 3.2x worse than lexical alone, and its own write-up bounded that result
carefully: a `DiscrTree` is a prefix trie with unification semantics, a term bag discards that
structure, so the finding bounded THE ENCODING and was explicitly not evidence about typed premise
retrieval. This pass removes that hedge — it builds the real trie and calls the real `getMatch`,
the same call `exact?` and `simp` make — and the conclusion survives.

The metric was declared before the run because a trie returns a SET rather than a ranking, so
mean-rank could not be reused.
"""
from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
D = json.loads((REPO / "tests" / "fixtures" / "signature_match.json").read_text(encoding="utf-8"))
CONCL, TELE = D["conclusion"], D["telescope"]

#: The premise universe both retrievers rank over.
UNIVERSE = 100853


def test_the_pass_ran_to_completion_and_the_guard_that_proves_it():
    """490 of 500 targets, zero Lean errors, all 100,853 premises inserted.

    THE FAILURE THIS GUARDS AGAINST ALREADY HAPPENED. At Lean's default 200,000 heartbeats — which
    are per-COMMAND, and this whole pass is one command — the `#eval` died at `whnf` after 193 of
    500 targets and still printed a perfectly well-formed result for the prefix that ran
    (gold_in_match 0.0599 / 0.1027, within a few points of the true figures). Nothing about the
    output said it was partial. `set_option maxHeartbeats 0` is the fix and `lean_errors` is the
    detector; both are load-bearing, and a future regression to a truncated run must be a red test
    rather than a plausible number.
    """
    p = D["population"]
    assert p["premises_inserted"] == p["premises_offered"] == UNIVERSE
    assert p["targets_answered"] == 490
    assert p["answered_frac"] > 0.97
    assert D["lean_errors"] == [], f"the Lean pass errored: {D['lean_errors']}"


def test_a_discrimination_tree_narrows_the_universe_by_a_lot():
    """1,359 candidates from 100,853 on the conclusion query — a 74x reduction.

    The trie works as designed. This is the half of the result that is positive, and it is stated
    first so the negative half below cannot be read as "the mechanism is broken".
    """
    assert UNIVERSE / CONCL["match_set_size"]["mean"] > 70
    assert UNIVERSE / TELE["match_set_size"]["mean"] > 35


def test_but_the_candidate_set_never_fits_BASE_and_that_is_decisive():
    """ZERO of 466 scorable targets return a set of 64 or fewer.

    `K_MAX = 64`. The pre-registered like-for-like against BM25's recall@64 was "(a) restricted to
    targets whose match set is <= 64" — and that cell is EMPTY, for both queries. A retriever that
    cannot produce a `BASE`-sized candidate set for a single target out of 466 is not a premise
    selector for this architecture, whatever its recall.
    """
    assert CONCL["at_most_64"]["n_targets"] == 0
    assert TELE["at_most_64"]["n_targets"] == 0
    assert CONCL["match_set_size"]["p50"] > 1000, "even the median target is far above K_MAX"


def test_and_bm25_gets_six_times_the_gold_from_forty_times_fewer_candidates():
    """BM25: 0.4095 of gold in 64 candidates. DiscrTree: 0.1214 in 2,556.

    The comparison the pass exists to make, and it is not close. On the telescope query — the one
    that corresponds to premise selection rather than to `exact?`'s single-step question — the trie
    reaches 12.1% of gold dependencies while returning 40x more candidates than BM25 needs to reach
    41.0%.
    """
    assert TELE["gold_in_match_frac"] == 0.121392
    assert CONCL["gold_in_match_frac"] == 0.070318
    bm25 = D["anchor"]["bm25_recall_at_64"]
    assert bm25 / TELE["gold_in_match_frac"] > 3.0
    assert TELE["match_set_size"]["mean"] / 64 > 35


def test_the_telescope_query_beats_the_conclusion_query_as_predicted():
    """0.1214 against 0.0703 — the direction was declared before the run.

    `getMatch` on a conclusion asks "which single lemma closes this goal", which is `exact?`'s
    question and not premise selection's: a multi-step proof cites premises that never match the
    final goal. The telescope union was declared alongside it precisely so the conclusion figure
    could not be reported alone as if it were the method's best showing.
    """
    assert TELE["gold_in_match_frac"] > CONCL["gold_in_match_frac"]
    assert TELE["gold_in_match_frac_macro"] > CONCL["gold_in_match_frac_macro"]


def test_what_this_licenses_and_what_it_does_not():
    """The signature is not a retriever. That is compatible with it being a useful CHANNEL.

    Both encodings now agree — bag-of-terms (3.2x worse than lexical) and native trie (6x less gold
    from 40x more candidates). What neither refutes is the hybrid result, where typed terms ADDED to
    a lexical document improve every reported metric and are worth 13.81% in the model's own
    information state. The claim the project may make from this work is "complementary channel",
    never "replacement retriever", and this test is where that distinction is written down.
    """
    # Macro-averaging (per target) is kinder than micro (per gold dep) and still does not rescue it.
    assert TELE["gold_in_match_frac_macro"] < 0.20
    assert D["anchor"]["bm25_recall_at_10"] > CONCL["gold_in_match_frac"], (
        "BM25's TOP TEN alone finds more gold than the trie's 1,359-candidate set")
