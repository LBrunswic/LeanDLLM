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


# ══ corpus v6 (WP-C): one population per slice, drawn from the view's slice splits ══════════════
def _v6_view(tmp_path):
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from test_train_v5e import build_view

    return build_view(tmp_path / "v6", v6_slices=True)


def test_the_slice_predicate_is_the_views_module_root_rule_and_refuses_an_unmapped_root():
    for mod, sl in (("Mathlib.Order.Basic", "mathlib"), ("Mathlib", "mathlib"), ("P2M.Sol.S_1", "p2m"),
                    ("Definitions.Foo", "p2m"), ("Theorems.Thm_3", "p2m"),
                    ("NavierStokesProof.Core", "ns_euler"), ("EulerProof.Lemma", "ns_euler"),
                    ("NavierStokes.A", "ns_euler"), ("Init.Core", "init"), ("Std.Data.List", "std")):
        assert P.slice_of_module(mod) == sl, mod
    for bad in ("Lean.Elab", "Aesop.Main", "Mathlibx.A", "Initial.A", "StdLib.A", ""):
        with pytest.raises(P.PopulationError, match="maps to no v6 slice"):
            P.slice_of_module(bad)


def test_each_slice_population_is_drawn_from_its_own_split_and_is_independent_of_the_others(tmp_path):
    from scmd.common.schemas import V6_SLICES

    root = _v6_view(tmp_path)
    rows = P.view_rows(root)
    d = P.draw_slice_populations(root, n_per_slice=2, seed=3)
    assert list(d) == list(V6_SLICES)
    for sl, e in d.items():
        own = {r["key"] for r in rows if r["side"][sl] == "test"}
        assert set(e["names"]) <= own and e["n"] == len(e["names"]) == 2 and e["slice"] == sl
        assert all(P.slice_of_module(r["module"]) == sl for r in rows if r["key"] in own)
        assert e["names_sha256"] == P.names_sha(e["names"]) and len(e["const_ids"]) == 2
        assert e["rule"] == P.SLICE_RULE and e["view_id"] == "a" * 64
        P.validate_entry(sl, e)
    # slices are disjoint populations
    allnames = [n for e in d.values() for n in e["names"]]
    assert len(allnames) == len(set(allnames))
    # one slice alone, or a per-slice n map, re-draws that slice identically
    assert P.draw_slice_populations(root, n_per_slice=2, seed=3, slices=("init",))["init"] == d["init"]
    m = P.draw_slice_populations(root, n_per_slice={sl: 1 for sl in V6_SLICES} | {"init": 2}, seed=3)
    assert m["init"] == d["init"] and m["std"]["n"] == 1
    assert P.draw_slice_populations(root, n_per_slice=2, seed=4)["init"] != d["init"]
    with pytest.raises(P.PopulationError, match="cannot draw"):
        P.draw_slice_populations(root, n_per_slice=99, seed=3)
    with pytest.raises(P.PopulationError, match="not v6 slices"):
        P.draw_slice_populations(root, n_per_slice=1, seed=3, slices=("file",))


def test_a_row_filed_in_a_slice_its_module_does_not_belong_to_is_refused(tmp_path):
    root = _v6_view(tmp_path)
    doc = json.loads((root / "splits.json").read_text())
    side = doc["assignment_by_id"]
    # row 5 is mathlib (5 % 5 == 0) and held out there; file it in std instead
    side["1005"]["mathlib"], side["1005"]["std"] = "train", "test"
    (root / "splits.json").write_text(json.dumps(doc))
    with pytest.raises(P.PopulationError, match="module root maps to 'mathlib'"):
        P.draw_slice_populations(root, n_per_slice=1, seed=3)
    for k in side:
        side[k]["std"] = "train"
    (root / "splits.json").write_text(json.dumps(doc))
    with pytest.raises(P.PopulationError, match="slice 'std' has no test-side row"):
        P.draw_slice_populations(root, n_per_slice=1, seed=3)


def test_load_fixture_validates_every_population_and_population_entry_refuses_an_unknown_key(tmp_path):
    root = _v6_view(tmp_path)
    entries = P.draw_slice_populations(root, n_per_slice=2, seed=3)
    doc = P.fixture_doc_slices(entries, final=False)
    assert doc["format"] == P.FORMAT_V6 and set(doc["populations"]) == set(entries)
    f = tmp_path / "pops.json"
    f.write_text(json.dumps(doc))
    loaded = P.load_fixture(f)
    assert P.population_entry(loaded, "init")["names"] == entries["init"]["names"]
    with pytest.raises(P.PopulationError, match="no population 'test1000'"):
        P.population_entry(loaded, "test1000", where="pops.json")
    with pytest.raises(P.PopulationError, match="no population 'file'"):
        P.population_entry(loaded, "file")
    # one tampered slice fails the whole fixture, naming the slice
    bad = json.loads(f.read_text())
    bad["populations"]["std"]["names"][0] = "C_not_there"
    f.write_text(json.dumps(bad))
    with pytest.raises(P.PopulationError, match="'std'"):
        P.load_fixture(f)
    bad = json.loads(json.dumps(doc))
    bad["populations"]["init"]["const_ids"].pop()
    f.write_text(json.dumps(bad))
    with pytest.raises(P.PopulationError, match="const_ids"):
        P.load_fixture(f)
    bad = json.loads(json.dumps(doc))
    bad["format"] = "scmd-v7-population/1"
    f.write_text(json.dumps(bad))
    with pytest.raises(P.PopulationError, match="format"):
        P.load_fixture(f)
    # the committed v5e fixture still loads, and its default key is test1000
    assert P.population_entry(P.load_fixture(FIXTURE))["n"] == P.POPULATION_N
    assert P.DEFAULT_KEY == "test1000"


def test_an_entry_whose_names_do_not_hash_to_its_sha_is_refused(tmp_path):
    """`validate_entry`'s sha check (WP-M X2-08): a sorted, duplicate-free `names` list whose
    `names_sha256` is not its hash — a sha left behind when the names moved, or names edited under a
    committed sha — is refused, alone and through `load_fixture`, naming the population. Every other
    check is kept satisfied, so only the sha can refuse."""
    names = ["A.a", "B.b", "C.c"]
    good = {"names": names, "names_sha256": P.names_sha(names), "n": 3, "const_ids": [1, 2, 3]}
    P.validate_entry("init", good)
    for sha in (P.names_sha(names[:2]), "0" * 64, None):
        bad = {k: v for k, v in good.items() if k != "names_sha256"}
        if sha is not None:
            bad["names_sha256"] = sha
        with pytest.raises(P.PopulationError, match="'init''s names do not hash to the committed sha"):
            P.validate_entry("init", bad, where="pops.json")
    f = tmp_path / "pops.json"
    f.write_text(json.dumps(P.fixture_doc_slices(
        {"init": good, "std": {**good, "names_sha256": P.names_sha(["A.a"])}}, final=False)))
    with pytest.raises(P.PopulationError, match="'std''s names do not hash to the committed sha"):
        P.load_fixture(f)


def test_v5e_population_slices_and_no_heldout600_through_the_cli(tmp_path):
    from scmd.eval.cli import main

    root = _v6_view(tmp_path)
    out = tmp_path / "v6pops.json"
    assert main(["v5e-population", "--view", str(root), "--slices", "--n", "1",
                 "--n-per-slice", "init=2,std=1", "--seed", "3", "--out", str(out)]) == 0
    doc = P.load_fixture(out)
    assert doc["format"] == P.FORMAT_V6 and doc["final"] is False
    assert {k: e["n"] for k, e in doc["populations"].items()} == \
        {"mathlib": 1, "p2m": 1, "ns_euler": 1, "init": 2, "std": 1}
    assert doc["populations"]["init"] == P.draw_slice_populations(root, n_per_slice=2, seed=3)["init"]
    with pytest.raises(SystemExit, match="not a v6 slice"):
        main(["v5e-population", "--view", str(root), "--slices", "--n-per-slice", "file=2",
              "--out", str(out)])
    # the v5e rule on the same view without the heldout600 input: a null continuity block
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from test_train_v5e import build_view

    v5 = build_view(tmp_path / "v5")
    out5 = tmp_path / "v5pops.json"
    assert main(["v5e-population", "--view", str(v5), "--n", "4", "--seed", "3", "--no-heldout600",
                 "--out", str(out5)]) == 0
    d5 = P.load_fixture(out5)
    assert d5["heldout600_continuity"] is None and d5["populations"]["test1000"]["n"] == 4
