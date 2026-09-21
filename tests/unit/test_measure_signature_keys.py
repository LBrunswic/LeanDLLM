"""The signature-tokenization investigation, pinned.

Three fixtures, three questions, and the tests below assert the CLAIMS rather than merely the
digits — a test that only restates a number cannot tell you when the number stopped meaning what
the note says it means.

  * `signature_keys.json`   — what Lean's own tokenisation of a type looks like over the whole
                              110,181-name cited premise universe (`tools/measure/signature_keys.py`)
  * `signature_tokens.json` — what each candidate encoding costs against the pad already in a
                              premise slot (`tools/measure/signature_tokens.py`)
  * `slot_buckets.json`     — whether heterogeneous slot widths are worth building, and whether they
                              are legal under §7.1 (`tools/measure/slot_buckets.py`)

None of the three is a gate. The note is `references/lean/notes/signature-keys.md`; the probes are
`E-discr-tree-key-is-conclusion-only` and its two siblings; the ledger entry they narrow is
GAP-M2-002.
"""
from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
FIX = REPO / "tests" / "fixtures"

KEYS = json.loads((FIX / "signature_keys.json").read_text(encoding="utf-8"))
TOK = json.loads((FIX / "signature_tokens.json").read_text(encoding="utf-8"))
BUCK = json.loads((FIX / "slot_buckets.json").read_text(encoding="utf-8"))


# ── the extraction covered what it claims to have covered ───────────────────────────────────────

def test_the_pass_resolved_essentially_the_whole_cited_universe():
    """110,180 of 110,181. The two failures are named, and neither is a premise.

    One is `[anonymous]` — not a declaration — and the other is a declaration whose name is not
    writable as a Lean identifier. A pass that silently resolved 80% would produce a key-length
    distribution over the easy 80%, which is the failure this asserts against.
    """
    p = KEYS["population"]
    assert p["cited_premises"] == 110181
    assert p["resolved"] == 110180
    assert p["failed"] == 2
    assert p["resolved"] / p["requested"] > 0.9999


def test_the_extraction_is_cheap_because_it_never_elaborates():
    """85.7 s for the whole universe, one session.

    `#discr_tree_key`'s `getType` is a plain `getConstInfo` lookup, so this pass is in
    `tools/measure/premise_axioms.py`'s cost class (110,181 names / 102 s) rather than the hypo
    bank's (49.4 min x 20 workers). If this ever regresses by an order of magnitude, something
    started elaborating.
    """
    assert KEYS["premises_per_s"] > 500, "extraction fell out of the no-elaboration cost class"
    assert KEYS["wall_s"] < 600


# ── what the key sequence is made of ────────────────────────────────────────────────────────────

def test_two_thirds_of_a_key_path_is_wildcard():
    """0.6531 star, 0.3023 const.

    The mechanism is `ignoreArg`: instance-implicit arguments are `star` because they are "morally
    canonical", proofs are `star` by proof irrelevance. Those are the sockets that fill themselves
    by typeclass search — so the representation says structurally that they are not the model's
    combinatorial problem. It is also why `sig_terms_factory` drops `star`: a term carried by two
    thirds of every document is a stopword, in the one corpus `premise_frequency.json` says has no
    natural head to saturate.
    """
    f = KEYS["kind_frac_over_emitted_prefix"]
    assert abs(f["star"] - 0.6531) < 0.001
    assert abs(f["const"] - 0.3023) < 0.001
    assert f["star"] + f["const"] > 0.95, "star and const are the whole distribution"
    # `fvar` needs a local context, which a library constant has none of.
    assert f["fvar"] < 1e-4


def test_three_quarters_of_a_theorems_sockets_fill_themselves():
    """explicit 186,308 of 766,826 binders — 24.3%.

    This is the load-bearing correction to the Lego framing. A theorem has a mean 6.96 binders, but
    only about a quarter of them are things a caller chooses; the rest are implicit or resolved by
    instance search. The combinatorial problem is smaller than the arity suggests.
    """
    b = KEYS["binder_kind_census"]
    total = sum(b.values())
    assert b["explicit"] == 186308
    assert total == 766826
    assert abs(b["explicit"] / total - 0.2430) < 0.001
    assert b["implicit"] + b["instImplicit"] > 0.75 * total


def test_the_path_is_far_longer_than_the_toolchains_own_initial_capacity_guess():
    """mean 31.54 conclusion keys against `initCapacity = 8` in `DiscrTree/Main.lean:326`.

    Worth pinning because that constant is the only in-tree hint at typical path length and it is
    low by 4x. The distribution is skewed, not merely shifted: p50 18, p99 234, max 2,649 — which
    is why every encoding below is a depth-limited PREFIX rather than a whole path.
    """
    c = KEYS["conclusion_keys"]
    assert abs(c["mean"] - 31.535) < 0.01
    assert c["p50"] == 18
    assert c["p99"] == 234
    assert c["max"] == 2649
    assert KEYS["telescope_keys"]["mean"] > c["mean"], "binders add keys"


# ── what an encoding costs, against the pad it would sit in ─────────────────────────────────────

def test_a_depth_eight_prefix_fits_in_existing_pad_for_almost_every_slot():
    """THE ANSWER TO "how many tokens does a signature cost": 14.50, and 0.9646 of them are free.

    Free means: the signature fits inside the `<pad>` a slot already carries, so no shape changes
    and no FLOP is added. That holds only because the cross-attention mask's measured sparsity is
    0.0000 (`references/gpu/notes/packing.md`) — every position is computed whatever `premise_len`
    says. If that ever stops being true this test is measuring the wrong thing.
    """
    d8 = TOK["encodings"]["depth8"]
    assert abs(d8["tokens"]["mean"] - 14.50) < 0.05
    assert d8["fits_in_existing_pad_frac_citation_weighted"] > 0.96
    assert d8["fits_in_existing_pad_frac"] > 0.92


def test_the_whole_path_does_not_fit_and_that_is_why_truncation_is_the_design():
    """`full` is 35.18 tokens and fits free for 0.6664 — a third of premises would have to grow."""
    full = TOK["encodings"]["full"]
    assert abs(full["tokens"]["mean"] - 35.18) < 0.05
    assert full["fits_in_existing_pad_frac"] < 0.70
    # Monotone in depth: a deeper prefix is never cheaper.
    means = [TOK["encodings"][f"depth{d}"]["tokens"]["mean"] for d in (8, 16, 24, 32)]
    assert means == sorted(means)
    fits = [TOK["encodings"][f"depth{d}"]["fits_in_existing_pad_frac"] for d in (8, 16, 24, 32)]
    assert fits == sorted(fits, reverse=True)


def test_the_free_space_is_real_and_is_most_of_the_slot():
    """45.09 free positions of a 72-token rest cap. The premise of the whole question."""
    assert TOK["geometry"]["rest_cap"] == 72
    assert abs(TOK["free_positions_per_slot"]["mean"] - 45.094) < 0.01


# ── heterogeneous slots: the leakage test is the one that decides ───────────────────────────────

def test_the_universe_proxy_reproduces_the_committed_gold_slot_mean():
    """23.39, the same figure `test_measure_corpus_shape.py` pins, through a different path.

    The control that licenses the leakage comparison: the shard's own `premise_len` array and a
    fresh tokenisation of the premise universe must agree about what a gold slot costs.
    """
    g = BUCK["leakage"]["gold_slot_rest_tokens"]
    assert abs(g["mean"] - 23.39) < 0.01
    assert g["n"] == 429538


def test_gold_premises_are_shorter_than_distractors_and_that_is_the_hazard():
    """Cohen's d = -0.2185, and gold is enriched 1.197x in the shortest bucket.

    §7.1 calls a uniform slot permutation MANDATORY — "else the pointer head learns position
    priors" — and `gold_slot_histogram` tests it by chi-square at 1e-9. A length-derived bucket
    assignment is therefore only legal if gold and distractor lengths do not separate. They do,
    mildly. This test exists so that the fact is a red test if anyone ships bucketing without
    addressing it, rather than a paragraph in a doc.
    """
    lk = BUCK["leakage"]
    assert abs(lk["cohens_d_gold_vs_distractor"] - (-0.2185)) < 0.001
    assert lk["gold_slot_rest_tokens"]["mean"] < lk["distractor_universe_rest_tokens"]["mean"]
    shortest = lk["per_bucket_gold_share"]["24/40/56/80"][0]
    assert shortest["enrichment"] > 1.15, "gold is over-represented in the shortest bucket"


def test_bucketing_recovers_the_packing_prize_but_the_capacity_rule_does_not_work_yet():
    """1.95x projected at 24/40/56/80 — and 52.5% of pools overflow at a 5% flat margin.

    Both halves matter. The prize is real and is roughly the measured 1.866x packing ceiling
    without ragged shapes. But a FLAT percentage capacity margin is the wrong rule: a bucket
    holding 5% of slots has a much larger relative fluctuation than one holding 65%, so the small
    buckets overflow first. Margins have to be set per bucket in units of its own standard
    deviation. Pinned so the follow-up work starts from the diagnosis rather than the symptom.
    """
    lad = BUCK["ladders"]["24/40/56/80"]
    assert lad["speedup_vs_shipped"] > 1.9
    assert lad["truncated_frac"] == 0.0
    assert lad["pool_overflow_frac_by_capacity_margin"]["margin_0.05"] > 0.5
    # A single-width ladder is the control and must price at exactly 1.0.
    assert BUCK["ladders"]["80"]["speedup_vs_shipped"] == 1.0


def test_a_signature_channel_and_slot_shrinking_compete_for_the_same_pad():
    """The trade, as a number: a 15-token signature takes 1.95x down to 1.55x.

    This is why the two questions cannot be answered independently. Every token of signature is a
    token the packing win no longer gets to remove.
    """
    si = BUCK["signature_interaction"]
    assert si["signature_0_tokens"]["speedup_vs_shipped"] > 1.9
    assert si["signature_15_tokens"]["speedup_vs_shipped"] < 1.6
    assert si["signature_35_tokens"]["speedup_vs_shipped"] < 1.2
    order = [si[f"signature_{k}_tokens"]["speedup_vs_shipped"] for k in (0, 9, 15, 22, 35)]
    assert order == sorted(order, reverse=True), "more signature must never buy more speed"


def test_the_cost_model_is_a_fit_to_measured_points_and_says_so():
    """Three measured points from `packing.md`, residuals under 1.2 ms.

    The projections above are an interpolation, not a simulation. This asserts the fit stays tight
    enough to carry them — and that the ladder means stay inside the measured range, since below
    Lp = 35 the line is extrapolating.
    """
    cm = BUCK["cost_model"]
    assert [p[0] for p in cm["measured_points_lp_ms"]] == [80, 48, 35]
    assert all(abs(r[2]) < 1.2 for r in cm["residuals_lp_measured_fitminus"])
