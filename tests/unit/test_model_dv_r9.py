"""R9 RESTATED OVER THE DECLARATION COUNT (A6, WP-E3; `scmd.model.dv.dv_r9_calibrate`).

The non-DV R9 solves `(ptr_q` scale, `balance)` so that at t = 1 the pointer half holds `K/(V+K)` of
the mass and wins at that rate (`[S9.thresholds]` bands both into `[0.5, 2.0]` x the exchangeable
point and the argmax rate into `[2e-4, 0.30]`). Under A6 the pointer block is the example's
DECLARATIONS — at t = 1 under D6, its entries and its statement binders — so the exchangeable point
is `D / (V_out + D + 4)` per example. Asserted: the DV tiers calibrate at construction (synthetic
batch) and the solve lands on its target and inside the restated bands; it re-solves on real-shaped
examples; the `-inf`-tolerant solver changes nothing for the non-DV path; and nothing but `ptr_q` and
`balance` moves (the twin test in `test_model_dv.py`).

`unit` tier: CPU, `small_v6_dv`.
"""
from __future__ import annotations

import random

import pytest

torch = pytest.importorskip("torch")

from _dv_standin import example_hand, example_random  # noqa: E402

from scmd.model.dv import dv_exchangeable_mass, dv_r9_calibrate  # noqa: E402
from scmd.model.heads import r9_calibrate  # noqa: E402
from scmd.model.scmd import TIERS, build  # noqa: E402
from scmd.train.dv import collate_dv  # noqa: E402

#: `[S9.thresholds]`'s R9 bands, restated over the declaration count (mass x the exchangeable point;
#: the argmax rate absolute).
MASS_BAND, ARGMAX_BAND = (0.5, 2.0), (2e-4, 0.30)


def test_the_exchangeable_point_is_declarations_over_the_joint_row():
    assert dv_exchangeable_mass(2560, 100) == pytest.approx(100 / (2560 + 100 + 4))
    t = dv_exchangeable_mass(2560, torch.tensor([0, 7]))
    assert float(t[0]) == 0.0 and float(t[1]) == pytest.approx(7 / 2571)


@pytest.mark.parametrize("name", ["small_v6_dv", "micro_v6_dv", "pilot_v6_dv"])
def test_every_dv_tier_calibrates_r9_over_its_declarations(name):
    assert TIERS[name].r9_calibrate and TIERS[name].init_std == 0.02, "the shipped init is kept"
    # R21: only the decoder cross-attention is drawn larger, and R9 solves after it
    assert TIERS[name].cross_att_init_std == 0.1


def test_the_construction_solve_lands_on_the_restated_target_and_inside_the_bands():
    m = build("small_v6_dv")
    r = m.r9_calibration
    assert r["dv_skipped"] == 0.0 and r["bracketed"] == 1.0 and r["dv_source_real"] == 0.0
    exch = r["exchangeable_mass"]
    assert exch == pytest.approx(dv_exchangeable_mass(m.cfg.v_out, int(r["dv_decl_mean"])))
    assert r["mass_after"] == pytest.approx(r["target_mass"], rel=0.02)
    assert MASS_BAND[0] * exch <= r["mass_after"] <= MASS_BAND[1] * exch
    assert ARGMAX_BAND[0] <= r["argmax_rate"] <= ARGMAX_BAND[1]
    assert r["scale"] > 1.0, "the small init's pointer is under-scaled; R9 lifts it"


def test_a_resolve_on_real_shaped_examples_hits_their_own_declaration_count():
    m = build("small_v6_dv")
    rng = random.Random(3)
    exs = [example_hand()] + [example_random(rng, k=5 + i, i=i) for i in range(3)]
    b = collate_dv(exs, v_out=m.cfg.v_out, ly=12, dynamic_size=2048)
    q0 = m.ptr.ptr_q.weight.detach().clone()
    r = dv_r9_calibrate(m, b, ly=12, source="real")
    # D per example: its entries plus its statement binders (the hand example: 3 entries + h)
    decl = [len(x.entries) + sum(1 for p, d in enumerate(x.dyn)
                                 if x.rank[p] == 1 and x.is_decl[p] and x.kind[p] in (1, 2))
            for x in exs]
    want = sum(decl[i] / (m.cfg.v_out + decl[i] + 4) for i in range(len(exs))) / len(exs)
    assert r["exchangeable_mass"] == pytest.approx(want)
    assert r["dv_source_real"] == 1.0 and r["mass_after"] == pytest.approx(r["target_mass"], rel=0.05)
    assert torch.allclose(m.ptr.ptr_q.weight, q0 * r["scale"])
    assert m.training, "the solve runs in eval() and restores the mode"


def test_the_absent_ok_solver_is_inert_on_finite_logits_and_still_refuses_minus_inf_by_default():
    g = torch.Generator().manual_seed(0)
    v = torch.randn(64, 50, generator=g)
    z = torch.randn(64, 8, generator=g) * 0.1
    a = r9_calibrate(v, z, target_mass=0.05, target_argmax=0.05)
    b = r9_calibrate(v, z, target_mass=0.05, target_argmax=0.05, absent_ok=True)
    assert a == b
    zi = z.clone()
    zi[:, 6:] = float("-inf")
    with pytest.raises(ValueError, match="finite pointer logits"):
        r9_calibrate(v, zi, target_mass=0.05, target_argmax=0.05)
    c = r9_calibrate(v, zi, target_mass=0.05, target_argmax=0.05, absent_ok=True)
    d = r9_calibrate(v, z[:, :6], target_mass=0.05, target_argmax=0.05)
    assert c.spread_scale == pytest.approx(d.spread_scale) and c.balance == pytest.approx(d.balance), \
        "a -inf column is the column's absence"
