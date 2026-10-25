"""R21 (maintainer, 2026-10-25): the decoder CROSS-ATTENTION is drawn at `cross_att_init_std = 0.1` on
the DV tiers only, which closes GAP-M3-006 (`test_model_dv_smoke.py` reads the entry pointer it buys).

`ScmdConfig.cross_att_init_std` (None = `init_std`) is applied INSIDE the shared sorted-name draw, so
it changes the VALUES of the `dec.<i>.cross_att.*` matrices and nothing else: the draw consumes the
same generator stream at any std (`normal_` scales one standard-normal draw), so every other tensor
is its pre-R21 twin's bit for bit, the global RNG is untouched, and R9's DV solve — which runs after
and reads the decoder — is the only other thing that moves (`ptr_q`, `balance`). Non-DV tiers keep
`None`, so they are the pre-R21 model exactly (`test_model_dv_inert.py`'s golden, unregenerated).

`unit` tier: CPU, `small_v6_dv` and `small_v6`.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

torch = pytest.importorskip("torch")

from scmd.model.scmd import (CROSS_ATT_PARAM, SMALL_V6, SMALL_V6_DV, TIERS, Scmd,  # noqa: E402
                             ScmdConfig)

CALIBRATED = {"ptr.ptr_q.weight", "ptr.balance"}


def test_r21_sets_the_cross_attention_init_on_every_dv_tier_and_on_no_other():
    dv = {n for n, c in TIERS.items() if c.dv}
    assert dv == {"pilot_v6_dv", "micro_v6_dv", "small_v6_dv"}
    for n, c in TIERS.items():
        if c.dv:
            assert c.cross_att_init_std == 0.1 and c.init_std == 0.02, n
        else:
            assert c.cross_att_init_std is None, n


def test_the_knob_refuses_a_non_positive_std():
    for bad in (0.0, -0.1):
        with pytest.raises(ValueError, match="cross_att_init_std"):
            replace(SMALL_V6, cross_att_init_std=bad)
    assert isinstance(replace(SMALL_V6, cross_att_init_std=0.05), ScmdConfig)


def _twins(cfg: ScmdConfig, **pre) -> tuple[Scmd, Scmd, torch.Tensor, torch.Tensor]:
    torch.manual_seed(7)
    a = Scmd(cfg)
    ra = torch.get_rng_state()
    torch.manual_seed(7)
    b = Scmd(replace(cfg, **pre))
    return a, b, ra, torch.get_rng_state()


def test_on_a_dv_tier_only_the_cross_attention_moves_scaled_by_five_and_r9_resolves():
    m, pre, r_m, r_pre = _twins(SMALL_V6_DV, cross_att_init_std=None)
    assert torch.equal(r_m, r_pre), "the draw consumes no extra global RNG"
    sd, sp = m.state_dict(), pre.state_dict()
    assert set(sd) == set(sp)
    cross = {n for n in sd if CROSS_ATT_PARAM.match(n) and sd[n].dim() >= 2}
    assert cross == {f"dec.{i}.cross_att.{w}.weight" for i in range(m.cfg.n_dec)
                     for w in ("q", "kv", "o")}
    for n in sd:
        if n in cross:
            assert torch.allclose(sd[n], sp[n] * 5.0, rtol=1e-6, atol=0.0), n
            assert float(sd[n].std()) == pytest.approx(0.1, rel=0.15), n
        elif n not in CALIBRATED:
            assert torch.equal(sd[n], sp[n]), n
    assert m.r9_calibration["bracketed"] == 1.0 and m.r9_calibration["dv_skipped"] == 0.0
    assert m.summary()["dv"]["cross_att_init_std"] == 0.1


def test_none_is_init_std_so_a_non_dv_tier_is_unchanged_bit_for_bit():
    """`None` and an explicit `init_std` build the same model, every tensor equal, R9 included."""
    a, b, ra, rb = _twins(replace(SMALL_V6, r9_calibrate=False),
                          cross_att_init_std=SMALL_V6.init_std)
    assert torch.equal(ra, rb)
    sa, sb = a.state_dict(), b.state_dict()
    assert all(torch.equal(sa[n], sb[n]) for n in sa)
    assert "dv" not in a.summary()


def test_the_knob_acts_on_a_non_dv_config_too_when_set_explicitly():
    """The knob is general (R21 ships it on DV tiers only): set on a flat config it scales the same
    matrices, so a flat arm cannot carry it silently."""
    a, b, _, _ = _twins(replace(SMALL_V6, r9_calibrate=False, cross_att_init_std=0.1),
                        cross_att_init_std=None)
    sa, sb = a.state_dict(), b.state_dict()
    moved = {n for n in sa if not torch.equal(sa[n], sb[n])}
    assert moved and all(CROSS_ATT_PARAM.match(n) for n in moved), sorted(moved)
