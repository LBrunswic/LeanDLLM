"""[S43h] arm 2's list (`scmd.data.view.core.build_init_list`, `config/views/cores/init_core.json`):
lean_core's constants first and in lean_core's order, then the next Init/Std constants by train-row
reference frequency, ties by name; refused when lean_core does not resolve or the pool is short."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from scmd.data.view.core import INIT_ARM, build_init_list

REPO = Path(__file__).resolve().parents[2]


def _fixture():
    name_of = {1: "rfl", 2: "Eq", 3: "Nat.add_comm", 4: "List.map", 5: "Std.HashMap", 6: "mul_comm",
               7: "Lean.Name", 8: "Nat.succ_le", 9: "Array.push"}
    uid_of = {c: f"{c:032x}" for c in name_of}
    pkg = {c: ("mathlib" if c == 6 else "lean4") for c in name_of}
    mod = {1: "Init.Prelude", 2: "Init.Prelude", 3: "Init.Data.Nat", 4: "Init.Data.List", 5: "Std.Data",
           6: "Mathlib.Algebra", 7: "Lean.Data", 8: "Init.Data.Nat", 9: "Init.Data.Array"}
    rows = [{"holes": [1, 2, 3, 6]}, {"holes": [1, 3, 4, 7]}, {"holes": [1, 5, 4, 8, 9]},
            {"holes": [3, 3, 9]}]
    lean = {"constants": [{"name": "rfl", "decl_uid": uid_of[1]}, {"name": "Eq", "decl_uid": uid_of[2]}]}
    return rows, lean, dict(name_of=name_of, uid_of=uid_of, package_of=pkg, module_of=mod)


def test_lean_core_comes_first_in_its_order_then_init_and_std_by_row_frequency_ties_by_name():
    rows, lean, kw = _fixture()
    doc = build_init_list(rows, lean_core=lean, n_train=4, source={}, n_extra=4, **kw)
    names = [e["name"] for e in doc["constants"]]
    # Nat.add_comm 3 rows; Array.push and List.map 2 each (ties by name); then 1-row ties by name:
    # Nat.succ_le < Std.HashMap, and the fourth extra is Nat.succ_le
    assert names == ["rfl", "Eq", "Nat.add_comm", "Array.push", "List.map", "Nat.succ_le"]
    assert "mul_comm" not in names and "Lean.Name" not in names       # not lean4 / not Init or Std
    assert doc["arm"] == INIT_ARM and doc["floor_rows"] == 1


def test_a_short_pool_or_an_unresolved_lean_core_is_refused():
    rows, lean, kw = _fixture()
    with pytest.raises(ValueError, match="only"):
        build_init_list(rows, lean_core=lean, n_train=4, source={}, n_extra=9, **kw)
    bad = {"constants": [{"name": "rfl", "decl_uid": "f" * 32}]}
    with pytest.raises(ValueError, match="does not resolve"):
        build_init_list(rows, lean_core=bad, n_train=4, source={}, n_extra=1, **kw)


def test_the_committed_list_is_lean_core_then_1000_init_constants():
    doc = json.loads((REPO / "config/views/cores/init_core.json").read_text("utf-8"))
    lean = json.loads((REPO / "config/views/cores/lean_core.json").read_text("utf-8"))
    head = [(e["name"], e["decl_uid"]) for e in doc["constants"][:len(lean["constants"])]]
    assert head == [(e["name"], e["decl_uid"]) for e in lean["constants"]]
    assert len(doc["constants"]) == 1164 and doc["arm"] == INIT_ARM
    assert doc["source"]["view_id"] == lean["source"]["view_id"]
    assert len({e["name"] for e in doc["constants"]}) == 1164
    rows = [e["rows"] for e in doc["constants"][164:]]
    assert rows == sorted(rows, reverse=True) and doc["floor_rows"] == rows[-1] == 6
    assert hashlib.sha256((REPO / "config/views/cores/init_core.json").read_bytes()).hexdigest() \
        == "7c887b15642d21ff82daa0f6dcd9e91169cb324d4583ba8b0a3784742b0e1f1c"
