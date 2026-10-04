"""corpus v5e's tiers and configs: the first v5e pilot, its three D7 arms, and the two smoke rungs.

The plan fixes the pilot's geometry (`V = V_tok + N_core`, `Lt` 256, `k_max` 128, `H` 512, 10 roles,
late anchoring) and the arms (no named core, the Lean core, the top 100). What is asserted here is
that the registry says exactly that and nothing else: the arms differ in `n_core` alone, their
configs differ in the two names that select them, R9's unit is computed per arm from each arm's own
output space, and every tier is told apart by its own weights. The pilot-width builds are in the
`cpu` tier, where constructing three 40M-parameter models with an R9 solve at `K = 128` belongs.
"""

from __future__ import annotations

from dataclasses import fields
from pathlib import Path

import pytest

pytest.importorskip("torch")

from scmd.eval.smoke import tier_key, tier_of_checkpoint  # noqa: E402
from scmd.model.heads import exchangeable_pointer_mass  # noqa: E402
from scmd.model.scmd import (  # noqa: E402
    MICRO,
    MICRO_V5E,
    PILOT,
    PILOT_V5E,
    PILOT_V5E_LEANCORE,
    PILOT_V5E_TOP100,
    SMALL,
    SMALL_V5E,
    TIERS,
    V5E_LEAN_CORE_N_CORE_PLACEHOLDER,
    V5E_TOP100_N_CORE,
    V5E_V_TOK,
)

CONFIGS = Path(__file__).resolve().parents[2] / "configs"
ARMS = {"none": "pilot_v5e", "leancore": "pilot_v5e_leancore", "top100": "pilot_v5e_top100"}


def _differing(a, b) -> list[str]:
    return [f.name for f in fields(a) if getattr(a, f.name) != getattr(b, f.name)]


def test_the_v5e_pilot_is_the_plans_geometry_at_the_pilots_width():
    c = PILOT_V5E
    assert (c.vocab_size, c.lt, c.k_max, c.index_pool, c.n_roles, c.anchor, c.n_core) == (
        V5E_V_TOK, 256, 128, 512, 10, "late", 0)
    assert V5E_V_TOK in (2048, 2560), "cst2k's pre-registered V rule"
    assert (c.d, c.h, c.n_enc, c.n_dec, c.ly, c.lp) == (PILOT.d, PILOT.h, PILOT.n_enc, PILOT.n_dec,
                                                         PILOT.ly, PILOT.lp)
    assert c.mem_len == 256 + 128 * 80 == 10_496
    assert sorted(_differing(PILOT, c)) == sorted(
        ["vocab_size", "lt", "k_max", "index_pool", "n_roles", "anchor"])


def test_the_three_d7_arms_differ_in_n_core_alone():
    for arm, n_core in ((PILOT_V5E_LEANCORE, V5E_LEAN_CORE_N_CORE_PLACEHOLDER),
                        (PILOT_V5E_TOP100, V5E_TOP100_N_CORE)):
        assert _differing(PILOT_V5E, arm) == ["n_core"]
        assert arm.n_core == n_core and arm.vocab_size == PILOT_V5E.vocab_size
        assert arm.v_out == V5E_V_TOK + n_core
    assert V5E_TOP100_N_CORE == 100


@pytest.mark.parametrize("arm,v_out,mass", [
    ("pilot_v5e", 2048, 128 / 2176),
    ("pilot_v5e_top100", 2148, 128 / 2276),
    ("pilot_v5e_leancore", 2048 + V5E_LEAN_CORE_N_CORE_PLACEHOLDER,
     128 / (2048 + V5E_LEAN_CORE_N_CORE_PLACEHOLDER + 128)),
])
def test_r9s_exchangeable_mass_is_each_arms_own_k_over_v_out_plus_k(arm, v_out, mass):
    """R9 per arm: `[S9]`'s band is `[0.5, 2.0]` times `K/(V+K)`, and on the v5e layout `V` is the
    arm's whole written vocabulary `V_out`. The plan's figure for the `none` arm, K/(V+K) ≈ 0.059 at
    `k_max` 128, is the first row; a core arm's is lower because its output space is wider."""
    c = TIERS[arm]
    assert c.v_out == v_out
    assert exchangeable_pointer_mass(c.v_out, c.k_max) == pytest.approx(mass)
    if arm == "pilot_v5e":
        assert round(mass, 4) == 0.0588 and round(mass, 3) == 0.059


def test_the_smoke_rungs_carry_the_pilots_data_contract_at_micro_and_small_width():
    for rung, base in ((MICRO_V5E, MICRO), (SMALL_V5E, SMALL)):
        assert sorted(_differing(PILOT_V5E, rung)) == sorted(
            f for f in ("d", "h", "n_enc", "n_dec") if getattr(PILOT_V5E, f) != getattr(base, f))
        assert (rung.d, rung.h, rung.n_enc, rung.n_dec) == (base.d, base.h, base.n_enc, base.n_dec)


@pytest.mark.parametrize("name", ["pilot_v5e", "pilot_v5e_leancore", "pilot_v5e_top100",
                                  "micro_v5e", "small_v5e"])
def test_every_v5e_tier_is_recoverable_from_its_own_weights_and_the_arms_do_not_collide(name):
    """The arms share every field but `n_core`, so a key on `vocab_size` would make them one tier.
    The key reads the tied table's rows, `V_tok + n_core`, as `tier_of_checkpoint` reads them off
    `encoder.emb.weight`."""

    class _T:
        def __init__(self, *shape: int) -> None:
            self.shape = shape

    c = TIERS[name]
    w = {"model/encoder.emb.weight": _T(c.v_out, c.d),
         "model/encoder.pos_enc.weight": _T(max(c.lt, c.lp), c.d),
         "model/pos_dec.weight": _T(c.ly, c.d),
         "model/ptr.ptr_k.weight": _T(c.d, c.d)}
    w.update({f"model/encoder.layers.{i}.n1.weight": _T(c.d) for i in range(c.n_enc)})
    w.update({f"model/dec.{i}.n1.weight": _T(c.d) for i in range(c.n_dec)})
    assert tier_of_checkpoint(w) == name
    keys = {tier_key(TIERS[a]) for a in ARMS.values()}
    assert len(keys) == 3


@pytest.mark.parametrize("name", ["pilot40m-v5e", "pilot40m-v5e-none", "pilot40m-v5e-leancore",
                                  "pilot40m-v5e-top100", "micro-v5e", "tiny-v5e"])
def test_every_v5e_config_resolves_into_a_runspec_on_a_v5e_model_tier(name):
    from scmd.train import run as R

    spec = R.RunSpec.load(CONFIGS / f"{name}.toml")
    assert spec.tier == name
    assert TIERS[spec.model_tier].index_pool == 512 and TIERS[spec.model_tier].anchor == "late"
    assert spec.tokenizer == "cst2k" and spec.source == "shards"


def test_the_three_arm_configs_differ_in_their_two_names_alone():
    """A D7 contrast whose arms also differed in batch, schedule or data would measure that too."""
    from scmd.train import run as R

    base = R.RunSpec.load(CONFIGS / "pilot40m-v5e.toml").resolved
    for arm, model_tier in ARMS.items():
        got = R.RunSpec.load(CONFIGS / f"pilot40m-v5e-{arm}.toml").resolved
        diff = {(t, k) for t in got if isinstance(got[t], dict)
                for k in set(got[t]) | set(base.get(t, {}))
                if got[t].get(k) != base.get(t, {}).get(k)}
        top = {k for k in got if not isinstance(got[k], dict) and got[k] != base.get(k)}
        assert top == set()
        assert diff <= {("run", "tier"), ("run", "model_tier")}, (arm, diff)
        assert got["run"]["model_tier"] == model_tier


@pytest.mark.cpu_int
@pytest.mark.parametrize("arm", sorted(ARMS.values()))
def test_each_pilot_arm_builds_counts_its_parameters_and_lands_r9_in_its_own_band(arm, gates):
    """At the pilot's width: the parameter count is the formula, no parameter has a `K = 128` axis,
    and the R9 solve aims at THIS arm's `K/(V_out + K)` and lands inside `[S9]`'s pre-registered
    bands — mass in `[0.5, 2.0]` x that figure, argmax rate in `[2e-4, 0.30]`."""
    from scmd.model.scmd import Scmd

    th = gates["S9"]["thresholds"]
    m = Scmd(TIERS[arm])
    c = m.cfg
    assert m.n_params() == c.expected_params()
    m.assert_no_k_axis()
    r = m.r9_calibration
    exch = exchangeable_pointer_mass(c.v_out, c.k_max)
    assert r["exchangeable_mass"] == pytest.approx(exch) and r["cal_k"] == c.k_max
    assert r["bracketed"] == 1.0, r
    lo, hi = float(th["r9_init_ptr_mass_lo"]), float(th["r9_init_ptr_mass_hi"])
    assert lo * exch <= r["mass_after"] <= hi * exch, r
    assert float(th["r9_init_ptr_argmax_lo"]) <= r["argmax_rate"] <= float(
        th["r9_init_ptr_argmax_hi"]), r
