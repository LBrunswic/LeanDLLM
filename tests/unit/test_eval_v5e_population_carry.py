"""A committed v5e population carried to ANOTHER view (`v5e_cli.carry_population`, arm 3): accepted
only when the two views share a database and the population rule, re-run on the new view, gives the
same names; the scoring record then says where it was carried from (`population_carried_from`)."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from scmd.data.view.shard2 import Shard2
from scmd.eval import v5e_cli as C
from scmd.eval import v5e_population as P

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_train_v5e import build_view  # noqa: E402


def _views(tmp_path):
    a = build_view(tmp_path / "a")
    b = tmp_path / "b"
    shutil.copytree(a, b)
    man = json.loads((b / "manifest.json").read_text())
    man["view"]["view_id"] = "e" * 64
    (b / "manifest.json").write_text(json.dumps(man))
    return a, b


def _fixture(tmp_path, view):
    d = P.draw_population(view, n=4, seed=3)
    p = tmp_path / "pop.json"
    p.write_text(json.dumps(P.fixture_doc(d["test1000"], None, final=True)))
    return p, d["test1000"]


def test_a_population_on_its_own_view_is_not_carried(tmp_path):
    a, _ = _views(tmp_path)
    _p, e = _fixture(tmp_path, a)
    assert C.carry_population(e, Shard2(a)) is None


def test_the_same_rows_on_another_view_of_the_same_database_carry_and_say_so(tmp_path):
    a, b = _views(tmp_path)
    p, e = _fixture(tmp_path, a)
    assert C.carry_population(e, Shard2(b)) == e["view_id"]
    keys, info = C._keys(argparse.Namespace(population=str(p), dev_n=0, limit=0),
                         SimpleNamespace(shard=Shard2(b)))
    assert keys == e["names"] and info["population_carried_from"] == e["view_id"]
    assert info["population_sha"] == e["names_sha256"]


def test_another_database_is_refused(tmp_path):
    a, b = _views(tmp_path)
    _p, e = _fixture(tmp_path, a)
    with pytest.raises(SystemExit, match="database"):
        C.carry_population({**e, "database_id": "f" * 64}, Shard2(b))


def test_rows_that_re_draw_to_other_names_are_refused(tmp_path):
    a, b = _views(tmp_path)
    _p, e = _fixture(tmp_path, a)
    sp = json.loads((b / "splits.json").read_text())
    for c, side in sp["assignment_by_id"].items():          # every row test-side: another pool
        side["file"] = "test"
    (b / "splits.json").write_text(json.dumps(sp))
    with pytest.raises(SystemExit, match="not carried"):
        C.carry_population(e, Shard2(b))


def test_a_population_on_its_own_view_is_refused_when_the_views_splits_moved(tmp_path):
    """WPM-069 (WP-O): a population drawn on THIS view names the `splits.json` it was drawn from
    (`splits_sha256`); a same-count re-partition since then is refused, not scored."""
    import hashlib

    a, _ = _views(tmp_path)
    _p, e = _fixture(tmp_path, a)
    assert e["splits_sha256"] == hashlib.sha256((a / "splits.json").read_bytes()).hexdigest()
    assert C.carry_population(e, Shard2(a)) is None
    sp = json.loads((a / "splits.json").read_text())
    side = sp["assignment_by_id"]
    tr = next(c for c, v in side.items() if all(x == "train" for x in v.values()))
    te = next(c for c, v in side.items() if v["file"] == "test" and v["novel_premises"] == "train")
    side[tr], side[te] = dict(side[te]), dict(side[tr])
    (a / "splits.json").write_text(json.dumps(sp))
    with pytest.raises(SystemExit, match="splits_sha256"):
        C.carry_population(e, Shard2(a))
    assert C.carry_population({k: v for k, v in e.items() if k != "splits_sha256"}, Shard2(a)) is None


# ══ WP-P6: A6 is read on A0's populations ═════════════════════════════════════════════════════════
def _dv_views(tmp_path):
    """`a`, A0's v6 view, and `b`, "A6's" — the same database and rows, another view_id, and a split
    file whose pools differ (every row test-side in its own slice), so the population RULE re-drawn
    on `b` gives other names: what A6's own tokenizer does to the pools (it refuses other rows for
    length), while every population key is still a row of `b`, test-side in its slice."""
    a = build_view(tmp_path / "a", v6_slices=True)
    b = tmp_path / "b"
    shutil.copytree(a, b)
    man = json.loads((b / "manifest.json").read_text())
    man["view"]["view_id"] = "d" * 64
    (b / "manifest.json").write_text(json.dumps(man))
    sp = json.loads((b / "splits.json").read_text())
    for r in P.view_rows(a):                                # every row test-side in its OWN slice
        sp["assignment_by_id"][str(r["c"])][P.slice_of_module(r["module"])] = "test"
    (b / "splits.json").write_text(json.dumps(sp))
    e = P.draw_slice_populations(a, n_per_slice=2, seed=3, slices=("mathlib",))["mathlib"]
    return a, b, e


def test_a6_carries_a0s_slice_population_by_name_when_every_key_is_test_side_in_its_slice(tmp_path):
    """The population RULE re-drawn on A6's view gives other names (its pools differ), so the flat
    carry refuses; a DV draw instead carries the entry BY NAME — every key a row of A6's view, test-side
    in the entry's own slice (`tools/measure/dv_population_check.py`'s rule) — and records the entry's
    `names_sha256` (the sha the scorer pairs by) and where it was carried from."""
    a, b, e = _dv_views(tmp_path)
    with pytest.raises(SystemExit, match="not carried"):
        C.carry_population(e, Shard2(b))
    assert C.carry_population(e, Shard2(b), dv=True) == e["view_id"]
    p = tmp_path / "pop.json"
    p.write_text(json.dumps(P.fixture_doc_slices({"mathlib": e}, final=True)))
    keys, info = C._keys(argparse.Namespace(population=str(p), population_key="mathlib", dev_n=0, limit=0),
                         SimpleNamespace(shard=Shard2(b), is_dv=True))
    assert keys == e["names"] and info["population_sha"] == e["names_sha256"]
    assert info["population_carried_from"] == e["view_id"] and "test-side" in info["population_carry_rule"]


def test_a6_refuses_a_key_its_view_lacks_or_holds_train_side_and_another_database(tmp_path):
    from scmd.common.schemas import V6_SLICES

    a, b, e = _dv_views(tmp_path)
    c0 = str(e["const_ids"][0])
    sp = json.loads((b / "splits.json").read_text())
    sp["assignment_by_id"][c0] = {s: "train" for s in V6_SLICES}
    (b / "splits.json").write_text(json.dumps(sp))
    with pytest.raises(SystemExit, match="not test-side in its slice 'mathlib'"):
        C.carry_population(e, Shard2(b), dv=True)
    gone = [*e["names"][1:], "NoSuchConst"]
    with pytest.raises(SystemExit, match="not rows of this A6 view"):
        C.carry_population({**e, "names": gone, "names_sha256": P.names_sha(gone)}, Shard2(b), dv=True)
    with pytest.raises(SystemExit, match="do not hash to its names_sha256"):
        C.carry_population({**e, "names": gone}, Shard2(b), dv=True)
    with pytest.raises(SystemExit, match="database"):
        C.carry_population({**e, "database_id": "f" * 64}, Shard2(b), dv=True)
    flat = P.draw_population(a, n=4, seed=3)["test1000"]           # a v5e entry names no slice
    with pytest.raises(SystemExit, match="slice"):
        C.carry_population(flat, Shard2(b), dv=True)


def _v6_doc(entry, key="mathlib"):
    return {"format": P.FORMAT_V6, "slices": ["mathlib", "p2m", "ns_euler", "init", "std"],
            "populations": {key: dict(entry)}}


def test_a_v6_fixture_entry_takes_its_slice_from_its_key():
    """The committed eval_populations_v6.json keys each population by its slice and its entries name
    none, so every A6 draw was refused "names no slice" before slice_entry."""
    e = {"names": ["a"], "names_sha256": "x"}
    assert C.slice_entry(_v6_doc(e), "mathlib", e)["slice"] == "mathlib"
    assert "slice" not in e                                         # the fixture's entry is not mutated


def test_slice_entry_names_nothing_outside_a_v6_slice_fixture():
    e = {"names": ["a"], "names_sha256": "x"}
    flat = {"format": "other", "populations": {"test1000": e}}
    assert "slice" not in C.slice_entry(flat, "test1000", e)        # a v5e entry still names no slice
    assert "slice" not in C.slice_entry(_v6_doc(e, "extra"), "extra", e)   # a key that is not a slice


def test_a_v6_entry_naming_another_slice_is_refused():
    e = {"names": ["a"], "names_sha256": "x", "slice": "p2m"}
    with pytest.raises(SystemExit, match="keys each population by its own slice"):
        C.slice_entry(_v6_doc(e), "mathlib", e)
    assert C.slice_entry(_v6_doc(e, "p2m"), "p2m", e)["slice"] == "p2m"


def test_the_committed_v6_fixture_names_every_slice_through_slice_entry():
    doc = P.load_fixture("tests/fixtures/eval_populations_v6.json")
    for k in doc["populations"]:
        assert C.slice_entry(doc, k, P.population_entry(doc, k))["slice"] == k
