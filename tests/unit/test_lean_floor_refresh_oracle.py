"""WP-S1 (M6): the REFRESHED floor's battery against the REAL v6 oracle — scmd-bench `scmdb rowcheck`,
kernel mode, Lean v4.34.0, on the v6b release (the database every v6 config's view is built on).

`measure` tier, a TINY probe: seven rows in seven modules, the four `BATTERY_REFRESH` tactics on each
(28 candidates, ~20 s on node1), never a corpus pass. The subject defaults to node1's paths and is
overridden by `SCMD_V6_FLOOR_SUBJECT=<release>:<scmd-bench checkout>:<spec>`; a selected tier whose
subject is missing FAILS rather than skips. The rows were chosen so each refreshed tactic has a row
whose GOLD proof is exactly `:= by <tactic>` (or, in Init, a short grind/omega proof).

What it pins (node1, 2026-10-26, scmd-bench v6-wpd, `floor_refresh_probe*.py` in WP-S1's scratch):
  * WHICH TACTICS EXIST is a property of the target MODULE's imports, read per family: Mathlib's
    `cat_disch` and `fun_prop` are `unknown tactic` in every Init and Std row (and in the Mathlib rows
    whose module imports neither); `grind` and `lia` (Lean core, `Init.Grind.Tactics`) parse
    everywhere probed;
  * each refreshed tactic CLOSES at least one Mathlib row (grind and lia `Bool.and_eq_false_eq_
    eq_false_or_eq_false` and `Fin.eq_one_of_ne_zero`, fun_prop `Continuous.prodMk_left`, cat_disch
    `CategoryTheory.Discrete.functor_map`) and grind closes the Std row;
  * IN INIT THE REFRESHED TACTICS PARSE BUT CLOSE NOTHING PROBED: early Init modules lack the grind
    runtime's own constants (`Unknown constant Lean.Grind.CommRing` / `Lean.Grind.ToInt` /
    `Ordering.eq`), and where grind/lia do run (Char.Ordinal, List.Nat.Range) they fail on the goal.
    Recorded, not tuned: the refreshed floor is report-only, and an Init slice's refreshed complement
    equals its default one wherever this holds;
  * a timeout is `unverified` — never a closure (a probe row answered `unverified` fails this test).
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

from scmd.eval.v5e_cli import BATTERY_REFRESH
from scmd.lean import v5e_verify as VV

pytestmark = pytest.mark.measure

DEFAULT = ("/data/scmd-bench/releases-v6b/v6a-2a5b22d52b99f0da:/home/maxbrain/scmd-bench-lead/v6-wpd:"
           "/home/maxbrain/scmd-bench-lead/v6-wpd/corpora/v6a.toml")
DB = "2a5b22d52b99f0dadc4458cf4f33143cab55ffb7ea58bf360c96de3c8df7003a"
#: (const id, module, name, family) — names are plain dotted identifiers, so their parts are the dots'
ROWS = (
    (75451, "Mathlib.Data.Bool.Basic", "Bool.and_eq_false_eq_eq_false_or_eq_false", "mathlib"),
    (280853, "Mathlib.Data.Fin.Basic", "Fin.eq_one_of_ne_zero", "mathlib"),
    (201082, "Mathlib.Topology.Constructions.SumProd", "Continuous.prodMk_left", "mathlib"),
    (98462, "Mathlib.CategoryTheory.Discrete.Basic", "CategoryTheory.Discrete.functor_map", "mathlib"),
    (1586347, "Std.Tactic.BVDecide.LRAT.Internal.Assignment",
     "Std.Tactic.BVDecide.LRAT.Internal.Assignment.addNeg_addPos_eq_both", "std"),
    (180765, "Init.Data.Char.Ordinal", "Char.coe_ordinal", "init"),
    (459315, "Init.Data.List.Nat.Range", "List.not_mem_range_self", "init"),
)
#: which refreshed tactics PARSE in some probed row of each family (measured)
EXISTS = {"mathlib": {"by grind", "by cat_disch", "by fun_prop", "by lia"},
          "std": {"by grind", "by lia"}, "init": {"by grind", "by lia"}}
#: the closures measured: (row name, tactic) accepted; every other candidate is rejected
CLOSES = {("Bool.and_eq_false_eq_eq_false_or_eq_false", "by grind"),
          ("Bool.and_eq_false_eq_eq_false_or_eq_false", "by lia"),
          ("Fin.eq_one_of_ne_zero", "by grind"), ("Fin.eq_one_of_ne_zero", "by lia"),
          ("Continuous.prodMk_left", "by fun_prop"),
          ("CategoryTheory.Discrete.functor_map", "by cat_disch"),
          ("Std.Tactic.BVDecide.LRAT.Internal.Assignment.addNeg_addPos_eq_both", "by grind")}
MATHLIB_ONLY = {"by cat_disch", "by fun_prop"}


@pytest.fixture(scope="module")
def probe(artifact_sha):
    release, bench, spec = os.environ.get("SCMD_V6_FLOOR_SUBJECT", DEFAULT).split(":")
    for p in (release, bench, spec):
        if not Path(p).exists():
            pytest.fail(f"{p} is missing: set SCMD_V6_FLOOR_SUBJECT=<release>:<checkout>:<spec>. A "
                        "selected tier whose subject is missing is a session error, not a skip.")
    artifact_sha(Path(release) / "RELEASE.json")
    pins = VV.check_pins(bench, spec, release)
    assert pins.database_id == DB and "v4.34.0" in pins.toolchain
    mem = VV.MemoryPolicy(cap_gb=6, heavy_cap_gb=8, slice_cap_gb=12)
    check = VV.bound_rowcheck(pins, jobs=1, python=sys.executable, memory=mem, timeout_s=3600)
    tg = {name: VV.Target(name, c, mod, tuple(("s", p) for p in name.split("."))) for c, mod, name, _f in ROWS}
    cands = [(t, f":= {tac}") for t in tg.values() for tac in BATTERY_REFRESH]
    res = VV.verify(cands, check=check, memory=mem, audit_mode="auto")
    by = res.index()
    return {(name, tac): by[(name, VV.proof_sha(f":= {tac}"))] for name in tg for tac in BATTERY_REFRESH}


def _family(name):
    return next(f for _c, _m, n, f in ROWS if n == name)


def test_no_probe_row_is_left_unanswered(probe):
    """A timeout is `unverified` and counts as NOT closed; the probe is sized so none occurs."""
    bad = {k: v.reason for k, v in probe.items() if v.verdict not in (VV.V_ACCEPTED, VV.V_REJECTED)}
    assert not bad, bad


def test_which_refreshed_tactics_exist_per_family(probe):
    exists: dict[str, set] = {}
    for (name, tac), v in probe.items():
        if "unknown tactic" not in v.reason:
            exists.setdefault(_family(name), set()).add(tac)
    assert exists == EXISTS
    # Mathlib's tactics are absent from every Init and Std row
    for (name, tac), v in probe.items():
        if _family(name) in ("init", "std") and tac in MATHLIB_ONLY:
            assert v.verdict == VV.V_REJECTED and "unknown tactic" in v.reason, (name, tac, v.reason)


def test_each_available_tactic_closes_its_expected_row_and_nothing_else_closes(probe):
    got = {k for k, v in probe.items() if v.verdict == VV.V_ACCEPTED}
    assert got == CLOSES
    for fam, tacs in EXISTS.items():
        closed = {tac for (name, tac) in CLOSES if _family(name) == fam}
        if fam == "mathlib":
            assert closed == tacs, "each refreshed tactic closes one Mathlib row"
        elif fam == "std":
            assert closed == {"by grind"}
        else:
            assert closed == set(), "Init: grind/lia parse but closed nothing probed (recorded finding)"
    init_why = {probe[(n, t)].reason.split("\n")[0] for _c, _m, n, f in ROWS if f == "init"
                for t in ("by grind", "by lia")}
    assert any("Unknown constant `Lean.Grind." in w for w in init_why) or \
        any("`grind` failed" in w for w in init_why), init_why
    print(json.dumps({f"{n}|{t}": v.reason.split(chr(10))[0][:90] for (n, t), v in sorted(probe.items())},
                     indent=1))
