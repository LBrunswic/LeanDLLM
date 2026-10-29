"""corpus v5e's tiers and configs: the first v5e pilot, its three D7 arms, and the two smoke rungs.

The plan fixes the pilot's geometry (`V = V_tok + N_core`, `Lt` 256, `k_max` 128, `H` 1,024 — the training view's, D1's rule — late
anchoring) and the arms (no named core, the Lean core, the top 100); the role table is 11 rows, as
agreed with the view side (pad, target, nine slot kinds). What is asserted here is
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
    V5E_LEAN_CORE_N_CORE,
    V5E_N_ROLES,
    V5E_TOP100_N_CORE,
    V5E_V_TOK,
)

CONFIGS = Path(__file__).resolve().parents[2] / "configs"
ARMS = {"none": "pilot_v5e", "leancore": "pilot_v5e_leancore", "top100": "pilot_v5e_top100"}


def _differing(a, b) -> list[str]:
    return [f.name for f in fields(a) if getattr(a, f.name) != getattr(b, f.name)]


def test_the_v5e_pilot_is_the_ruled_geometry_at_the_pilots_width():
    """The maintainer's rulings of 2026-10-05 (`doc/v5e-review-2026-10-05.md` §5–§8): the decoder
    gets the depth (2 + 9 at the pilot's width), the canvases are re-sized for cst2k's fitted lengths
    (Lt 1,024, Ly 512, slots up to 256 packed, the pointer key over the own statement)."""
    c = PILOT_V5E
    assert (c.vocab_size, c.lt, c.ly, c.lp, c.k_max, c.index_pool, c.n_roles, c.anchor,
            c.n_core) == (V5E_V_TOK, 1024, 512, 256, 128, 1024, V5E_N_ROLES, "late", 0)
    assert V5E_V_TOK == 2560, "cst2k's V by the pre-registered rule: its base measured 1,846 > 1,536"
    assert (c.d, c.h) == (PILOT.d, PILOT.h)
    assert (c.n_enc, c.n_dec) == (2, 9), "the decoder gets the depth (review §8)"
    assert (c.slot_pack, c.pool_own, c.ptr_gate) == (True, True, False)
    assert sorted(_differing(PILOT, c)) == sorted(
        ["vocab_size", "lt", "ly", "lp", "k_max", "n_enc", "n_dec", "index_pool", "n_roles",
         "anchor", "slot_pack", "pool_own"])


def test_the_v5e_pilot_parameter_count_is_the_ruled_body_plus_its_position_tables():
    """47,029,761 is the 2 + 9 body at V 2,560 and H 1,024 (iso with every earlier pilot); the
    position tables at Lt 1,024 / Ly 512 add 458,752 rows' worth. Stated, not measured, so a stray
    parameter fails here rather than widening the pilot."""
    from dataclasses import replace
    c = PILOT_V5E
    assert c.expected_params() == 47_488_513
    body = replace(c, lt=256, ly=384, lp=80)
    assert body.expected_params() == 47_029_761
    assert c.expected_params() - body.expected_params() == c.d * ((1024 - 256) + (512 - 384))


def test_the_role_table_is_pad_target_and_the_views_nine_slot_kinds_on_every_v5e_tier():
    """Agreed with the view side (2026-10-04): 0 pad, 1 target, 2..10 the nine row kinds — theorem,
    definition, structure or inductive, class, constructor, projection, instance, axiom or opaque,
    other. The smoke rungs read the same view, so they carry the same table."""
    from scmd.model.encoder import ROLE_FIRST_KIND, ROLE_PAD, ROLE_TARGET

    assert (ROLE_PAD, ROLE_TARGET, ROLE_FIRST_KIND) == (0, 1, 2)
    assert V5E_N_ROLES == 11 and V5E_N_ROLES - ROLE_FIRST_KIND == 9
    for name in ("pilot_v5e", "pilot_v5e_leancore", "pilot_v5e_top100", "micro_v5e",
                 "small_v5e", "micro_v5e_gate"):
        assert TIERS[name].n_roles == V5E_N_ROLES, name


def test_the_role_table_reads_the_views_last_kind_and_refuses_one_past_it():
    """Every agreed id is a row: the view's last kind, 10 ("other"), encodes under the tiers' table
    size, and 11 — a twelfth role the view does not have — reaches the table out of range and raises
    rather than being clamped. Literal ids, so a table that shrank back to the plan's 10 rows fails
    here on the view's own "other"."""
    import torch

    from scmd.model.objective import encode_batch
    from scmd.model.scmd import Scmd, ScmdConfig

    c = ScmdConfig(vocab_size=64, d=24, h=2, n_enc=1, n_dec=1, lt=12, ly=10, lp=6, k_max=8,
                   index_pool=16, n_roles=V5E_N_ROLES, anchor="late")
    m = Scmd(c).eval()
    lens = torch.tensor([[4, 4, 0, 0, 0, 0, 0, 0]])
    prem = torch.full((1, 8, 6), 9)
    prem[0, 0, 0], prem[0, 1, 0] = c.index_base + 3, c.index_base + 5
    bt = {"target": torch.full((1, 12), 9), "target_mask": torch.ones(1, 12, dtype=torch.bool),
          "premise": prem, "premise_len": lens, "premise_mask": lens > 0,
          "slot_handle": torch.tensor([[3, 5, -1, -1, -1, -1, -1, -1]]),
          "premise_role": torch.tensor([[10, 2, 0, 0, 0, 0, 0, 0]]),       # other, theorem
          "proof": torch.full((1, 10), 9)}
    with torch.no_grad():
        encode_batch(m, bt)
        bt["premise_role"] = torch.tensor([[11, 2, 0, 0, 0, 0, 0, 0]])
        with pytest.raises(IndexError):
            encode_batch(m, bt)


def test_the_three_d7_arms_differ_in_n_core_alone():
    for arm, n_core in ((PILOT_V5E_LEANCORE, V5E_LEAN_CORE_N_CORE),
                        (PILOT_V5E_TOP100, V5E_TOP100_N_CORE)):
        assert _differing(PILOT_V5E, arm) == ["n_core"]
        assert arm.n_core == n_core and arm.vocab_size == PILOT_V5E.vocab_size
        assert arm.v_out == V5E_V_TOK + n_core
    assert V5E_TOP100_N_CORE == 100


@pytest.mark.parametrize("arm,v_out,mass", [
    ("pilot_v5e", 2560, 128 / 2688),
    ("pilot_v5e_top100", 2660, 128 / 2788),
    ("pilot_v5e_leancore", 2560 + V5E_LEAN_CORE_N_CORE,
     128 / (2560 + V5E_LEAN_CORE_N_CORE + 128)),
])
def test_r9s_exchangeable_mass_is_each_arms_own_k_over_v_out_plus_k(arm, v_out, mass):
    """R9 per arm: `[S9]`'s band is `[0.5, 2.0]` times `K/(V+K)`, and on the v5e layout `V` is the
    arm's whole written vocabulary `V_out`. The bands moved with cst2k's V (2,048 -> 2,560,
    2026-10-04): the plan's ≈ 0.059 for the `none` arm was K/(V+K) at V = 2,048; at 2,560 it is
    0.0476. A core arm's is lower because its output space is wider."""
    c = TIERS[arm]
    assert c.v_out == v_out
    assert exchangeable_pointer_mass(c.v_out, c.k_max) == pytest.approx(mass)
    if arm == "pilot_v5e":
        assert round(mass, 4) == 0.0476


def test_the_smoke_rungs_carry_the_pilots_data_contract_at_micro_and_small_width():
    """The rungs differ from the pilot in width and depth only. MICRO's width with the pilot's
    decoder-heavy proportion (1 + 5, the emission probe's rung); SMALL's width and depth as before."""
    for rung, base, depth in ((MICRO_V5E, MICRO, (1, 5)), (SMALL_V5E, SMALL, (SMALL.n_enc,
                                                                              SMALL.n_dec))):
        assert sorted(_differing(PILOT_V5E, rung)) == sorted(
            f for f in ("d", "h", "n_enc", "n_dec")
            if getattr(PILOT_V5E, f) != getattr(rung, f))
        assert (rung.d, rung.h) == (base.d, base.h)
        assert (rung.n_enc, rung.n_dec) == depth


def test_the_gated_micro_rung_is_the_micro_rung_plus_the_pointer_gate_alone():
    from scmd.model.scmd import MICRO_V5E_GATE
    assert _differing(MICRO_V5E, MICRO_V5E_GATE) == ["ptr_gate"]
    assert MICRO_V5E_GATE.expected_params() - MICRO_V5E.expected_params() == MICRO_V5E.d + 1


@pytest.mark.parametrize("name", ["pilot_v5e", "pilot_v5e_leancore", "pilot_v5e_top100",
                                  "micro_v5e", "small_v5e", "micro_v5e_gate"])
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
    if c.ptr_gate:
        w["model/ptr.gate.weight"] = _T(1, c.d)
    from scmd.eval.smoke import UNDECIDABLE_FROM_WEIGHTS
    # `pilot_v5e_leancore` shares its shapes with [S43h]'s `pilot_v5e_leancore_shown` (a forward-pass
    # switch), so both are DECLARED, never inferred: the weights answer `None`.
    assert tier_of_checkpoint(w) == (None if name in UNDECIDABLE_FROM_WEIGHTS else name)
    keys = {tier_key(TIERS[a]) for a in ARMS.values()}
    assert len(keys) == 3


@pytest.mark.parametrize("name", ["pilot40m-v5e", "pilot40m-v5e-none", "pilot40m-v5e-leancore",
                                  "pilot40m-v5e-top100", "micro-v5e", "tiny-v5e",
                                  "micro-v5e-emit-base", "micro-v5e-emit-eos",
                                  "micro-v5e-emit-gate", "micro-v5e-emit-eosgate"])
def test_every_v5e_config_resolves_into_a_runspec_on_a_v5e_model_tier(name):
    from scmd.train import run as R

    spec = R.RunSpec.load(CONFIGS / f"{name}.toml")
    assert spec.tier == name
    assert TIERS[spec.model_tier].index_pool == 1024 and TIERS[spec.model_tier].anchor == "late"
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
