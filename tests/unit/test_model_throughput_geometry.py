"""`throughput --k-max/--lt/--ly`: the override must REACH the model, and say that it did.

WHY THIS EXISTS. P16's variant ladder prices arms before corpus_v5 is built, and its
highest-value arm is `pilot` at `k_max = 32` — a geometry that deliberately cannot be a registered
tier, because `K_MAX` materialises no parameter ([S9]'s `k_axis_params = 0`) so it is
shape-identical to `pilot` and registering it would force the production tier onto
`UNDECIDABLE_FROM_WEIGHTS`. The override is what makes that arm measurable at all.

THE FAILURE THIS GUARDS IS AN OVERRIDE THAT SILENTLY DOES NOTHING. A flag parsed and not applied
returns a number for `pilot` labelled as the arm — the S16 `getattr` lesson exactly, where a guard
that SKIPS is indistinguishable from one that succeeded, and the shape `[perf]` already had here
once (`throughput()` took a model and never read the switches, so `make s9-measure` timed the
unoptimised path whatever the config said). So every test below asserts the built model's OWN
config rather than the flag's presence.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from scmd.model.cli import _built_for_throughput  # noqa: E402
from scmd.model.scmd import TIERS  # noqa: E402


def _args(**kw) -> argparse.Namespace:
    base = {"k_max": 0, "lt": 0, "ly": 0, "compile_model": False,
            "flex_cross_attention": False, "compile_mode": "default"}
    return argparse.Namespace(**{**base, **kw})


def test_no_override_reproduces_the_tier_exactly():
    """Off by default, as `[perf]` is: passing nothing must build what `build(tier)` builds."""
    m = _built_for_throughput("pilot", _args())
    for k in ("lt", "lp", "ly", "k_max", "d"):
        assert getattr(m.cfg, k) == getattr(TIERS["pilot"], k), k


@pytest.mark.parametrize("field, value", [("k_max", 32), ("lt", 384), ("ly", 1024)])
def test_each_override_reaches_the_built_model(field, value):
    """The whole point: the number must be in the MODEL, not merely in the namespace."""
    m = _built_for_throughput("pilot", _args(**{field: value}))
    assert getattr(m.cfg, field) == value, f"{field} override did not reach the model"
    for other in ("lt", "lp", "ly", "k_max", "d"):
        if other != field:
            assert getattr(m.cfg, other) == getattr(TIERS["pilot"], other), \
                f"{other} moved while overriding {field}"


def test_the_ladder_arms_build_at_the_geometries_the_doc_claims():
    """The three rows of `doc/corpus-v5-variants-2026-09-11.md` §3.1, as encoder lengths.

    `LT + K*Lp` is the quantity the ladder's whole cost argument rests on — K 64 -> 32 frees ten
    times what LT 128 -> 384 costs — so the arithmetic is asserted rather than restated.
    """
    def enc(m):
        return m.cfg.lt + m.cfg.k_max * m.cfg.lp

    a = _built_for_throughput("pilot", _args())
    b = _built_for_throughput("pilot", _args(k_max=32))
    c = _built_for_throughput("pilot_v5", _args())
    assert enc(a) == 5248, enc(a)
    assert enc(b) == 2688, enc(b)
    assert enc(c) == 2944, enc(c)
    assert enc(b) < enc(a) and enc(c) < enc(a), "the ladder's arms must be CHEAPER than the control"


def test_an_override_on_an_unregistered_tier_is_refused():
    """The override replaces a registered config; without one there is nothing to replace, and
    silently building a default would price a geometry nobody asked for."""
    with pytest.raises(SystemExit, match="not one"):
        _built_for_throughput("no_such_tier", _args(k_max=32))


def test_k_max_is_invisible_in_the_weights_which_is_why_the_override_exists():
    """The finding the override is a consequence of, asserted so it cannot quietly stop being true.

    If a future change gives `K_MAX` a parameter, `pilot_k32` becomes a registrable tier and this
    override stops being necessary — and this test going red is how anyone would find that out.
    """
    from scmd.model.scmd import Scmd

    a = Scmd(TIERS["pilot"]).state_dict()
    b = _built_for_throughput("pilot", _args(k_max=32)).state_dict()
    assert set(a) == set(b)
    differing = [k for k in a if a[k].shape != b[k].shape]
    assert not differing, (
        f"K_MAX now changes these tensor shapes: {differing}. If that is deliberate, `pilot_k32` "
        "can become a registered tier and `scmd/model/scmd.py`'s note about "
        "UNDECIDABLE_FROM_WEIGHTS should be revisited.")
    assert sum(t.numel() for t in a.values()) == sum(t.numel() for t in b.values())
