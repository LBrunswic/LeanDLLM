"""The v6 `ambient500` core list (`core.build_ambient_list`, `cli2 cores --recipe ambient500`): the
release's 500 ambient constants in AMBIENT order, each by the view's name and decl_uid, an
unresolved one reported and kept at its row, and the list resolving through `Core.resolve` as the
training side reads it.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from scmd.data.view import core as C


def _release(tmp_path, names=("Acc", "Acc.intro", "Bool"), ids=(1026, 1027, 40)):
    rel = tmp_path / "rel"
    rel.mkdir(parents=True)
    (rel / "ambient.jsonl").write_text("".join(
        json.dumps({"id": i, "kind": "induct", "module": "Init.Prelude", "name": n, "package": "lean4"}) + "\n"
        for n, i in zip(names, ids)), encoding="utf-8")
    (rel / "AMBIENT.json").write_text(json.dumps({"ambient_constants": list(names), "database_id": "d" * 64}),
                                      encoding="utf-8")
    return rel


def test_the_list_is_ambient_order_by_the_views_name_and_uid_with_the_absent_reported(tmp_path):
    rel = _release(tmp_path)
    consts = {1026: {"name": "Acc", "uid": "a" * 32, "module": "Init.WF", "package": "lean4"},
              40: {"name": "Bool", "uid": "b" * 32, "module": "Init.Prelude", "package": "lean4"}}
    doc = C.build_ambient_list(rel, consts, n_train=10, source={"database_id": "d" * 64, "view_id": "v" * 64})
    assert doc["format"] == C.FORMAT and doc["arm"] == C.AMBIENT_ARM == "ambient500"
    assert [e["name"] for e in doc["constants"]] == ["Acc", "Acc.intro", "Bool"]
    assert [e["decl_uid"] for e in doc["constants"]] == ["a" * 32, "", "b" * 32]
    assert doc["n_unresolved"] == 1 and doc["unresolved"] == ["Acc.intro"] and doc["n_in_view_consts"] == 2
    assert doc["constants"][0]["module"] == "Init.WF" and doc["constants"][1]["module"] == "Init.Prelude"
    p = tmp_path / "ambient500.json"
    p.write_text(json.dumps(doc), encoding="utf-8")
    core = C.Core.load(p)
    assert len(core) == 3 and core.arm == "ambient500"
    ids, missing = core.resolve({"Acc": 1026, "Bool": 40}, {1026: "a" * 32, 40: "b" * 32})
    assert ids == [1026, None, 40] and missing == ["Acc.intro"]
    # an unresolved entry carries no uid, so it resolves by name alone once the view knows it
    ids2, missing2 = core.resolve({"Acc": 1026, "Acc.intro": 1027, "Bool": 40}, {1026: "a" * 32, 40: "b" * 32, 1027: "x"})
    assert ids2 == [1026, 1027, 40] and missing2 == []


def test_a_release_whose_two_ambient_files_disagree_or_a_renamed_constant_is_refused(tmp_path):
    rel = _release(tmp_path)
    (rel / "AMBIENT.json").write_text(json.dumps({"ambient_constants": ["Acc", "Bool", "Acc.intro"]}), encoding="utf-8")
    with pytest.raises(ValueError, match="disagree"):
        C.build_ambient_list(rel, {}, n_train=0, source={})
    rel = _release(tmp_path / "b")
    with pytest.raises(ValueError, match="in the release and"):
        C.build_ambient_list(rel, {1026: {"name": "Other", "uid": "a" * 32}}, n_train=0, source={})


def test_the_cli_recipe_writes_the_list_alone(tmp_path, monkeypatch):
    """`cores --recipe ambient500` writes ambient500.json beside the committed lists and nothing else."""
    import numpy as np
    from types import SimpleNamespace
    from scmd.data.view import cli2
    rel = _release(tmp_path)
    view = tmp_path / "view"
    view.mkdir()
    (view / "splits.json").write_text(json.dumps({"splits": ["mathlib", "p2m"],
                                                  "assignment_by_id": {"5": {"mathlib": "train", "p2m": "test"},
                                                                       "6": {"mathlib": "train", "p2m": "train"}}}))
    shard = SimpleNamespace(const=np.asarray([5, 6]), manifest={"view": {"database_id": "d" * 64, "view_id": "v" * 64}},
                            consts={1026: {"name": "Acc", "uid": "a" * 32, "module": "Init.WF", "package": "lean4"}})
    monkeypatch.setattr("scmd.data.view.shard2.Shard2", lambda p: shard)
    out = tmp_path / "cores"
    rc = cli2.main(["cores", "--view", str(view), "--recipe", "ambient500", "--database", str(rel), "--out", str(out)])
    assert rc == 0 and sorted(p.name for p in out.iterdir()) == ["ambient500.json"]
    doc = json.loads((out / "ambient500.json").read_text())
    assert doc["n_train_rows"] == 1 and doc["source"]["split"] == "mathlib,p2m"
    with pytest.raises(SystemExit, match="database"):
        cli2.main(["cores", "--view", str(view), "--recipe", "ambient500", "--out", str(out)])
