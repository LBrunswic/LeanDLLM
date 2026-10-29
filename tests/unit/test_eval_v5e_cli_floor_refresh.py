"""WP-S1 (the measurement contract, M6): `v5e-floor --battery refresh`, the refreshed floor, no Lean.

  * GAP-M7-007's `BATTERY` is unchanged BYTE FOR BYTE: its floor defines every complement the decision
    reads, and a battery edit would silently move every v5e and v6 number;
  * `BATTERY_REFRESH` is the four tactics the audit names (grind, cat_disch, fun_prop, lia), run as a
    SECOND, report-only floor written beside the default one (`floor/<slice>/refresh/floor.json`);
  * the refreshed floor.json says it is report-only, the default one keeps its shape exactly, and a
    floor written to the other's directory is refused;
  * an unknown battery name is refused.
The real oracle (which tactics exist in which family, one closure each) is
`test_lean_floor_refresh_oracle.py`'s, in the `measure` tier.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from scmd.eval import v5e_cli as C
from scmd.lean import v5e_verify as VV

pytestmark = pytest.mark.cpu_int

#: GAP-M7-007's battery as it stood at 40ee9ec (v6/gen1): the sha256 of its repr
BATTERY_SHA = "5b40b57d900ca02c36a36ea97a315bf8b0f805eeecd1edc8cdee8574ecf0540e"


def test_the_default_battery_is_byte_unchanged():
    assert C.BATTERY == ("rfl", "by simp", "by aesop", "by decide", "by omega", "by norm_num", "by ring",
                         "by positivity", "by linarith", "by simp_all", "by simpa", "by tauto",
                         "by field_simp", "by trivial", "by assumption")
    assert hashlib.sha256(repr(C.BATTERY).encode()).hexdigest() == BATTERY_SHA
    assert C.battery() is C.BATTERY and C.battery("default") is C.BATTERY


def test_the_refreshed_battery_is_the_audits_four_and_lives_beside_the_default_floor(tmp_path):
    assert C.BATTERY_REFRESH == ("by grind", "by cat_disch", "by fun_prop", "by lia")
    assert C.battery("refresh") is C.BATTERY_REFRESH and not set(C.BATTERY_REFRESH) & set(C.BATTERY)
    assert C.refresh_floor_path(tmp_path, "init") == tmp_path / "floor" / "init" / "refresh" / "floor.json"
    assert C.refresh_floor_path(tmp_path, "test1000") == tmp_path / "floor" / "refresh" / "floor.json"
    with pytest.raises(SystemExit, match="--battery"):
        C.battery("other")


def _fake_oracle(monkeypatch, closes):
    """`_oracle`, `_layer` and `verify` replaced: `closes` is the set of (target, tactic) accepted."""
    pins = SimpleNamespace(database_id="d" * 64, as_dict=lambda: {"database_id": "d" * 64})
    monkeypatch.setattr(C, "_oracle", lambda args: (pins, None))
    monkeypatch.setattr(C, "_layer", lambda release, dbid: SimpleNamespace(
        module_of=lambda c: "Init.Data.Nat.Basic", parts=lambda c: (("s", f"C{c}"),)))
    seen = []

    def verify(cands, *, check, **kw):
        seen.extend(cands)
        rows = [VV.Checked(t.key, t.const_id, t.module, VV.proof_sha(p),
                           VV.V_ACCEPTED if (t.key, p[3:]) in closes else VV.V_REJECTED, "x")
                for t, p in cands]
        return VV.VerifyResult(checked=rows, n_candidates=len(rows), n_unique=len(rows), log=VV.CheckLog(),
                               wall_s=0.0, cpu={})
    monkeypatch.setattr(VV, "verify", verify)
    return seen


def _args(tmp_path, out, battery=None):
    from scmd.eval.cli import build_parser
    fx = tmp_path / "pop.json"
    fx.write_text(json.dumps({"format": "scmd-v6-population/1", "populations": {"init": {
        "names": ["a", "b"], "names_sha256": hashlib.sha256(b"a\nb").hexdigest(), "const_ids": [1, 2]}}}))
    argv = ["v5e-floor", "--release", "r", "--scmd-bench", "b", "--spec", "s", "--population", str(fx),
            "--population-key", "init", "--out", str(out)]
    return build_parser().parse_args(argv + (["--battery", battery] if battery else []))


def test_the_refreshed_floor_is_written_report_only_and_the_default_keeps_its_shape(tmp_path, monkeypatch):
    seen = _fake_oracle(monkeypatch, {("a", "by grind"), ("b", "by simp")})
    ref = tmp_path / "floor" / "init" / "refresh"
    assert C.cmd_v5e_floor(_args(tmp_path, ref, "refresh")) == 0
    d = json.loads((ref / "floor.json").read_text())
    assert d["battery"] == list(C.BATTERY_REFRESH) and d["battery_name"] == "refresh" and d["report_only"]
    assert d["reachable"] == ["a"] and d["per_tactic"]["by grind"] == 1
    assert {p for _t, p in seen} == {f":= {t}" for t in C.BATTERY_REFRESH}
    seen.clear()
    dflt = tmp_path / "floor" / "init"
    assert C.cmd_v5e_floor(_args(tmp_path, dflt)) == 0
    d0 = json.loads((dflt / "floor.json").read_text())
    assert d0["battery"] == list(C.BATTERY) and d0["reachable"] == ["b"]
    assert not {"battery_name", "report_only", "role"} & set(d0)
    assert len(seen) == 2 * len(C.BATTERY)


def test_a_floor_written_to_the_other_batterys_directory_is_refused(tmp_path, monkeypatch):
    _fake_oracle(monkeypatch, set())
    with pytest.raises(SystemExit, match="refresh"):
        C.cmd_v5e_floor(_args(tmp_path, tmp_path / "floor" / "init", "refresh"))
    with pytest.raises(SystemExit, match="refresh"):
        C.cmd_v5e_floor(_args(tmp_path, tmp_path / "floor" / "init" / "refresh"))
    assert not Path(tmp_path / "floor").exists()
