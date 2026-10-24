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
