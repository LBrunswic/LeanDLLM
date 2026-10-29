"""The v6 tiers (`scmd.model.scmd.PILOT_V6`, `MICRO_V6`, `SMALL_V6`) and their arm: each is its v5e
twin with the ambient500 SHOWN core (`n_core = 500`, `core_shown`) and nothing else moved — the index
pool is the twin's H = 1,024 (maintainer ruling R16, 2026-10-20, which reverts R9's 2,048); V_out is
3,060 and core ids `[2560, 3060)`; R9's exchangeable pointer mass is re-derived for that output
space; the tiers name the `ambient500` arm; and the training side refuses a v6 tier that does not
show its core. The v5e pins (`test_model_v5e_tiers.py`) are untouched: everything here is new.
"""
from __future__ import annotations

from dataclasses import fields, replace
from pathlib import Path

import pytest

pytest.importorskip("torch")

from scmd.model.heads import exchangeable_pointer_mass  # noqa: E402
from scmd.model.scmd import (MICRO_V5E, MICRO_V6, MICRO_V6_TREE, PILOT_V5E, PILOT_V6,  # noqa: E402
                             PILOT_V6_TREE, SMALL_V5E, SMALL_V6, TIERS, V5E_INDEX_POOL, V5E_V_TOK,
                             V6_INDEX_POOL, V6_N_CORE)
from scmd.train import v5e as V  # noqa: E402

V6 = {"pilot_v6": (PILOT_V6, PILOT_V5E), "micro_v6": (MICRO_V6, MICRO_V5E), "small_v6": (SMALL_V6, SMALL_V5E)}
#: A4 on v6 (X-082, R20 2026-10-25): the v6 tier plus the tree decoder (`test_model_tree.py` pins the
#: pairing); they read the ambient500 arm too, so `V6_TIERS` holds them
V6_TREE = {"pilot_v6_tree": (PILOT_V6_TREE, PILOT_V6), "micro_v6_tree": (MICRO_V6_TREE, MICRO_V6)}
#: V-C3a on v6 (WP-S2, 2026-10-26): the v6 tier plus the mention-graph block and its graph-blind twin
#: (`test_model_slot_graph_wiring.py` pins the pairing); they read the ambient500 arm, so `V6_TIERS`
#: holds them too
V6_MGRAPH = ("pilot_v6_mgraph", "pilot_v6_mgraph_attend", "micro_v6_mgraph", "micro_v6_mgraph_attend",
             "small_v6_mgraph")


def _differing(a, b) -> list[str]:
    return [f.name for f in fields(a) if getattr(a, f.name) != getattr(b, f.name)]


@pytest.mark.parametrize("name", sorted(V6))
def test_a_v6_tier_is_its_v5e_twin_with_the_shown_ambient_core_alone(name):
    tier, twin = V6[name]
    assert TIERS[name] is tier
    assert sorted(_differing(twin, tier)) == ["core_shown", "n_core"]
    # R16 (2026-10-20): H back to the twin's 1,024 — the rule on the encode view's fitted ids
    assert tier.index_pool == V6_INDEX_POOL == twin.index_pool == V5E_INDEX_POOL == 1024
    assert tier.n_core == V6_N_CORE == 500 and tier.core_shown and tier.anchor == "late"
    assert tier.vocab_size == V5E_V_TOK == 2560 and tier.v_out == 3060
    # the core ids are the tied table's rows [V_tok, V_out)
    assert (tier.vocab_size, tier.v_out) == (2560, 2560 + 500)
    # no parameter is added by the switch; the core rows are
    assert tier.expected_params() - replace(tier, n_core=0, core_shown=False).expected_params() == 500 * tier.d


#: R16 (2026-10-20), re-derived [d] by `expected_params` and checked against the built module below:
#: the parameter counts at H = 1,024 (WP-K's report: the R9 move to 2,048 added 1,024 read-only index
#: rows of `d` each — 48,268,801 / 7,939,841 / 456,625 — and R16 takes them back out).
V6_PARAMS = {"pilot_v6": 47_744_513, "micro_v6": 7_677_697, "small_v6": 407_473}
#: what R9's H = 2,048 would have given, kept so the revert is checked in both directions
V6_PARAMS_R9 = {"pilot_v6": 48_268_801, "micro_v6": 7_939_841, "small_v6": 456_625}


@pytest.mark.parametrize("name", sorted(V6))
def test_h_1024_is_r16s_and_the_index_table_is_all_h_moves(name):
    """Index tokens and `<c>` are INPUT-only ids after the pointers, so H moves `index_base + H`
    (`<c>`), the input id space and the parameter count by `(H' - H) d` — and NOT `V_out`, the pointer
    ids `[V_out, V_out + k_max)`, `out_dim`, or R9's exchangeable mass. R16 puts every v6 tier at
    1,024; R9's 2,048 is re-derived beside it so the revert is checked, not asserted."""
    tier = TIERS[name]
    at_2048 = replace(tier, index_pool=2048)
    assert (tier.expected_params(), at_2048.expected_params()) == (V6_PARAMS[name], V6_PARAMS_R9[name])
    assert at_2048.expected_params() - tier.expected_params() == 1024 * tier.d
    assert (tier.v_out, tier.out_dim, tier.index_base) == (at_2048.v_out, at_2048.out_dim, at_2048.index_base) \
        == (3060, 3188, 3188)
    assert (tier.overflow_id, at_2048.overflow_id) == (4212, 5236)
    assert (tier.in_dim, at_2048.in_dim) == (4213, 5237)
    assert exchangeable_pointer_mass(tier.v_out, tier.k_max) == exchangeable_pointer_mass(at_2048.v_out, at_2048.k_max)
    assert tier.matched_ar().expected_params() == V6_PARAMS[name]


@pytest.mark.parametrize("name", sorted(V6))
def test_each_v6_module_builds_at_the_formulas_count(name):
    """The built module (R9's pointer solve skipped — it writes no parameter count) has exactly
    `expected_params()` parameters and a 1,025-row index table (H + `<c>`)."""
    import torch
    from unittest import mock
    from scmd.model.scmd import Scmd
    torch.manual_seed(0)
    with mock.patch.object(Scmd, "_calibrate_pointer", lambda self, gen: {}):
        m = Scmd(replace(TIERS[name], r9_calibrate=False))
    assert sum(p.numel() for p in m.parameters()) == V6_PARAMS[name]
    assert m.encoder.index.num_embeddings == 1024 + 1


def test_the_small_v6_module_calibrates_r9_at_h_1024():
    import torch
    from scmd.model.scmd import Scmd
    torch.manual_seed(0)
    m = Scmd(SMALL_V6)
    assert sum(p.numel() for p in m.parameters()) == V6_PARAMS["small_v6"]
    r9 = m.r9_calibration
    assert r9["bracketed"] == 1.0 and r9["target_mass"] == pytest.approx(128 / (3060 + 128))
    assert r9["mass_after"] == pytest.approx(r9["target_mass"], rel=0.02)


#: What R9's solve records for the built pilot_v6 module at WP-M's H (V05-01's probe, node1, torch
#: 2.10 CPU). The construction draws off a generator seeded by the config (`_init_parameters`), so
#: these re-derive; the tolerance absorbs a BLAS difference, not a calibration batch drawn over
#: another id range or slot-length law.
PILOT_V6_R9 = {"scale": 7.692248, "balance": 0.992837, "mass_before": 0.03065,
               "mass_after": 0.04019, "argmax_rate": 0.041016}


@pytest.mark.cpu_int
@pytest.mark.parametrize("arm", ["scmd", "matched_ar"])
def test_the_pilot_v6_module_lands_r9_in_its_own_band(arm, gates):
    """The trunk tier built unpatched (WP-M V05-01): the formula's parameter count, no `K = 128`
    axis, and the R9 solve aimed at pilot_v6's own `K/(V_out + K)` at `V_out = 3,060`, landing
    inside `[S9]`'s pre-registered bands — mass in `[0.5, 2.0]` x that figure, argmax rate in
    `[2e-4, 0.30]` — for the model and its matched AR arm. The small_v6 test above is `d = 48` and
    the v5e pilot arms show no core, so nothing else executes pilot_v6's solve."""
    from scmd.model.scmd import Scmd

    th = gates["S9"]["thresholds"]
    m = Scmd(PILOT_V6 if arm == "scmd" else PILOT_V6.matched_ar())
    c = m.cfg
    assert m.n_params() == c.expected_params() == V6_PARAMS["pilot_v6"]
    m.assert_no_k_axis()
    r = m.r9_calibration
    exch = exchangeable_pointer_mass(c.v_out, c.k_max)
    assert exch == pytest.approx(128 / (3060 + 128))
    assert r["exchangeable_mass"] == pytest.approx(exch) and r["cal_k"] == c.k_max == 128
    assert r["bracketed"] == 1.0, r
    lo, hi = float(th["r9_init_ptr_mass_lo"]), float(th["r9_init_ptr_mass_hi"])
    assert lo * exch <= r["mass_after"] <= hi * exch, r
    assert float(th["r9_init_ptr_argmax_lo"]) <= r["argmax_rate"] <= float(
        th["r9_init_ptr_argmax_hi"]), r
    if arm == "scmd":
        got = {k: r[k] for k in PILOT_V6_R9}
        assert got == pytest.approx(PILOT_V6_R9, rel=2e-3), got


def test_r9s_exchangeable_mass_on_the_v6_output_space():
    """`K / (V_out + K)` at `k_max = 128` and `V_out = 3,060`: 0.04015 [d] — below every v5e arm's,
    because the output space is wider (the band is [0.5, 2.0] times this figure)."""
    for name in V6:
        c = TIERS[name]
        assert exchangeable_pointer_mass(c.v_out, c.k_max) == pytest.approx(128 / (3060 + 128))
    assert round(128 / (3060 + 128), 5) == 0.04015
    assert 128 / (3060 + 128) < 128 / (2560 + 164 + 128)


def test_the_v6_tiers_name_the_ambient500_arm_and_its_list_is_a_core_list_of_500_when_committed():
    for name in (*V6, *V6_TREE):
        assert V.arm_of(name) == V.V6_ARM == "ambient500"
    assert V.V6_TIERS == frozenset(V6) | frozenset(V6_TREE) | frozenset(V6_MGRAPH)
    assert "ambient500" not in V.CORE_LIST_OF_ARM, "the arm's own file is its list"
    p = V.committed_cores_root() / "ambient500.json"
    if p.is_file():
        from scmd.data.view.core import Core
        core = Core.load(p)
        assert core.arm == "ambient500" and len(core) == V6_N_CORE


def test_the_training_side_refuses_a_v6_tier_without_a_shown_core(tmp_path):
    """`contract` names the problem for a v6 tier label whose config hides the core, and
    `resolve_arm` refuses the ambient500 arm outright on such a config."""
    from tests.unit.test_train_v5e import DB, build_view
    hidden = replace(PILOT_V6, core_shown=False)
    man = {"tokenizer": {"name": "cst2k", "tokenizer_id": V.repo_cst2k_id(), "vocab_size": 2560, "self_id": 9,
                         "stage": "fitted"},
           "stage": "encode", "view": {"view_id": "v" * 64, "database_id": DB,
                                       "spec": {"view": {"database_id": DB}, "tokenizer": {"key": "cst2k", "stage": "encode"},
                                                "geometry": {"lt": 1024, "ly": 512, "lp": 256, "k_max": 128,
                                                             "index_pool": 1024}}}}
    _i, problems = V.contract(man, hidden, tokenizer_key="cst2k", tier_label="pilot_v6")
    assert any("core_shown" in p for p in problems), problems
    info, ok = V.contract(man, PILOT_V6, tokenizer_key="cst2k", tier_label="pilot_v6")
    assert not any("core_shown" in p for p in ok), ok
    # R16: the v6 tier's H equals the view's audited 1,024, so nothing is recorded beyond the view's
    # value (the R9 relaxation for a LARGER model pool stays, `test_train_v5e.py`)
    assert not any("index_pool" in p for p in ok), ok
    assert info["view_index_pool"] == 1024 and "model_index_pool" not in info
    _i, v5e = V.contract(man, PILOT_V5E, tokenizer_key="cst2k", tier_label="pilot_v5e")
    assert not any("core_shown" in p for p in v5e)
    from scmd.data.view.shard2 import Shard2
    view = build_view(tmp_path / "v")
    with pytest.raises(V.V5eError, match="core_shown"):
        V.resolve_arm("ambient500", Shard2(view), hidden, database_id=DB, cores_root=tmp_path)


def test_the_tiers_are_told_apart_by_their_weights():
    from scmd.eval.smoke import UNDECIDABLE_FROM_WEIGHTS, tier_key
    for name in (*V6, *V6_TREE):
        assert name not in UNDECIDABLE_FROM_WEIGHTS
        assert [n for n, c in TIERS.items() if tier_key(c) == tier_key(TIERS[name])] == [name]
