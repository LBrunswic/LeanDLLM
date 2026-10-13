"""The deep view's committed spec (`config/views/v5e-mathlibonly-b5-cst2k-deep.toml`) is the training
view's spec with exactly the planned arm-3 keys on (plan cozy-humming-stardust §B)."""
from __future__ import annotations

from pathlib import Path

from scmd.data.view.spec2 import ViewSpec2

VIEWS = Path(__file__).resolve().parents[2] / "config" / "views"


def test_the_deep_spec_turns_on_exactly_the_planned_keys():
    s = ViewSpec2.load(VIEWS / "v5e-mathlibonly-b5-cst2k-deep.toml")
    assert (s.cutoff, s.c_max, s.c_total, s.late_target) == ("sym_deep", 64, 96, True)
    assert s.extensions == {"fields": {"fields_max": 16, "fields_first": True}, "owner": True,
                            "instance_equations": True, "depth2": True, "instances": "referenced",
                            "parents": True, "late": True}
    base = ViewSpec2.load(VIEWS / "v5e-mathlibonly-b5-cst2k-encode.toml")
    # everything else is the encode view's spec, key for key
    strip = lambda r: {k: ({kk: vv for kk, vv in v.items() if kk not in (
        "policy", "total", "late_target", "fields", "fields_max", "fields_first", "owner",
        "instance_equations")} if isinstance(v, dict) else v)
        for k, v in r.items() if k not in ("universe", "view")}
    assert strip(s.raw) == strip(base.raw)
    assert s.database_id == base.database_id and s.raw["view"]["name"] != base.raw["view"]["name"]
