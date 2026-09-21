"""P17's pre-registration and the code that executes it.

The rules read every threshold from `tests/fixtures/p17_prereg.json`; these tests build synthetic
Phase-0 records that sit on each side of each threshold and check the branch taken.
"""

from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent.parent
spec = importlib.util.spec_from_file_location("p17_rules", REPO / "tools" / "p17_rules.py")
rules = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rules)
PRE = rules.load_prereg()


def scheme_row(**kw):
    row = {"grad_norm_mean_big": 0.4, "cos_update_vs_base": 1.0, "cos_update_vs_content": 0.98,
           "cos_update_vs_pointer": 0.16, "frac_coords_eps_dominated": 0.10,
           "grad_norm_share_vs_base": 1.0}
    row.update(kw)
    return row


def record(run, step, *, delta=0.0, content_gain=0.0, weighted_norm=3.0, S_peak=0.5, S_step=0.5,
           B=100.0, A=4.0, gsnr_ptr=0.3, ptr_share=0.07, sam=(0.1,), eps_rise=0.0):
    schemes = {"base": scheme_row(), "class:pointer": scheme_row(grad_norm_share_vs_base=ptr_share)}
    for w in PRE["rules"]["pad_grid"]["candidates"]:
        scale = {0.3: 0.2, 0.1: 0.5, 0.03: 0.8, 0.01: 1.0}[w]
        schemes[f"pad:w={w:g}"] = scheme_row(cos_update_vs_base=1 - delta * scale,
                                             cos_update_vs_content=0.98 + content_gain * scale,
                                             frac_coords_eps_dominated=0.10 + eps_rise)
        schemes[f"pad:w={w:g}:weighted"] = scheme_row(grad_norm_mean_big=weighted_norm,
                                                      frac_coords_eps_dominated=0.10 + eps_rise)
    for p, g in zip(PRE["rules"]["cart_p"]["candidates"], (0.001, 0.02, 0.01, 0.03), strict=True):
        schemes[f"cart:p={p:g}"] = scheme_row(cos_update_vs_content=0.98 + g,
                                              cos_update_vs_pointer=0.16 - (0.05 if p == 0.5 else 0))
    return {"run": run, "step": step, "schemes": schemes,
            "noise_scale": {"base": {"__all__": {"B_simple": B}}},
            "line_probe": {"alpha_star_over_lr": A},
            "curvature": {"autograd": {"S_over_adam_threshold_at_peak": S_peak,
                                       "S_over_adam_threshold_at_step": S_step,
                                       "raw": {"lambda_max": 10.0}}},
            "gsnr": {"ptr": {"median": gsnr_ptr}, "dec_mat": {"median": 0.3}, "enc_mat": {"median": 0.3},
                     "emb": {"median": 0.3}},
            "sam_gap": {"train": {"gap_rho=0.05": sam[0]}},
            "class_split": {"tail": {"mass_frac": 0.012}}}


def records(**kw):
    points = {tuple(p) for p in PRE["rules"]["reference_checkpoints"] + PRE["rules"]["peak_checkpoints"]}
    points |= {("s17-pilot40m-scmd", 263800), ("s37-v2-control", 26380), ("s37-v2-control", 216316)}
    return {(r, s): record(r, s, **kw) for r, s in points}


def test_every_threshold_the_code_reads_is_in_the_fixture():
    r = PRE["rules"]
    for key in ("pad_grid", "pad_norm", "eps", "cart_p", "peak_lr", "phase2_admission",
                "reference_checkpoints", "peak_checkpoints"):
        assert key in r
    assert PRE["amendments"] == [] or all("at" in a and "what" in a for a in PRE["amendments"])
    # amendment-scoped thresholds are read the same way and must be pinned the same way
    spread = next(a for a in PRE["amendments"] if "phase0b" in a)["phase0b"]["rule_spread"]
    for key in ("classical_beta", "fallback_ratio", "block_steps"):
        assert key in spread
    sde = next(a for a in reversed(PRE["amendments"])
               if "phase0c_revised" in a)["phase0c_revised"]["rule_sde"]
    for key in ("max_collapse_ratio", "max_identity_residual", "min_replicas", "min_m_range"):
        assert key in sde
    v2 = next(a for a in reversed(PRE["amendments"])
              if "phase0d" in a)["phase0d"]["rule_sde_v2"]
    for key in ("max_collapse_ratio", "max_identity_residual", "min_replicas", "min_m_range",
                "min_group_for_loo"):
        assert key in v2


def test_the_fixture_was_declared_before_its_measurements():
    assert PRE["declared_at"].startswith("2026-09-16")
    assert "a8d8836" in PRE["plan"] and "bd15760" in PRE["plan"]


def test_a_flat_prediction_is_null_and_falls_back_to_one_weight():
    g = rules.pad_grid(records(delta=0.001, content_gain=0.0), PRE)
    assert g["predicted_null"] and g["w_a"] == 0.1 and g["w_b"] is None


def test_a_moving_prediction_picks_the_largest_weights_clearing_each_delta():
    g = rules.pad_grid(records(delta=0.5, content_gain=0.02), PRE)
    # delta(w) = 0.5 x {0.3: .2, 0.1: .5, 0.03: .8, 0.01: 1} = {.1, .25, .4, .5}
    assert not g["predicted_null"]
    assert g["w_a"] == 0.3 and g["w_b"] == 0.1


def test_pad_norm_is_weighted_only_when_it_stays_under_the_clip_everywhere():
    assert rules.pad_norm(records(weighted_norm=0.8), PRE, 0.1)["pad_norm"] == "weighted"
    assert rules.pad_norm(records(weighted_norm=3.0), PRE, 0.1)["pad_norm"] == "base"


def test_eps_drops_only_when_the_scheme_pushes_coordinates_into_it():
    assert rules.eps_rule(records(eps_rise=0.2), PRE, "pad:w=0.1")["eps"] == 1e-12
    assert rules.eps_rule(records(eps_rise=0.0), PRE, "pad:w=0.1")["eps"] == 1e-8


def test_cart_p_maximises_content_gain_among_pointer_safe_candidates():
    c = rules.cart_p(records(), PRE)
    assert 0.5 not in c["eligible"], "p=0.5 drops pointer alignment by 0.05 > 0.02"
    assert c["cart_p"] == 0.1


@pytest.mark.parametrize("S, B, A, regime, peak", [
    (0.9, 1000.0, 4.0, "at_edge", 3e-4),
    (0.2, 1000.0, 4.0, "headroom", 3e-4 * 2 ** 0.5),
    (0.2, 400.0, 1.5, "headroom", 3e-4 * 1.5 ** 0.5),
    (0.2, 100.0, 4.0, "neither", 3e-4),
    (0.5, 1000.0, 4.0, "neither", 3e-4),
])
def test_peak_lr_regimes(S, B, A, regime, peak):
    out = rules.peak_lr(records(S_peak=S, B=B, A=A), PRE)
    assert out["regime"] == regime
    assert out["peak_lr"] == pytest.approx(peak)


def test_phase2_admits_each_candidate_on_its_own_trigger():
    recs = records(S_peak=0.9, S_step=0.2, B=1000.0, gsnr_ptr=0.01)
    recs[("s37-v2-control", 216316)]["sam_gap"]["train"]["gap_rho=0.05"] = 1.0
    out = rules.phase2_admission(recs, PRE)
    assert out["order"] == ["muon_hybrid", "wsd_cooldown_beta2", "sam", "batch_x4_malladi"]
    quiet = rules.phase2_admission(records(), PRE)
    assert quiet["order"] == []


def test_a_missing_checkpoint_is_refused_not_defaulted():
    recs = records()
    del recs[("s37-v2-control", 131900)]
    with pytest.raises(rules.RuleError):
        rules.pad_grid(recs, PRE)


def test_sanity_flags_a_tail_mass_outside_pad_shares_band(tmp_path):
    recs = records()
    assert rules.sanity(recs, PRE)["tail_mass_in_band"] is True
    bad = copy.deepcopy(recs)
    next(iter(bad.values()))["class_split"]["tail"]["mass_frac"] = 0.2
    assert rules.sanity(bad, PRE)["tail_mass_in_band"] is False


def test_records_load_and_merge_split_runs_of_one_checkpoint(tmp_path):
    d = tmp_path / "s17-pilot40m-scmd"
    d.mkdir()
    (d / "step_21104.json").write_text(json.dumps({"run": "s17-pilot40m-scmd", "step": 21104,
                                                   "curvature": {"autograd": {"x": 1}}}))
    (tmp_path / "s17b").mkdir()
    (tmp_path / "s17b" / "step_21104.json").write_text(json.dumps(
        {"run": "s17-pilot40m-scmd", "step": 21104, "curvature": {"fd": {"x": 2}}}))
    recs = rules.load_records(tmp_path)
    assert set(recs[("s17-pilot40m-scmd", 21104)]["curvature"]) == {"autograd", "fd"}


def _sweep():
    s = importlib.util.spec_from_file_location("sweep", REPO / "tools" / "sweep.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def test_the_phase1_batches_exist_only_once_phase0_has_chosen_every_value():
    """FLIPPED 2026-09-18, and the flip is the guard working.

    Until `phase1_realised` was written this asserted the block was ABSENT and that no `p17_` batch
    was registered — the rule that an arm cannot launch on a value nobody measured. The block now
    exists (amendment 6), so the same rule is asserted from the other side: every key `_p17_arms`
    reads is present, and the batches register. Deleting `phase1_realised` again must turn this red
    rather than quietly unregistering the batches.
    """
    realised = PRE.get("phase1_realised")
    assert realised, "phase1_realised is gone — the Phase-1 batches would silently unregister"
    for key in ("w_a", "w_b", "pad_norm", "eps", "cart_p", "peak_lr"):
        assert key in realised, f"phase1_realised has no {key!r}, which _p17_arms reads"
    # Phase 0's pad_grid returned PREDICTED NULL, so there is no second weight to train
    assert realised["w_b"] is None
    assert realised["peak_lr"] == 3e-4, "curvature rules were void; peak stays at base_peak"
    # the spread arms are kept as pre-registered even though Phase 0c withdrew their premise
    assert realised["spread_ratio"] == 0.1 and realised["spread_block"] == 1000
    batches = _sweep().BATCHES
    assert {"p17_screen", "p17_screen_s1", "p17_screen_s2a", "p17_screen_s2b"} <= set(batches)
    arms = {a.split("-", 1)[1] for a, _ in batches["p17_screen"]}
    assert arms == {"ctl", "wa", "eos", "eos-wa", "cart", "eos-cart", "spread", "cycle"}


def test_the_realised_block_is_the_rules_own_output_not_a_fresh_choice():
    """Every realised value is quoted from amendment 2's `rules_output`. A value that drifted from
    what the rule returned would be a Phase-1 arm training on a number nobody measured."""
    quoted = next(a for a in PRE["amendments"]
                  if "phase0_outcome_quoted" in a)["phase0_outcome_quoted"]["rules_output"]
    r = PRE["phase1_realised"]
    assert "w_a 0.1" in quoted and r["w_a"] == 0.1
    assert "w_b none" in quoted and r["w_b"] is None
    assert "pad_norm base" in quoted and r["pad_norm"] == "base"
    assert "eps 1e-8" in quoted and r["eps"] == 1e-8
    assert "p 0.5" in quoted and r["cart_p"] == 0.5


def test_the_phase1_batches_are_the_registered_arm_shapes_on_every_seed():
    sw = _sweep()
    out = sw._p17_arms({"w_a": 0.1, "w_b": 0.03, "cart_p": 0.2, "pad_norm": "base",
                        "eps": 1e-8, "peak_lr": 3e-4})
    names = {a.split("-", 1)[1] for a, _ in out["p17_screen"]}
    want = {"ctl", "wa", "wb", "eos", "eos-wa", "eos-wb", "cart", "eos-cart"}
    assert names == want
    # amendment 2 added the two spread arms, which join only when Phase 0b supplies a ratio
    assert len([a for a in PRE["phase1"]["arms"] if a not in ("spread", "cycle")]) == len(want)
    s1 = dict(out["p17_screen_s1"])
    assert all(v["seed"] == "1" for v in s1.values())
    halves = [dict(out["p17_screen_s2a"]), dict(out["p17_screen_s2b"])]
    assert all(any(k.endswith("-ctl") for k in h) for h in halves), "a control on each 5080 card"
    covered = {k.split("-", 1)[1] for h in halves for k in h}
    assert covered == want
    ctl = dict(out["p17_screen"])["p17-ctl"]
    assert ctl == {"optim.peak_lr": "0.0003", "optim.eps": "1e-08"}, "the control moves with LR"
    eos_cart = dict(out["p17_screen"])["p17-eos-cart"]
    assert eos_cart["objective.eos_terminator"] == "true" and eos_cart["objective.cart_p"] == "0.2"
    no_wb = sw._p17_arms({"w_a": 0.1, "w_b": None, "cart_p": 0.2, "pad_norm": "base",
                          "eps": 1e-8, "peak_lr": 3e-4})
    assert {a.split("-", 1)[1] for a, _ in no_wb["p17_screen"]} == want - {"wb", "eos-wb"}


def test_the_phase1_config_is_the_screen_tier_with_the_objective_keys_declared():
    from scmd.train.run import RunSpec

    spec = RunSpec.load(REPO / "configs" / "pilot40m-p17-screen.toml",
                        ["objective.pad_weight=0.1", "objective.t_weight=cart",
                         "objective.cart_p=0.2"])
    assert spec.tier == "pilot40m-screen" and spec.eval_spec.enabled
    base = RunSpec.load(REPO / "configs" / "pilot40m-p17-screen.toml")
    assert base.objective_knobs() == {}


def _readout(betas, *, collapse=None, resid=0.08, diverged=None, replicas_S=4):
    """The reducer's output shape, as much of it as a rule reads.

    A `betas`-only call gets the Phase-0b shape the two spread tests below use; the keyword
    arguments carry what Phase 0c's `sde_valid_from_branches` additionally reads, so those callers
    stay untouched.
    """
    mults = sorted(betas)
    out = {"mults": mults, "ns": [100, 300, 1000],
           "beta_S": {f"{m:g}": [0.9, b] for m, b in betas.items()},
           "cells": {f"{m:g}|{n}": {"replicas_S": replicas_S}
                     for m in mults for n in (100, 300, 1000)},
           "sde_residual_rms": resid, "diverged": diverged or {}}
    groups = collapse if collapse is not None else {"300": 1.05, "1000": 1.10}
    out["collapse"] = {k: {"t": float(k), "m_range": 10.0,
                           "cells": [{"m": m, "n": 100} for m in mults],
                           "S_over_m_spread": v, "drift2_spread": v}
                       for k, v in groups.items()}
    out["collapse_max_spread"] = max(groups.values()) if groups else None
    return out


def test_the_spread_rule_takes_the_largest_classical_multiplier_below_one():
    out = rules.spread_from_branches(_readout({0.1: 0.05, 0.3: 0.2, 1.0: 0.8, 3.0: 1.0}), PRE)
    assert out["train_spread_arms"] and out["spread_ratio"] == 0.3 and out["spread_block"] == 1000


def test_the_spread_rule_falls_back_when_nothing_is_classical_and_skips_when_eta_already_is():
    none = rules.spread_from_branches(_readout({0.1: 0.9, 0.3: 0.9, 1.0: 0.9, 3.0: 1.0}), PRE)
    assert none["spread_ratio"] == 0.1
    already = rules.spread_from_branches(_readout({0.1: 0.0, 0.3: 0.1, 1.0: 0.2, 3.0: 0.9}), PRE)
    assert already["train_spread_arms"] is False


def test_the_spread_rule_reports_the_sde_time_each_verdict_was_read_at():
    """Phase 0c found beta_S tracks t = m*n, not m. `classical: {3.0: False}` therefore says
    nothing about m=3 until you know which t it was read at, so the rule now carries it."""
    out = rules.spread_from_branches(_readout({0.1: 0.9, 0.3: 0.9, 1.0: 0.9, 3.0: 1.0}), PRE)
    # last segment is 300 -> 1000, geometric mean 547.7, scaled by each multiplier
    assert out["classified_at_t"][1.0] == pytest.approx(547.7, abs=0.5)
    assert out["classified_at_t"][3.0] == pytest.approx(1643.2, abs=1.0)


def test_the_sde_rule_finds_the_boundary_where_the_collapse_breaks():
    betas = {0.1: 0.9, 0.3: 0.9, 1.0: 0.9, 3.0: 0.9}
    ok = rules.sde_valid_from_branches(_readout(betas), PRE)
    assert ok["sde_ok"] == {0.1: True, 0.3: True, 1.0: True, 3.0: True} and ok["m_star"] == 3.0
    assert ok["identity_ok"] is True
    # a group whose S/m no longer collapses fails every multiplier in it, so m_star falls back
    broken = rules.sde_valid_from_branches(_readout(betas, collapse={"300": 1.05, "1000": 9.0}), PRE)
    assert broken["m_star"] is None and not any(broken["sde_ok"].values())


def test_the_sde_rule_refuses_a_thin_cell_rather_than_reading_a_censored_spread():
    """Survivorship bias: S over the survivors of a partly-diverged cell is conditioned on
    survival and biased LOW — toward looking collapsed — exactly where the break is read."""
    betas = {0.1: 0.9, 1.0: 0.9}
    thin = rules.sde_valid_from_branches(_readout(betas, replicas_S=2), PRE)
    assert thin["m_star"] is None, "a cell below min_replicas must not license a verdict"
    diverged = rules.sde_valid_from_branches(_readout(betas, diverged={"1|0": {"at_attempt": 7}}), PRE)
    assert diverged["sde_ok"][1.0] is False and diverged["diverged_mults"] == [1.0]


def test_the_sde_rule_refuses_a_readout_that_predates_phase0c():
    with pytest.raises(rules.RuleError):
        rules.sde_valid_from_branches({"mults": [1.0], "beta_S": {"1": [0.9]}}, PRE)


def _loo_readout(groups, mults=(1.0, 3.0, 10.0, 30.0), replicas_S=4, diverged=None):
    """A readout whose collapse groups carry explicit per-member S/m, so leave-one-out has
    something to remove. `groups` maps t-key -> {m: S_over_m}."""
    cells = {f"{m:g}|{n}": {"replicas_S": replicas_S} for m in mults for n in (100, 300, 1000)}
    coll = {}
    for k, members in groups.items():
        vals = list(members.values())
        coll[k] = {"t": float(k), "m_range": max(members) / min(members),
                   "cells": [{"m": m, "n": 100, "S_over_m": v} for m, v in members.items()],
                   "S_over_m_spread": max(vals) / min(vals), "drift2_spread": None}
    return {"mults": sorted(mults), "ns": [100, 300, 1000], "cells": cells, "collapse": coll,
            "collapse_max_spread": max(g["S_over_m_spread"] for g in coll.values()),
            "sde_residual_rms": 0.08, "diverged": diverged or {}}


def test_the_v2_rule_attributes_a_broken_group_to_one_multiplier_and_spares_the_rest():
    """The defect v1 has: on Phase 0c's real data it failed m=1/3/10, which agree with each other
    to 1.09x, purely for sharing a group with m=30."""
    out = rules.sde_valid_v2_from_branches(
        _loo_readout({"3000": {1.0: 3000.0, 3.0: 3100.0, 10.0: 3200.0, 30.0: 1800.0}}), PRE)
    assert out["outliers"] == {"3000": 30.0}
    assert out["sde_ok"][1.0] and out["sde_ok"][3.0] and out["sde_ok"][10.0]
    assert out["sde_ok"][30.0] is False
    assert out["m_star"] == 10.0


def test_the_v2_rule_calls_a_group_uninformative_rather_than_failing_everyone_in_it():
    """Two members are out by similar amounts, so no single removal rescues the group. v1's answer
    would be 'everyone fails'; the honest answer is 'this group cannot attribute'."""
    out = rules.sde_valid_v2_from_branches(
        _loo_readout({"3000": {1.0: 3000.0, 3.0: 3100.0, 10.0: 900.0, 30.0: 800.0}}), PRE)
    assert out["uninformative_groups"] == ["3000"]
    assert out["outliers"] == {}
    assert out["m_star"] is None, "an unattributable group must not certify anything"


def test_the_v2_rule_keeps_pass_fail_as_a_pair_for_a_group_too_small_to_attribute():
    out = rules.sde_valid_v2_from_branches(
        _loo_readout({"3000": {1.0: 3000.0, 30.0: 1500.0}}, mults=(1.0, 30.0)), PRE)
    v = out["group_verdicts"]["3000"]
    assert v["too_small"] is True and v["ok"] is False and v["outlier"] is None


def test_the_v2_rule_leaves_a_collapsing_group_alone():
    out = rules.sde_valid_v2_from_branches(
        _loo_readout({"3000": {1.0: 3000.0, 3.0: 3050.0, 10.0: 3100.0, 30.0: 3150.0}}), PRE)
    assert out["outliers"] == {} and out["uninformative_groups"] == []
    assert out["m_star"] == 30.0, "nothing broke, so the whole ladder is certified"


def test_the_spread_arms_join_the_phase1_batches_only_with_a_ratio():
    sw = _sweep()
    base = {"w_a": 0.1, "w_b": None, "cart_p": 0.5, "pad_norm": "base", "eps": 1e-8, "peak_lr": 3e-4}
    assert "p17-spread" not in dict(sw._p17_arms(base)["p17_screen"])
    arms = dict(sw._p17_arms({**base, "spread_ratio": 0.3, "spread_block": 1000})["p17_screen"])
    assert arms["p17-cycle"]["optim.lr_spread_block"] == "1000"
    assert arms["p17-spread"]["optim.lr_spread_ratio"] == "0.3"
