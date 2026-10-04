"""`[S43f]`'s headline population (`tests/fixtures/eval_populations_v5e.json`), pinned and re-derived.

The rule (`scmd.eval.v5e_population`): the view's held-out rows (test-side in at least one split),
stratified by family in the pool's own proportions (largest remainder), drawn with
`random.Random(20261004)`. The `cpu` tests check the committed fixture against itself and the rule
on synthetic pools; the `measure` test re-derives the fixture from the view it names and fails if a
single name moved — the S15 gold-oracle lesson (`test_eval_populations.py`) for the v5e population.

UNTIL THE ORCHESTRATOR COMMITS THE FINAL DRAW the fixture is `final: false`: it was drawn on the
build-5 symbols-stage view (`v5e-ml-b5`), not on the encode-stage view the arms train on, and
`[S43f]`'s `eval.s43f_population_sha` row refuses a non-final population.
"""
from __future__ import annotations

import json
import os
from collections import Counter
from pathlib import Path

import pytest

from scmd.eval import v5e_population as P

REPO = Path(__file__).resolve().parents[2]
FIXTURE = REPO / P.FIXTURE


@pytest.fixture(scope="module")
def doc():
    return P.load_fixture(FIXTURE)


@pytest.mark.cpu_int
def test_the_fixture_is_the_rule_s_shape(doc):
    e = doc["populations"]["test1000"]
    assert e["n"] == P.POPULATION_N == len(e["names"]) == len(set(e["names"])) == len(e["const_ids"])
    assert e["names"] == sorted(e["names"])
    assert e["seed"] == P.POPULATION_SEED == 20261004
    assert e["names_sha256"] == P.names_sha(e["names"])
    pool = {f: e["by_family"][f]["pool"] for f in P.FAMILIES}
    assert {f: e["by_family"][f]["drawn"] for f in P.FAMILIES} == P.quotas(pool, e["n"])
    assert sum(pool.values()) == e["n_pool"] <= e["n_view_rows"]
    assert len(e["database_id"]) == len(e["view_id"]) == 64
    assert isinstance(doc["final"], bool)


@pytest.mark.cpu_int
def test_heldout600_continuity_is_reported_against_the_frozen_names(doc):
    c = doc["heldout600_continuity"]
    pops = json.loads((REPO / "tests/fixtures/eval_populations.json").read_text())["populations"]
    assert c["n_heldout600"] == len(pops["heldout600"]["names"]) == 600
    assert c["in_view"] == c["test_side"] + c["train_side"]
    assert c["in_view"] + c["not_in_view"] == 600
    assert 0 <= c["in_test1000"] <= c["test_side"]
    assert set(c["train_side_names"]) <= set(pops["heldout600"]["names"])


def test_quotas_are_the_largest_remainder_and_sum_to_n():
    assert P.quotas({"print": 14655, "term": 3808}, 1000) == {"print": 794, "term": 206}
    assert P.quotas({"print": 1, "term": 1}, 1) == {"print": 1, "term": 0}   # ties to the earlier
    assert P.quotas({"print": 5, "term": 0}, 5) == {"print": 5, "term": 0}
    assert P.quotas({"print": 3, "term": 7}, 4) == {"print": 1, "term": 3}   # 1.2 / 2.8: term's remainder
    for a, b, n in ((3, 7, 4), (10, 1, 7), (999, 1, 10)):
        q = P.quotas({"print": a, "term": b}, n)
        assert sum(q.values()) == n and q["print"] <= a and q["term"] <= b
    with pytest.raises(P.PopulationError):
        P.quotas({"print": 2, "term": 1}, 4)


def test_the_draw_is_a_function_of_the_pool_and_the_seed_alone():
    pool = {"print": [f"p{i}" for i in range(300)], "term": [f"t{i}" for i in range(100)]}
    a = P.stratified_draw(pool, 40, 20261004)
    shuffled = {f: list(reversed(v)) for f, v in pool.items()}
    assert P.stratified_draw(shuffled, 40, 20261004) == a
    assert [len(a[f]) for f in P.FAMILIES] == [30, 10]
    assert P.stratified_draw(pool, 40, 1) != a
    with pytest.raises(P.PopulationError):
        P.stratified_draw({"print": ["x", "x"], "term": []}, 1, 0)


def test_a_view_s_train_rows_never_enter_the_pool(tmp_path):
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from test_train_v5e import build_view

    root = build_view(tmp_path / "v")
    rows = P.view_rows(root)
    d = P.draw_population(root, n=4, seed=3)
    test = {r["key"] for r in rows if P.held_out(r)}
    assert set(d["test1000"]["names"]) <= test and len(d["test1000"]["names"]) == 4
    fam = Counter(r["family"] for r in rows if P.held_out(r))
    assert d["test1000"]["by_family"] == {f: {"pool": fam[f], "drawn": P.quotas(fam, 4)[f]}
                                          for f in P.FAMILIES}


@pytest.mark.measure
def test_the_fixture_re_derives_from_the_view_it_names(doc):
    """A FAILURE HERE IS NOT A STALE FIXTURE: the population moved, and every figure keyed to it
    must be re-derived before the fixture is updated."""
    e = doc["populations"]["test1000"]
    root = Path(os.environ.get("SCMD_V5E_POPULATION_VIEW",
                               f"/data/scmd/scratch/v5e/view/{e['view_dir_name']}"))
    assert (root / "manifest.json").is_file(), f"{root}: set SCMD_V5E_POPULATION_VIEW"
    pops = json.loads((REPO / "tests/fixtures/eval_populations.json").read_text())["populations"]
    d = P.draw_population(root, n=e["n"], seed=e["seed"], heldout600=pops["heldout600"]["names"])
    assert d["test1000"] == e
    assert d["heldout600_continuity"] == doc["heldout600_continuity"]
