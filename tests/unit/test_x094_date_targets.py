"""X-094 WP-X6: the dated stratum's rules (doc §6, D8), with the git call injected. Nothing reads /data."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load(name: str, file: str):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / "x094" / file)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


D = _load("x094_date_targets", "date_targets.py")


def _rec(fam, module, pin="v6b", name="foo'"):
    return {"pop": f"x_{fam}", "pin": pin, "target": f"T.{name}", "module": module, "family": fam, "name": name}


def test_mathlib_is_the_earliest_pickaxe_commit_from_the_pin_on_the_written_name():
    calls = []

    def git(rev, f, name):
        calls.append((rev, f, name))
        return D.earliest("2024-03-02\n2023-01-15\n\n"), 2, None
    r = D.date_of(_rec("mathlib", "Mathlib.Topology.Algebra.Affine", pin="v5e"), git=git)
    assert calls == [(D.PIN_REV["v5e"], "Mathlib/Topology/Algebra/Affine.lean", "foo'")]
    assert (r["date"], r["n_commits"], r["error"]) == ("2023-01-15", 2, None)
    assert D.earliest("") is None
    r = D.date_of(_rec("mathlib", "Mathlib.X"), git=lambda *a: (None, 0, "no commit"))
    assert r["date"] is None and r["error"] == "no commit"


def test_p2m_by_attribution_ns_euler_by_release_core_undated():
    md = ("| File in this repository | Extent |\n|---|---|\n"
          "| `P2M/Sol/A/B.lean` | whole file (100%) | upstream |\n| `Definitions/Def_X.lean` | portions |\n")
    att = D.parse_attribution(md)
    assert att == {"P2M/Sol/A/B.lean", "Definitions/Def_X.lean"}
    a = D.date_of(_rec("p2m", "P2M.Sol.A.B"), attributed=att)
    b = D.date_of(_rec("p2m", "P2M.Sol.A.C"), attributed=att)
    assert (a["date"], a["bound"], b["date"], b["precision"]) == ("2026-05-21", "<=", "2026-09-03", "month")
    assert D.date_of(_rec("ns_euler", "EulerX.Y"))["date"] == "2026-09-08"
    assert D.date_of(_rec("init", "Init.Data"))["date"] == "core" == D.date_of(_rec("std", "Std.Data"))["date"]
