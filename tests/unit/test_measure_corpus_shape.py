"""What corpus_v2 actually looks like — the distributions the build never reported.

`BuildStats` counts what a budget REJECTED (`n_over_ly`, `n_over_lt`, `premise_truncated`) and no
committed artifact says what the distribution behind those budgets is. So `Ly = 384` has been the
decoder's sequence length for the whole project on the strength of one tail statement — "0.69% of
proofs exceed it" — which says nothing about the body.

The body is the finding: **the median proof is 11 tokens and the mean is 25.59, so 93.3% of every
proof sequence the decoder scores is `<pad>`.**

Each test below is a claim with its arithmetic inline, and where a figure already exists in a gap
ledger the test asserts BOTH, so the new instrument is cross-checked against the old record rather
than merely believed.
"""

from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
DOC = json.loads((REPO / "tests" / "fixtures" / "corpus_shape.json").read_text(encoding="utf-8"))


def test_the_proof_sequence_the_decoder_scores_is_overwhelmingly_pad():
    """The headline, and the number every throughput figure in §5.4 is silently a function of.

    `Ly = 384`, mean live length 25.59. The decoder therefore spends 93.3% of its positions on
    `<pad>` — and unlike the premise slots, where the GPU KB already prices the waste at ~35% of
    training FLOPs, nothing in the repo had measured this side at all.

    p50 = 11 is the part that makes it a distribution rather than a mean: half of mathlib's proofs
    in this corpus are eleven tokens or fewer, which is `rfl`, `simp`, or a one-term application.
    """
    p = DOC["proof"]
    assert DOC["geometry"]["ly"] == 384 and p["cap"] == 384
    assert p["mean"] == 25.58727104897426
    assert p["p50"] == 11.0 and p["p90"] == 63.0 and p["p99"] == 233.0
    assert p["max"] == 384
    assert abs(p["live_frac_of_cap"] - 0.0666) < 0.0005
    # the statement side is four times denser, which is why Lt = 128 is not the same kind of choice
    t = DOC["target"]
    assert t["mean"] == 32.46596589848369
    assert t["live_frac_of_cap"] > 3.5 * p["live_frac_of_cap"]


def test_the_ly_ladder_prices_a_budget_against_the_distribution_rather_than_a_tail_bound():
    """Reported, and it decides nothing — `Ly` is a schema field and moving it changes `corpus_id`.

    What it makes visible: `Ly = 256` costs 0.74% of proofs for a third of the decoder sequence, and
    `Ly = 192` costs 1.61% for half. Whether that trade is worth taking is a post-R4 question by the
    same rule as every other corpus change; what was missing was the ability to ask it.
    """
    ladder = {d["ly"]: d for d in DOC["ly_ladder"]}
    assert ladder[384]["frac_truncated"] == 0.0
    assert abs(ladder[256]["frac_truncated"] - 0.00741) < 1e-4
    assert abs(ladder[192]["frac_truncated"] - 0.01608) < 1e-4
    assert abs(ladder[128]["frac_truncated"] - 0.03647) < 1e-4
    # monotone: a shorter budget can only truncate more
    fracs = [ladder[k]["frac_truncated"] for k in sorted(ladder)]
    assert fracs == sorted(fracs, reverse=True)


def test_the_zero_gold_stratum_reproduces_the_figure_gap_runs_006_pre_registered():
    """A cross-check, not a restatement: two independent passes over the same corpus.

    GAP-RUNS-006 measured 60,746 of 192,836 rows with no gold slot and `[S17.thresholds]`
    pre-registered `pass1_zero_gold_frac_report_only = 0.3150` from it. This pass counts empty
    groups in `premise_len`'s offsets and gets the same rows. If these ever disagree, one of the two
    is reading a different corpus.
    """
    s = DOC["strata"]
    assert DOC["n_examples"] == 192836
    assert s["zero_gold_rows"] == 60746
    assert round(s["zero_gold_frac"], 4) == 0.3150
    assert s["has_gold_rows"] == 132090
    assert s["zero_gold_rows"] + s["has_gold_rows"] == DOC["n_examples"]


def test_the_gold_slot_count_and_the_lp_truncation_reproduce_gap_m4_002():
    """The count that caught a bug in this very tool, which is why it is pinned twice.

    GAP-M4-002 carries 429,538 gold slots and 13,801 at the `Lp` cap over 11,308 rows. The first
    draft of `corpus_shape.py` used `np.add.reduceat` for the per-row count and reported 13,717 —
    `reduceat` mishandles empty groups, and 31.5% of this corpus's rows are empty in `premise_len`.
    The differenced cumulative sum agrees with the ledger. **The old record is what found the new
    instrument's defect**, which is the direction this project's cross-checks are supposed to work.
    """
    assert DOC["strata"]["total_gold_slots"] == 429538
    tr = DOC["truncation"]
    assert tr["slots_at_lp_cap"] == 13801
    assert tr["rows_with_a_truncated_slot"] == 11308
    assert round(tr["frac_of_has_gold_rows"], 5) == round(11308 / 132090, 5)
    # SLOTS and ROWS are different quantities and the builder's committed row counts slots
    assert tr["slots_at_lp_cap"] != tr["rows_with_a_truncated_slot"]


def test_the_measured_shard_is_the_one_both_r4_arms_trained_on():
    """A distribution measured on a different corpus would be a fact about nothing in flight."""
    assert DOC["shard"] == "corpus_v2"
    assert DOC["corpus_id"].startswith("9831f3a0501bc66a")
    g = DOC["geometry"]
    assert (g["lt"], g["ly"], g["lp"], g["k_max"], g["vocab_size"]) == (128, 384, 80, 64, 16384)
    assert g["name_lp"] == 8


def test_the_premise_slot_is_denser_than_the_proof_and_that_asymmetry_is_the_packing_case():
    """Both sides waste, and they waste differently — which is why one number cannot cover them.

    A premise slot's REST is capped at `Lp - NAME_LP = 72` and averages 23.39, so 32.5% live. The
    proof is 6.7% live. `references/gpu/notes/optimizations.md` prices packing at 1.866x from the
    premise side alone; the proof side is four times emptier and is not in that estimate.
    """
    r = DOC["premise_rest"]
    assert r["cap"] == 72 and r["n"] == 429538
    assert abs(r["live_frac_of_cap"] - 0.3249) < 0.001
    assert r["live_frac_of_cap"] > 4 * DOC["proof"]["live_frac_of_cap"]
