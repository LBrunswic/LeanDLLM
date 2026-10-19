"""The v6 tiers (`scmd.model.scmd.PILOT_V6`, `MICRO_V6`, `SMALL_V6`) and their arm: each is its v5e
twin with the ambient500 SHOWN core (`n_core = 500`, `core_shown`) and nothing else moved; V_out is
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
from scmd.model.scmd import (MICRO_V5E, MICRO_V6, PILOT_V5E, PILOT_V6, SMALL_V5E, SMALL_V6,  # noqa: E402
                             TIERS, V5E_V_TOK, V6_N_CORE)
from scmd.train import v5e as V  # noqa: E402

V6 = {"pilot_v6": (PILOT_V6, PILOT_V5E), "micro_v6": (MICRO_V6, MICRO_V5E), "small_v6": (SMALL_V6, SMALL_V5E)}


def _differing(a, b) -> list[str]:
    return [f.name for f in fields(a) if getattr(a, f.name) != getattr(b, f.name)]


@pytest.mark.parametrize("name", sorted(V6))
def test_a_v6_tier_is_its_v5e_twin_with_the_shown_ambient_core_alone(name):
    tier, twin = V6[name]
    assert TIERS[name] is tier
    assert sorted(_differing(twin, tier)) == ["core_shown", "n_core"]
    assert tier.n_core == V6_N_CORE == 500 and tier.core_shown and tier.anchor == "late"
    assert tier.vocab_size == V5E_V_TOK == 2560 and tier.v_out == 3060
    # the core ids are the tied table's rows [V_tok, V_out)
    assert (tier.vocab_size, tier.v_out) == (2560, 2560 + 500)
    # no parameter is added by the switch; the core rows are
    assert tier.expected_params() - replace(tier, n_core=0, core_shown=False).expected_params() == 500 * tier.d


def test_r9s_exchangeable_mass_on_the_v6_output_space():
    """`K / (V_out + K)` at `k_max = 128` and `V_out = 3,060`: 0.04015 [d] — below every v5e arm's,
    because the output space is wider (the band is [0.5, 2.0] times this figure)."""
    for name in V6:
        c = TIERS[name]
        assert exchangeable_pointer_mass(c.v_out, c.k_max) == pytest.approx(128 / (3060 + 128))
    assert round(128 / (3060 + 128), 5) == 0.04015
    assert 128 / (3060 + 128) < 128 / (2560 + 164 + 128)


def test_the_v6_tiers_name_the_ambient500_arm_and_its_list_is_a_core_list_of_500_when_committed():
    for name in V6:
        assert V.arm_of(name) == V.V6_ARM == "ambient500"
    assert V.V6_TIERS == frozenset(V6)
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
    _i, ok = V.contract(man, PILOT_V6, tokenizer_key="cst2k", tier_label="pilot_v6")
    assert not any("core_shown" in p for p in ok), ok
    _i, v5e = V.contract(man, PILOT_V5E, tokenizer_key="cst2k", tier_label="pilot_v5e")
    assert not any("core_shown" in p for p in v5e)
    from scmd.data.view.shard2 import Shard2
    view = build_view(tmp_path / "v")
    with pytest.raises(V.V5eError, match="core_shown"):
        V.resolve_arm("ambient500", Shard2(view), hidden, database_id=DB, cores_root=tmp_path)


def test_the_tiers_are_told_apart_by_their_weights():
    from scmd.eval.smoke import UNDECIDABLE_FROM_WEIGHTS, tier_key
    for name in V6:
        assert name not in UNDECIDABLE_FROM_WEIGHTS
        assert [n for n, c in TIERS.items() if tier_key(c) == tier_key(TIERS[name])] == [name]
