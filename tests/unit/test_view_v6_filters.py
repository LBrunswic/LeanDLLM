"""The v6 view's row filters (option C, `spec2` `[filters]`, `source2.RowFilters`, `build2`): the
database `select` globs, private rows, the uncertified skip list and the unjudged rows are kept out
BEFORE any text is read, each under its own refusal, and every one is folded into the view_id. A
v5e spec sets none of them and reads as before.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from scmd.data.view import build2 as B
from scmd.data.view.source2 import Row5, RowFilters
from scmd.data.view.spec2 import SpecError, ViewSpec2, glob_match, module_selected, view_id2

VIEWS = Path(__file__).resolve().parents[2] / "config" / "views"
DB = "59a84fd0825ec6e1d9f0a3e07caedc052e0d3363a8b30fbaa789af5ab13d0272"


def _raw(**filters):
    return {"view": {"name": "t", "database_id": DB}, "filters": filters}


def test_the_module_globs_are_the_databases_select_semantics():
    """`A.B.**` is every STRICT descendant (never `A.B`), `A.B` exactly that module (scmd-bench
    `scmdb/spec.py`): `Mathlib.**` leaves the umbrella out, as the corpus spec says."""
    assert glob_match("Mathlib.**", "Mathlib.Algebra.Group") and not glob_match("Mathlib.**", "Mathlib")
    assert glob_match("NavierStokes", "NavierStokes") and not glob_match("NavierStokes", "NavierStokes.X")
    assert glob_match("**", "Anything.At.All")
    sel = ("Mathlib.**", "NavierStokes", "NavierStokes.**", "Init.**")
    assert module_selected(sel, "Init.Prelude") and not module_selected(sel, "Init")
    assert not module_selected(sel, "Theorems.Thm_x") and not module_selected(sel, "Lean.Meta")


@pytest.mark.parametrize("raw,msg", [
    (_raw(modules=[]), "empty"),
    (_raw(modules=["Mathlib.*"]), "pattern"),
    (_raw(modules=["A..B"]), "pattern"),
    (_raw(skip={"path": "x"}), "exactly"),
    (_raw(skip={"path": "x", "sha256": "zz"}), "sha256"),
    (_raw(whatever=True), "unknown"),
    ({"view": {"name": "t", "database_id": DB}, "fields": {"binder_links": True}}, "needs"),
    ({"view": {"name": "t", "database_id": DB}, "fields": {"other": True}}, "unknown"),
    ({"view": {"name": "t", "database_id": DB}, "tokenizer": {"key": "standin-base", "artifact": "x"}}, "cst2k"),
    ({"view": {"name": "t", "database_id": DB}, "tokenizer": {"key": "cst2k", "artifact": "/abs"}}, "relative"),
])
def test_a_malformed_filter_field_or_artifact_key_is_refused(raw, msg):
    with pytest.raises(SpecError, match=msg):
        ViewSpec2.from_dict(raw)


def test_every_v5e_spec_sets_no_row_filter_and_no_field():
    for f in sorted(VIEWS.glob("v5e-*.toml")):
        s = ViewSpec2.load(f)
        assert not s.row_filters_on and not s.binder_links, f.name
        assert RowFilters.from_spec(s) is None
        assert s.tokenizer_artifact in (None, "scmd/tok/artifacts/cst2k")


def test_the_v6_standin_spec_carries_option_c_and_every_filter_moves_the_view_id():
    s = ViewSpec2.load(VIEWS / "v6a-ml-standin.toml")
    assert s.database_id == DB and s.row_filters_on
    assert "Theorems.**" not in s.modules and "Mathlib.**" in s.modules and "Init.**" in s.modules
    assert s.exclude_private and s.exclude_unjudged and s.skip["path"].endswith("UNCERTIFIED.jsonl")
    assert s.splits["scheme"] == "slices" and s.splits["seed"] == 20261019
    base = view_id2(s, "tok", code="c")
    raw = json.loads(json.dumps(s.raw))
    raw["filters"]["exclude_private"] = False
    assert view_id2(ViewSpec2.from_dict(raw), "tok", code="c") != base
    raw = json.loads(json.dumps(s.raw))
    raw["filters"]["modules"] = raw["filters"]["modules"] + ["Theorems.**"]
    assert view_id2(ViewSpec2.from_dict(raw), "tok", code="c") != base


def _filters(tmp_path, *, rows=((7, "P2M.Sol.S_X"),), sha=None, **kw) -> RowFilters:
    p = tmp_path / "UNCERTIFIED.jsonl"
    p.write_text("".join(json.dumps({"c": c, "module": m}) + "\n" for c, m in rows), encoding="utf-8")
    spec = ViewSpec2.from_dict(_raw(modules=["Mathlib.**", "P2M.Sol.**", "Init.**"], exclude_private=True,
                                    skip={"path": str(p), "sha256": sha or hashlib.sha256(p.read_bytes()).hexdigest()},
                                    exclude_unjudged=True, **kw))
    return RowFilters.from_spec(spec)


def test_the_skip_list_is_checked_by_sha256_and_keyed_on_const_and_module(tmp_path):
    with pytest.raises(ValueError, match="sha256"):
        _filters(tmp_path, sha="0" * 64)
    f = _filters(tmp_path)
    assert f.skip == frozenset({(7, "P2M.Sol.S_X")}) and f.skip_record["n_lines"] == 1
    k = {"const": 7, "flags": {"private": False}, "name": "n"}
    assert f.refusal(k, {"module": "P2M.Sol.S_X"}, False) == "filter:uncertified"
    assert f.refusal(k, {"module": "P2M.Sol.S_Y"}, False) is None      # same c, another module
    assert f.refusal({**k, "const": 8}, {"module": "P2M.Sol.S_X"}, False) is None


def test_the_refusals_come_in_order_family_private_uncertified_unjudged(tmp_path):
    f = _filters(tmp_path)
    priv = {"const": 7, "flags": {"private": True}, "name": "n"}
    pub = {"const": 7, "flags": {"private": False}, "name": "n"}
    assert f.refusal(priv, {"module": "Theorems.Thm_X"}, True) == "filter:family:Theorems"
    assert f.refusal(priv, {"module": "P2M.Sol.S_X"}, True) == "filter:private"
    assert f.refusal(pub, {"module": "P2M.Sol.S_X"}, True) == "filter:uncertified"
    assert f.refusal(pub, {"module": "Mathlib.A"}, True) == "filter:unjudged"
    assert f.refusal(pub, {"module": "Mathlib.A"}, False) is None
    assert f.refusal(pub, {"module": "Mathlib"}, False) == "filter:family:Mathlib"
    d = f.as_dict()
    assert d["modules"] == ["Mathlib.**", "P2M.Sol.**", "Init.**"] and d["exclude_private"] and d["exclude_unjudged"]


def test_a_filtered_stub_is_counted_first_and_under_its_own_family_by_the_builder():
    """`build2.example` counts the stub's reason before anything else and reads no text; the
    accounting identity closes with the stub under the `filtered` pseudo-family."""
    b = object.__new__(B.ViewBuilder2)
    b.stats = B.Stats2()
    b.spec = ViewSpec2.from_dict(_raw())
    stub = Row5(row=3, const_id=11, module="Theorems.Thm_X", status="ok", check=None, after_colon=-1,
                render=None, statement=None, proof=None, filtered="filter:family:Theorems")
    assert b.example(stub) is None
    assert b.stats.refusals == {"filter:family:Theorems": 1} and b.stats.n_rows == 1
    b.stats.by_family["filtered"]["filter:family:Theorems"] += 1
    assert b.stats.identity()
    # an unfiltered row without a proof is still `status:<s>`, as before
    plain = Row5(row=4, const_id=12, module="Mathlib.A", status="refused", check=None, after_colon=-1,
                 render=None, statement=None, proof=None)
    assert b.example(plain) is None and b.stats.refusals["status:refused"] == 1


def test_the_layer_yields_stubs_before_reading_any_text(monkeypatch, tmp_path):
    """`Scmdb5Layer.rows(filters=…)`: a kept-out row never reaches `proof_records_of`, and the
    sufficiency line is checked against the row's name."""
    from types import SimpleNamespace
    from scmd.data.view.source2 import Scmdb5Layer
    calls = []
    rows_db = [{"const": 1, "name": "A.x", "flags": {"private": False}},
               {"const": 2, "name": "B.y", "flags": {"private": True}},
               {"const": 3, "name": "C.z", "flags": {"private": False}}]
    texts = [{"row": 0, "c": 1, "module": "Theorems.T", "status": "ok", "proof": "p"},
             {"row": 1, "c": 2, "module": "Mathlib.M", "status": "ok", "proof": "p"},
             {"row": 2, "c": 3, "module": "Mathlib.M", "status": "ok", "proof": "p"}]
    suff = [{"target": "A.x"}, {"target": "B.y"}, {"target": "C.z", "unjudged": True}]

    def records(t, kinds):
        calls.append(t["c"])
        return []
    lay = object.__new__(Scmdb5Layer)
    lay.db = SimpleNamespace(rows=lambda: iter(rows_db), text_rows=lambda: iter(texts), proof_records_of=records)
    # `sufficiency.jsonl` is SORTED BY NAME (v6a: 980,557 of 981,826 lines coincide with the row order
    # by accident), so the join is by target name, and a full pass checks every unjudged name was a row
    lay.unjudged_names = lambda: (frozenset({"C.z"}), 3)
    lay.unjudged_record = {}
    f = _filters(tmp_path, rows=())
    out = list(lay.rows(filters=f))
    assert [r.filtered for r in out] == ["filter:family:Theorems", "filter:private", "filter:unjudged"]
    assert calls == [], "no text was read for a filtered row"
    assert lay.unjudged_record == {"n_unjudged": 1, "n_sufficiency_lines": 3, "n_rows_matched": 1}
    lay.unjudged_names = lambda: (frozenset({"C.z", "Nobody"}), 3)
    with pytest.raises(ValueError, match="name no row"):
        list(lay.rows(filters=f))
