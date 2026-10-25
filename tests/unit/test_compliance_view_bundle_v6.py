"""The compliance suite's VIEW subject on a v6 view (WP-M V01-g01).

`tools/corpus/compliance_bundle.py --view` builds the bundle `tests/compliance/` reads. Its reference
load draws distractors from the view's train-side rows, and it read that pool with the v5e split
name `file`. A v6 view's splits document (`scmd-view-splits/3`, the five slices) has no `file`, so
the tool died with `KeyError: 'file'` before reading a row and the v6 view was never put to the
constitution. Here `view_bundle` runs on a v6 slices view and on a v5e view, its I/O stubbed (no
committed scmdb/5 fixture is small enough to build a view at unit tier) and the cst2k_v6 tokenizer
real:
- on the v6 view, the pool is the rows train-side in EVERY slice (the v6 run's own `data.split`);
- on the v5e view, the pool stays the rows train-side in `file`, so the S43e subject re-derives;
- the members' text rows are the only ones kept (the v6a release has 981,826).
"""
from __future__ import annotations

import gc
import importlib.util
import json
import weakref
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

_ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("compliance_bundle_v6m",
                                               _ROOT / "tools" / "corpus" / "compliance_bundle.py")
cb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cb)

V6_DIR = _ROOT / "scmd" / "tok" / "artifacts" / "cst2k_v6"
DB = "59a84fd0825ec6e1"
SLICES = ("mathlib", "p2m", "ns_euler", "init", "std")
#: const id -> (module, name); 10 and 11 are rows of the view, 12 is a database constant the view refused
CONSTS = {10: ("Mathlib.A", "A.x"), 11: ("Std.B", "B.y"), 12: ("Init.C", "C.z"), 13: ("Mathlib.D", "D.w")}
VIEW_ROWS = (10, 11, 13)


def _slices_doc() -> dict:
    side = {c: {s: "train" for s in SLICES} for c in VIEW_ROWS}
    side[11]["std"] = "test"          # held out in one slice: never in the pool
    return {"format": "scmd-view-splits/3", "scheme": "slices", "splits": list(SLICES),
            "assignment_by_id": {str(c): v for c, v in side.items()}}


def _v5e_doc() -> dict:
    side = {10: {"file": "train", "novel_premises": "train"}, 11: {"file": "train", "novel_premises": "test"},
            13: {"file": "test", "novel_premises": "train"}}
    return {"format": "scmd-view-splits/2", "splits": ["file", "novel_premises"],
            "assignment_by_id": {str(c): v for c, v in side.items()}}


@pytest.fixture
def stubbed(monkeypatch):
    """`view_bundle`'s reads, stubbed: the view's shard, the release's layer, the spec and the
    assembler (which records the pool it was given). The tokenizer is the committed cst2k_v6."""
    from scmd.data.view import assemble2, oracle2, shard2, source2, spec2
    from scmd.tok.cst.tokenizer import Cst2k

    tok = Cst2k.load(V6_DIR)
    seen: dict = {"pools": [], "refs": [], "alive": None}

    class Shard:
        def __init__(self, view, verify=True):
            assert verify
            self.manifest = {"view": {"database_id": DB, "view_id": "v6-stub", "spec": {}},
                             "tokenizer": {"artifact": str(V6_DIR), "tokenizer_id": tok.tokenizer_id}}
            self.const = np.array(VIEW_ROWS)
            self.row = np.array([100 + c for c in VIEW_ROWS])
            self.family = np.array([1] * len(VIEW_ROWS))

        def tokenizer(self):
            return tok

        def ex(self, field, i):
            return np.zeros(0, dtype=np.int64)

    class TextRow(dict):
        pass

    def text_rows():
        for c in CONSTS:
            t = TextRow(c=c, row=100 + c, module=CONSTS[c][0], status="ok", proof="")
            seen["refs"].append((c, weakref.ref(t)))
            yield t

    class Layer:
        database_id = DB
        features = ("premise_rule_v3",)

        def __init__(self, database, expect_database_id=None):
            assert expect_database_id == DB
            self.db = SimpleNamespace(text_rows=text_rows)

        def module_of(self, c):
            return CONSTS[c][0]

        def name(self, c):
            return CONSTS[c][1]

        def by_display(self):
            return {n: c for c, (_m, n) in CONSTS.items()}

    class Asm:
        def assemble(self, i, seed, epoch):
            return SimpleNamespace(slot_consts=[])

    def from_spec(shard, arm, spec, *, vocab_size, self_id, pool_rows, strict):
        seen["pools"].append(list(pool_rows))
        return Asm()

    monkeypatch.setattr(shard2, "Shard2", Shard)
    monkeypatch.setattr(source2, "Scmdb5Layer", Layer)
    monkeypatch.setattr(spec2.ViewSpec2, "from_dict", staticmethod(lambda d: SimpleNamespace(**d)))
    monkeypatch.setattr(assemble2.V5eAssembler, "from_spec", staticmethod(from_spec))
    def row_namespaces(layer, t):
        # called while the build holds its text rows: which of them are still alive
        gc.collect()
        seen["alive"] = {c for c, w in seen["refs"] if w() is not None}
        return frozenset({CONSTS[t["c"]][1]})

    monkeypatch.setattr(oracle2, "row_namespaces", row_namespaces)
    return seen


def _view(tmp_path, doc) -> str:
    (tmp_path / "splits.json").write_text(json.dumps(doc), encoding="utf-8")
    return str(tmp_path)


def _members(*cs):
    return {CONSTS[c]: ["cls"] for c in cs}


def test_a_v6_slices_view_builds_a_view_bundle(tmp_path, stubbed):
    body = cb.view_bundle(_view(tmp_path, _slices_doc()), "/release", _members(10, 11, 12), "sha",
                          ["Nat"], "amb.json")
    assert cb.refuse_kind(body) is None
    # the reference load's pool: train-side in every slice the doc carries (11 is held out in `std`)
    assert stubbed["pools"] == [[0, 2]]
    assert [r["name"] for r in body["rows"]] == ["A.x", "B.y"]
    assert [r["opens"] for r in body["rows"]] == [["A.x"], ["B.y"]]
    assert body["absent"] == ["C.z"] and body["absent_why"]["C.z"].startswith("Init.C: database status ok")
    assert body["tokenizer_key"] == "cst2k" and body["view_id"] == "v6-stub"


def test_a_v5e_view_keeps_the_file_split_pool(tmp_path, stubbed):
    cb.view_bundle(_view(tmp_path, _v5e_doc()), "/release", _members(10), "sha", [], "amb.json")
    # 10 and 11 are train-side in `file`; 11's `novel_premises` test side does not remove it
    assert stubbed["pools"] == [[0, 1]]


def test_only_the_members_text_rows_are_kept(tmp_path, stubbed):
    """A dict of every text row of the v6a release (981,826) was OOM-killed at 14 GB beside the view;
    the build needs the rows of the subset's members only (present: their opens; absent: their
    database status)."""
    body = cb.view_bundle(_view(tmp_path, _slices_doc()), "/release", _members(10, 12), "sha", [],
                          "amb.json")
    assert [r["name"] for r in body["rows"]] == ["A.x"] and body["absent"] == ["C.z"]
    assert {c for c, _ in stubbed["refs"]} == set(CONSTS)
    assert stubbed["alive"] == {10, 12}, f"text rows held by the build: {sorted(stubbed['alive'])}"
