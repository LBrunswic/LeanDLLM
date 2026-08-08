"""Is a held-out row a near-duplicate of a row the model trained on? The control for the curve.

`tools/measure/heldout_loss.py` publishes a held-out loss curve, and a curve over a contaminated
population means something other than generalisation. This is its control, kept as a separate pass
so that neither can quietly define the other.

**It is not the check the build runs.** `cmd_build` calls `near_duplicate_pairs(splits[0], ...)` —
the `file` split alone, against that split's own train side. So `temporal` and `novel_premises`,
which are 63% of the held-out population, had never been checked at all; and the train side the
build compares against is larger than the set the arms actually saw, because `ShardSource` trains on
the three-way intersection.
"""

from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
FIX = REPO / "tests" / "fixtures"
DOC = json.loads((FIX / "holdout_contamination.json").read_text(encoding="utf-8"))
SHAPE = json.loads((FIX / "corpus_shape.json").read_text(encoding="utf-8"))


def test_the_instrument_reproduces_the_builds_own_committed_figure():
    """Asserted BEFORE any finding is read off this fixture, because it validates the pass.

    `shard.near_dup_frac = 0.002648` is what `cmd_build` measured over the `file` split and what
    `reports/` carries. This pass re-measures it through the same `near_duplicate_pairs` and the
    same `target_text` but against the THREE-WAY train intersection — a strictly SMALLER train side,
    which can only find fewer twins — and gets the identical 26 / 9,817.

    That the count is unchanged under a smaller train side is itself informative: the twins are
    robustly inside the intersection rather than sitting in the ~14k rows the file split calls
    train and the arms never saw.
    """
    f = DOC["populations"]["file"]
    assert f["n_checked"] == 9817
    assert f["n_near_dup"] == 26
    assert round(f["frac"], 6) == 0.002648
    assert DOC["threshold"] == 0.9


def test_the_held_out_population_the_curve_is_computed_over_is_uncontaminated():
    """The finding, and the reason the pass exists. 0.37% is not a caveat on the curve.

    89 of 24,029 held-out rows have a Jaccard >= 0.9 near-twin in the 168,807 rows the model saw.
    A falling held-out loss over this population is generalisation and not recall of a twin.
    """
    u = DOC["populations"]["union"]
    assert u["n_checked"] == 24029
    assert u["n_near_dup"] == 89
    assert u["frac"] < 0.005, "a contaminated hold-out makes the curve mean something else"
    assert round(u["frac"], 6) == 0.003704
    assert u["n_checked"] == SHAPE["n_examples"] - DOC["train_universe_rows"]


def test_novel_premises_is_twice_as_contaminated_as_file_and_had_never_been_checked():
    """A finding that only exists because the build checks one split of three.

    `novel_premises` carries 0.5809% against `file`'s 0.2648% — 2.19x — and it is the split R4's
    condition 3 is read on. `temporal` is the cleanest at 0.1241%. None of the three had a number
    for the two non-`file` splits before this pass.

    Still an order of magnitude below anything that would trouble a curve; recorded because the
    ordering is not what a reader would guess and because the split with the most contamination is
    the one the gate treats as hardest.
    """
    p = DOC["populations"]
    assert round(p["novel_premises"]["frac"], 6) == 0.005809
    assert round(p["temporal"]["frac"], 6) == 0.001241
    assert p["novel_premises"]["frac"] > 2.0 * p["file"]["frac"]
    assert p["temporal"]["frac"] < p["file"]["frac"] < p["novel_premises"]["frac"]
    # the three test sides overlap, so their counts do not sum to the union's
    assert sum(p[s]["n_near_dup"] for s in ("file", "temporal", "novel_premises")) >= p["union"]["n_near_dup"]


def test_the_train_universe_is_the_three_way_intersection_and_carries_gap_m2_013s_nine_duplicates():
    """Two facts in one arithmetic, and the second was not being looked for.

    168,807 rows is `split_indices(side="train")` over all three splits — the set
    `ShardSource.universe_for` hands the loop, 12.46% held out rather than the ~5% one split
    suggests. It resolves to 168,798 distinct NAMES, and the difference is exactly **9**: GAP-M2-013's
    duplicated declaration names, arrived at from a direction that was not looking for them.
    """
    assert DOC["train_universe_rows"] == 168807
    assert DOC["train_universe_names"] == 168798
    assert DOC["train_universe_rows"] - DOC["train_universe_names"] == 9
    assert DOC["train_universe_rows"] + DOC["populations"]["union"]["n_rows"] == 192836


def test_the_offenders_are_recorded_by_name_so_a_claimed_repair_can_be_checked():
    """A rate cannot be acted on; a pair can. The worst is a genuine mathematical near-twin.

    `AEMeasurable.const_mul` against `AEMeasurable.mul_const` at 0.9048 — the same theorem with its
    factors swapped, which is exactly what a shingled Jaccard is supposed to catch and exactly what
    an exact-id leakage check cannot.
    """
    off = DOC["populations"]["novel_premises"]["offenders"]
    assert off and all({"test", "train", "jaccard"} <= set(o) for o in off)
    assert all(o["jaccard"] >= DOC["threshold"] for o in off)
    worst = off[0]
    assert worst["test"] == "AEMeasurable.const_mul"
    assert worst["train"] == "AEMeasurable.mul_const"
    assert DOC["differs_from_build"].startswith("cmd_build checks splits[0] only")
