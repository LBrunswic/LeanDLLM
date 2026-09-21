"""Premise ranking in the information state the MODEL is actually in. Pinned.

`tests/fixtures/signature_ranking_modelview.json`, from
`tools/measure/signature_ranking.py --modelview`. Report-only: no gate moves, nothing is adopted,
and GAP-M2-002's re-decision against verified pass@1 remains owed. The arms and the direction were
pre-registered in the producing script's docstring before the run (WR-20), with the already-known
full-name results stated there so this could not be presented as a first look.

THE SETUP, in one paragraph. `opaque_names` is the DEFAULT since S8b: slot names come from a
65,536-name randomised pool, and the shard's `premise` array is REST-ONLY. But `scmd/data/bm25.py`
builds the `retrieval-hard` tier's documents as `name : type` with the REAL mathlib name, on a
docstring claim that the name "is evidence the model has too". It is not. These arms measure what
that costs.
"""
from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
D = json.loads((REPO / "tests" / "fixtures" / "signature_ranking_modelview.json")
               .read_text(encoding="utf-8"))
ARMS = D["arms"]

FULL = ARMS["lexical"]["best"]["mean_rank"]
REST = ARMS["lexical_rest"]["best"]["mean_rank"]
SLOT = ARMS["lexical_slot"]["best"]["mean_rank"]
HYB = ARMS["hybrid_rest_d8"]["best"]["mean_rank"]


def test_the_control_reproduces_and_licenses_the_rest():
    """8698.15 / -21.8217, to the digit, through the same estimator as every arm."""
    c = D["control_check"]
    assert c["measured_mean_rank"] == 8698.15
    assert c["measured_gap"] == -21.8217
    assert c["reproduces"] is True


def test_the_real_name_is_worth_half_the_lexical_retrievers_performance():
    """8698.15 -> 12944.88 when the document is what the shard carries. 48.8% worse.

    Independently corroborated on the term side over the same 100,853-premise universe: the name is
    16.63% of term occurrences and 22.55% of DISTINCT terms, the higher share because
    `statement_terms` explodes `Nat.succ_le_iff` into whole + dot-components + word-fragments, which
    are high-idf by construction. The tier ranks with a fifth of its vocabulary that the model is
    structurally denied, and it is the rare, discriminative fifth.
    """
    assert REST == 12944.88
    assert (REST - FULL) / FULL > 0.48
    lex, rest = ARMS["lexical"]["best"], ARMS["lexical_rest"]["best"]
    assert rest["recall_at_10"] < 0.62 * lex["recall_at_10"], "the head loses more than the tail"
    assert rest["recall_at_64"] < 0.75 * lex["recall_at_64"]


def test_the_randomised_slot_name_actively_hurts_retrieval():
    """14147.60 against rest-only's 12944.88 — the pool name costs a further 9.3%.

    NOT neutral noise. `names.VOCAB` is the 245 most-cited lowercase fragments of mathlib's own
    cited names (`scmd/data/names.py:95-120`), so a drawn name like `add_le_comm'` carries real
    mathlib words that spuriously match a query mentioning `add` or `le`. A randomised name is a
    random draw from the QUERY's own vocabulary, which is worse for a lexical retriever than no name
    at all. The corollary for the model is the load-bearing one: ~3.08 tokens of every slot are
    not merely uninformative, they are actively misleading, and the model has to learn to ignore
    them.
    """
    assert SLOT == 14147.6
    assert SLOT > REST, "a random name from the corpus's own vocabulary is not neutral"
    assert (SLOT - REST) / REST > 0.09


def test_the_typed_channel_is_worth_nearly_three_times_more_in_the_models_view():
    """13.81% in the model view against 4.91% in the full view, at the same depth-8 encoding.

    This is the finding the pass was run for. Same encoding, same estimator, same population — only
    the document representation differs, and the typed channel is 2.8x more valuable where the model
    actually lives than in the comparison that gave lexical a name it never sees.
    """
    model_gain = (REST - HYB) / REST
    full_gain = (8698.15 - 8270.93) / 8698.15          # hybrid_d8 in the full-view fixture
    assert abs(model_gain - 0.1381) < 0.001
    assert abs(full_gain - 0.0491) < 0.001
    assert model_gain / full_gain > 2.5


def test_the_pre_registered_direction_is_only_partly_met_and_that_is_recorded_as_such():
    """Recovery is 42.1% of the degradation, and the declared word was "most".

    The pre-registration said: *"if `lexical_rest` degrades materially and `hybrid_rest_d8` recovers
    MOST of that degradation, the channel is worth building."* The first limb holds (48.8%). The
    second does NOT on the primary objective — 1787.68 of 4246.73 is 42.1%, which is a substantial
    minority and not "most". It DOES hold on recall@10 (62.5% recovered).

    This test exists so the shortfall cannot be quietly rounded up later. The honest summary is that
    the typed channel recovers a large minority of what removing the name costs, and is worth
    materially more in the model's view than in the full view — not that it replaces the name.
    """
    degradation = REST - FULL
    recovery = REST - HYB
    assert 0.40 < recovery / degradation < 0.45
    assert recovery / degradation < 0.5, "'most' would be >0.5; it is not, and the doc says so"

    lex, rest, hyb = (ARMS[k]["best"] for k in ("lexical", "lexical_rest", "hybrid_rest_d8"))
    r10 = (hyb["recall_at_10"] - rest["recall_at_10"]) / (lex["recall_at_10"] - rest["recall_at_10"])
    assert r10 > 0.60, "the head recovers more than the mean rank does"


def test_the_gap_widens_negative_in_the_model_view_too():
    """-23.7554 -> -30.6495. Harder distractors, the direction §7.1 wants of the tier."""
    assert ARMS["lexical_rest"]["discriminability"]["gap"] == -23.7554
    assert ARMS["hybrid_rest_d8"]["discriminability"]["gap"] < -30.0


def test_the_name_pool_is_the_real_one():
    """65,536 names banned against the whole 488,820-name public table.

    A pool built against nothing would collide with real constants and the slot arm would be
    measuring names that could not ship. `[S7b].name_collision_max = 0` is the gate this mirrors.
    """
    p = D["name_pool"]
    assert p["pool_size"] == 65536
    assert p["public_names_banned"] == 488820
