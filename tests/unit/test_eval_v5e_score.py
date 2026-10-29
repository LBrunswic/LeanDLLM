"""`[S43f]`'s scoring (`scmd.eval.v5e_score`) on synthetic campaigns: the signed decision rule,
the validity rows, and that every `eval.*` key the block requires and this module owns is emitted.

The rule is the signed block's (`config/gates.toml` `[S43f]`), read from the real gates file, so a
threshold moved there moves here. Every guard below has a case that must flip its verdict.
"""
from __future__ import annotations

import pytest

from scmd.eval import v5e_score as S
from scmd.report.queries import load_gates, thresholds

GATE = dict(thresholds(load_gates(), "S43f"))
ARMS, SEEDS = list(GATE["arms"]), list(GATE["seeds"])
NAMES = [f"t{i:03d}" for i in range(40)]
FLOOR = NAMES[:4]
COMP = NAMES[4:]
SHA = "a" * 64


def _job(arm, seed, solved, *, n=64, epoch=100, ident="node1|cuda:0|NVIDIA GeForce RTX 4090",
         sha=SHA, unverified=0):
    """`solved[t]` accepted draws of `n` for each target (default 0)."""
    per = {}
    for t in NAMES:
        c = solved.get(t, 0)
        v = ["accepted"] * c + ["unverified"] * min(unverified, n - c) + ["rejected"] * (n - c - min(unverified, n - c))
        per[t] = v
    return S.Job(arm, seed, epoch, 100, ident, sha, per)


def _campaign(gain_lc=(4, 4), gain_top=(0, 0), *, base=2, **kw):
    """`none` solves `base` draws on every complement target; an arm adds `gain` draws per seed."""
    jobs = []
    for s, glc, gtop in zip(SEEDS, gain_lc, gain_top):
        jobs.append(_job("none", s, {t: base for t in COMP}, **kw))
        jobs.append(_job("lean_core", s, {t: max(0, base + glc) for t in COMP}, **kw))
        jobs.append(_job("top100", s, {t: max(0, base + gtop) for t in COMP}, **kw))
    return jobs


def _detail(jobs, **kw):
    d = {"population": {"names": NAMES, "sha": SHA, "final": True},
         "floor": {"reachable": FLOOR, "battery": ["rfl"] * 15, "n_unverified": 0},
         "jobs": jobs, "conflicts": 0, "r9": {a: True for a in ARMS},
         "ptr16": {(a, s): {"ratio": 0.9, "pred_share": 0.09, "gold_share": 0.1, "n_rows": 10,
                            "n_real_masked": 100} for a in ARMS for s in SEEDS},
         "continuity": {"n_heldout600": 600, "in_view": 569, "test_side": 569, "train_side": 0,
                        "not_in_view": 31, "in_test1000": 33}}
    d.update(kw)
    return d


def _gate(**kw):
    return {**GATE, "test1000_population_sha": SHA, **kw}


def _rows(detail, gate=None):
    return {r["key"]: r for r in S.s43f_measurements(detail, gate or _gate())}


# ══ the decision rule ════════════════════════════════════════════════════════════════════════════
def test_an_arm_that_gains_on_both_seeds_with_a_clear_interval_is_d7():
    r = _rows(_detail(_campaign(gain_lc=(4, 4))))
    assert r["eval.s43f_d7"]["measured"] == "lean_core"
    assert r["eval.s43f_paired_gain.lean_core.seed1"]["measured"] > 0
    lo, hi = r["eval.s43f_paired_gain_ci95.lean_core"]["measured"]
    assert 0 < lo <= hi


def test_no_arm_qualifies_and_d7_is_none():
    r = _rows(_detail(_campaign(gain_lc=(0, 0), gain_top=(-1, -1))))
    assert r["eval.s43f_d7"]["measured"] == "none"


def test_one_negative_seed_disqualifies_whatever_the_mean():
    r = _rows(_detail(_campaign(gain_lc=(10, -1))))
    assert r["eval.s43f_d7"]["measured"] == "none"


def test_both_qualify_and_the_larger_two_seed_gain_wins_and_an_exact_tie_goes_to_lean_core():
    assert _rows(_detail(_campaign(gain_lc=(2, 2), gain_top=(6, 6))))["eval.s43f_d7"]["measured"] == "top100"
    assert _rows(_detail(_campaign(gain_lc=(3, 3), gain_top=(3, 3))))["eval.s43f_d7"]["measured"] == "lean_core"


def test_a_positive_mean_whose_interval_covers_zero_does_not_qualify():
    jobs = _campaign(gain_lc=(0, 0))
    # one target gains a lot, every other loses a little: the mean is positive, the CI is wide
    for j in jobs:
        if j.arm == "lean_core":
            for t in COMP[1:]:
                j.per_target[t] = ["accepted"] * 1 + ["rejected"] * 63
            j.per_target[COMP[0]] = ["accepted"] * 64
    dec = S.decide({"lean_core": {s: {t: (1.0 if t == COMP[0] else -0.001) for t in COMP} for s in SEEDS}},
                   COMP, seeds=SEEDS, resamples=2000, seed=1, ci=0.95)
    r = dec["arms"]["lean_core"]
    assert r["positive_every_seed"] and not r["ci_excludes_0"] and dec["d7"] == "none"


def test_the_bootstrap_is_seeded_and_brackets_the_mean():
    v = [((i * 37) % 101) / 101 - 0.3 for i in range(60)]
    a = S.bootstrap_ci(v, resamples=10000, seed=20261004, ci=0.95)
    assert a == S.bootstrap_ci(v, resamples=10000, seed=20261004, ci=0.95)
    assert a[0] < sum(v) / len(v) < a[1]
    assert a != S.bootstrap_ci(v, resamples=10000, seed=1, ci=0.95)


def test_a_seed_group_on_another_permitted_card_is_valid_but_a_split_group_or_an_outside_card_is_not():
    """AMENDED 2026-10-07: one card per (checkpoint epoch, seed), any of `draw_hosts`."""
    assert "node1" in GATE["draw_hosts"] and len(GATE["draw_hosts"]) > 1
    other = next(h for h in GATE["draw_hosts"] if h != "node1")
    jobs = _campaign(gain_lc=(4, 4))
    for j in jobs:
        if j.seed == SEEDS[1]:
            j.identity = f"{other}|cuda:0|NVIDIA GeForce RTX 4090"
    assert _rows(_detail(jobs))["eval.s43f_draw_host"]["verdict"] == "pass"
    jobs[-1].identity = "node1|cuda:0|NVIDIA GeForce RTX 4090"           # splits seed 2's group
    assert _rows(_detail(jobs))["eval.s43f_draw_host"]["verdict"] == "fail"
    jobs = _campaign(gain_lc=(4, 4), ident="hyperlolipop|cuda:0|NVIDIA GeForce RTX 4090 Laptop GPU")
    assert _rows(_detail(jobs))["eval.s43f_draw_host"]["verdict"] == "fail"


# ══ validity: each one leaves the pilot UNREAD ═══════════════════════════════════════════════════
@pytest.mark.parametrize("break_it", ["missing_run", "two_cards", "sha", "short", "unverified",
                                      "conflict", "r9", "not_final"])
def test_any_validity_failure_leaves_d7_at_none(break_it):
    jobs = _campaign(gain_lc=(4, 4))
    det = {}
    if break_it == "missing_run":
        jobs = [j for j in jobs if not (j.arm == "top100" and j.seed == 2)]
    elif break_it == "two_cards":
        jobs[-1].identity = "ws-rtx5080-top|cuda:0|NVIDIA GeForce RTX 5080"
    elif break_it == "sha":
        jobs[0].population_sha = "b" * 64
    elif break_it == "short":
        for j in jobs:
            j.per_target[COMP[0]] = j.per_target[COMP[0]][:32]
    elif break_it == "unverified":
        jobs = _campaign(gain_lc=(4, 4), unverified=2)
    elif break_it == "conflict":
        det["conflicts"] = 1
    elif break_it == "r9":
        det["r9"] = {"none": True, "lean_core": False, "top100": True}
    elif break_it == "not_final":
        det["population"] = {"names": NAMES, "sha": SHA, "final": False}
    if break_it == "short":
        r = _rows(_detail(jobs, **det))
        assert r["eval.s43f_draws_min"]["verdict"] == "fail"
        assert "eval.pass32_v5e_complement.none.seed1" not in r      # never a dropped term
    else:
        r = _rows(_detail(jobs, **det))
    assert r["eval.s43f_d7"]["measured"] == "none" and "UNREAD" in r["eval.s43f_d7"]["source"]


def test_an_unverified_candidate_is_a_failure_not_a_dropped_draw():
    a = _job("none", 1, {t: 10 for t in COMP})
    b = _job("none", 1, {t: 10 for t in COMP}, unverified=54)
    assert a.nc(COMP[0]) == b.nc(COMP[0]) == (64, 10)
    r = _rows(_detail(_campaign(gain_lc=(4, 4), unverified=1)))
    assert r["eval.s43f_unverified_frac"]["measured"] == pytest.approx(1 / 64, rel=1e-4)
    assert r["eval.s43f_unverified_frac"]["verdict"] == "fail"


def test_the_population_sha_row_needs_the_committed_sha_and_a_final_fixture():
    r = _rows(_detail(_campaign()), _gate(test1000_population_sha=""))
    assert r["eval.s43f_population_sha"]["verdict"] == "fail"
    assert _rows(_detail(_campaign()))["eval.s43f_population_sha"]["verdict"] == "pass"


def test_the_stop_clause_fires_below_half_the_gold_pointer_share():
    det = _detail(_campaign())
    det["ptr16"][("top100", 2)] = {"ratio": 0.3, "pred_share": 0.03, "gold_share": 0.1}
    r = _rows(det)
    assert r["eval.s43f_pointer_emission_ratio_epoch16.top100.seed2"]["verdict"] == "fail"
    assert r["eval.s43f_pointer_emission_ratio_epoch16.none.seed1"]["verdict"] == "pass"


# ══ the estimator and the join ═══════════════════════════════════════════════════════════════════
def test_the_complement_excludes_the_floor_and_pass_at_k_refuses_n_le_k():
    r = _rows(_detail(_campaign(base=64)))
    assert r["eval.pass32_v5e_complement.none.seed1"]["measured"] == 1.0
    assert r["eval.ambient_floor_v5e_test1000"]["measured"] == pytest.approx(4 / 40)
    from scmd.eval.passk import PassAtKError
    with pytest.raises(PassAtKError):
        S.pass_table(_job("none", 1, {}, n=32), COMP, 32)


def test_the_join_counts_a_decode_error_and_a_missing_verdict_as_failures():
    draws = [{"target": "t", "draw": 0, "text": "x", "proof_sha": "s1", "decode_error": None},
             {"target": "t", "draw": 1, "text": None, "proof_sha": None, "decode_error": "PointerError"},
             {"target": "t", "draw": 2, "text": "y", "proof_sha": "s2", "decode_error": None}]
    per, cnt = S.join(draws, {("t", "s1"): "accepted"})
    assert per["t"] == ["accepted", "decode_error", "unverified"]
    with pytest.raises(S.ScoreError):
        S.join(draws + draws[:1], {})


def test_pass128_is_emitted_only_when_every_target_has_more_than_128_draws():
    r = _rows(_detail(_campaign()))
    assert "eval.s43f_pass128" not in r and "eval.s43f_pass1" in r
    r = _rows(_detail(_campaign(n=129)))
    assert "eval.s43f_pass128" in r


def test_every_eval_key_the_block_requires_and_this_module_owns_is_emitted():
    """The scoreboard reads these rows; a key the block requires and the emitter drops is a stage
    that can never be green (WR-79). The keys NOT emitted here are named, each with its owner."""
    import tomllib
    from pathlib import Path

    req = tomllib.loads((Path(__file__).resolve().parents[2] / "config/gates.toml").read_text())["S43f"][
        "required_measurements"]
    jobs = _campaign(n=129)
    jobs += [_job(a, s, {}, n=64, epoch=e) for a in ARMS for s in SEEDS for e in (16, 50)]
    got = set(_rows(_detail(jobs)))
    not_here = {k for k in req if k.startswith("train.")
                or k.startswith("eval.s43f_deps_removed_ratio.")}  # needs a v5e deps_removed ablation
    assert set(req) - not_here <= got, sorted(set(req) - not_here - got)


def test_v5e_score_reads_a_campaign_directory_end_to_end(tmp_path):
    """The CLI's join: draw jobs under `draws/`, verdict files under `verdicts/`, the floor, the
    epoch-16 pointer files; `measurements.json` is what `make report STAGE=S43f` reads."""
    import json

    from scmd.eval.cli import main
    from scmd.lean.v5e_verify import proof_sha

    camp = tmp_path / "c"
    ident = "node1|cuda:0|NVIDIA GeForce RTX 4090"
    verdicts = []
    for arm in ARMS:
        for s in SEEDS:
            d = camp / "draws" / arm / f"seed{s}" / "epoch100"
            d.mkdir(parents=True)
            rows = []
            for t in NAMES:
                for j in range(40):
                    txt = f":= {arm} {t} {j % 8}"
                    rows.append({"target": t, "draw": j, "text": txt, "proof_sha": proof_sha(txt),
                                 "decode_error": None})
                    ok = (j % 8) < (3 if arm == "lean_core" else 1)
                    verdicts.append({"target": t, "proof_sha": proof_sha(txt),
                                     "verdict": "accepted" if ok else "rejected"})
            (d / "draws.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
            (d / "manifest.json").write_text(json.dumps({
                "arm": arm, "seed": s, "draw_identity": ident, "population_sha": SHA,
                "checkpoint": {"epochs_completed": 100, "run_epochs": 100}}))
    (camp / "verdicts").mkdir()
    uniq = {(v["target"], v["proof_sha"]): v for v in verdicts}
    (camp / "verdicts" / "all.jsonl").write_text("".join(json.dumps(v) + "\n" for v in uniq.values()))
    (camp / "floor").mkdir()
    (camp / "floor" / "floor.json").write_text(json.dumps({"reachable": FLOOR, "battery": [], "n_unverified": 0}))
    (camp / "ptr").mkdir()
    for a in ARMS:
        for s in SEEDS:
            (camp / "ptr" / f"{a}.seed{s}.json").write_text(json.dumps(
                {"arm": a, "seed": s, "ratio": 0.8, "checkpoint": {"epochs_completed": 16}}))
    assert main(["v5e-score", "--campaign", str(camp), "--out", str(tmp_path / "o")]) == 1
    rows = {r["key"]: r for r in json.loads((tmp_path / "o" / "measurements.json").read_text())}
    assert rows["eval.s43f_runs_complete"]["measured"] == 6
    assert rows["eval.s43f_verdict_conflicts"]["measured"] == 0
    assert rows["eval.s43f_draws_min"]["measured"] == 40
    assert rows["eval.s43f_paired_gain.lean_core.seed1"]["measured"] > 0
    assert rows["eval.s43f_pointer_emission_ratio_epoch16.none.seed1"]["verdict"] == "pass"
    # a non-final population (no fixture given) and no committed sha: the pilot is unread
    assert rows["eval.s43f_population_sha"]["verdict"] == "fail"
    assert rows["eval.s43f_d7"]["measured"] == "none"
    per = (tmp_path / "o" / "per_target.jsonl").read_text().splitlines()
    assert len(per) == len(NAMES)


# ── a code-tree job is scored through its printed layer, never raw ─────────────────────────────
def test_a_tree_job_without_its_text_layer_is_refused_not_scored_as_decode_errors():
    from scmd.eval.v5e_score import ScoreError, TEXT_LAYER_KEY, join, require_text_layer
    raw = [{"target": "t", "draw": 0, "tree_status": "ok", "text": None, "proof_sha": None,
            "decode_error": None},
           {"target": "t", "draw": 1, "tree_status": "step_cap", "text": None, "proof_sha": None,
            "decode_error": "step_cap"}]
    man = {"sampler": {"class": "TreeSampler"}}
    with pytest.raises(ScoreError, match="no rendered text layer"):
        require_text_layer(man, [])
    with pytest.raises(ScoreError, match="never rendered and printed"):
        join(raw, {})
    printed = [dict(raw[0], text="by simp", proof_sha="s0"), raw[1]]
    require_text_layer({**man, TEXT_LAYER_KEY: "render -> tree_print"}, printed)
    per, cnt = join(printed, {("t", "s0"): "accepted"})
    assert per == {"t": ["accepted", "decode_error"]}
    # a flat job is untouched: no sampler class, no tree status
    require_text_layer({"sampler": {"class": "ConfidenceSampler"}},
                       [{"target": "t", "draw": 0, "text": None, "decode_error": "x"}])


def test_load_jobs_refuses_a_raw_tree_draw_directory(tmp_path):
    import json as _json

    from scmd.eval.v5e_cli import load_jobs
    d = tmp_path / "draws" / "tree"
    d.mkdir(parents=True)
    (d / "manifest.json").write_text(_json.dumps({"sampler": {"class": "TreeSampler"}, "arm": "none",
                                                  "seed": 1}))
    (d / "draws.jsonl").write_text(_json.dumps({"target": "t", "draw": 0, "tree_status": "ok",
                                                "text": None, "decode_error": None}) + "\n")
    with pytest.raises(SystemExit, match="no rendered text layer"):
        load_jobs(tmp_path, {})


def test_the_r9_input_is_emitted_as_rows_and_each_arm_s_qualification_is_its_own_row():
    """Post-mortem 2026-10-12 §2.4 and [S43h]: `--r9` used to be consumed as validity only, so its
    required rows had no producer; and [S43h]'s three questions need one qualification row per arm,
    not only [S43f]'s folded D7 pick (which is unchanged)."""
    rows = _rows(_detail(_campaign(n=129)))
    for a in ARMS:
        assert rows[f"eval.s43f_r9_in_band.{a}"]["measured"] is True
    for a in ARMS:
        if a != "none":
            assert isinstance(rows[f"eval.s43f_qualifies.{a}"]["measured"], bool)
    det = _detail(_campaign(n=129))
    det["r9"] = {}
    assert not any(k.startswith("eval.s43f_r9_in_band.") for k in _rows(det)), \
        "no --r9 file, no row: the scoreboard must name it missing"


# ══ corpus v6 (WP-C): the single-run rule, jobs keyed by run tier, the per-slice sha map ═════════
def _gains(vals):
    """`{arm: {seed: {target: gain}}}` with one seed and the given per-target gains."""
    return {"l1seq": {1: {t: v for t, v in zip(COMP, vals)}}}


def test_decide_single_is_two_sided_with_a_gain_floor_and_the_deck_s_figure_is_pinned():
    """One seed: the paired target-bootstrap CI must exclude 0 AND |mean gain| >= min_abs_gain;
    `better` and `worse` are symmetric, everything else is `undecided`. The deck's floor is 0.02
    since r4 (review F3: the seed spread of the PAIRED GAIN, re-derived from the fixture in
    `test_the_decision_floor_is_the_paired_gain_seed_spread_rounded_up`); r3's 0.012 was a level
    spread and is kept only as the superseded figure. The rule itself is exercised at 0.012 here
    so the floor cases below stay the same cases."""
    assert S.MIN_ABS_GAIN_DECK == 0.02 and S.MIN_ABS_GAIN_R3 == 0.012
    kw = dict(seed_id=1, resamples=2000, seed=7, ci=0.95, min_abs_gain=0.012)
    up = S.decide_single(_gains([0.05] * 30 + [0.02] * 6), COMP, **kw)["arms"]["l1seq"]
    assert up["verdict"] == S.BETTER and up["ci_excludes_0"] and up["abs_gain_ge_min"]
    assert up["ci"][0] <= up["mean_gain"] <= up["ci"][1] and up["seed"] == 1
    down = S.decide_single(_gains([-0.05] * 30 + [-0.02] * 6), COMP, **kw)["arms"]["l1seq"]
    assert down["verdict"] == S.WORSE and down["mean_gain"] < 0
    # a clear interval below the floor is undecided; a big mean with a wide interval too
    small = S.decide_single(_gains([0.005] * 36), COMP, **kw)["arms"]["l1seq"]
    assert small["verdict"] == S.UNDECIDED and small["ci_excludes_0"] and not small["abs_gain_ge_min"]
    noisy = S.decide_single(_gains([0.5, -0.5] * 18), COMP, **kw)["arms"]["l1seq"]
    assert noisy["verdict"] == S.UNDECIDED and not noisy["ci_excludes_0"]
    d = S.decide_single(_gains([0.05] * 36), COMP, **kw)
    assert d["better"] == ["l1seq"] and d["worse"] == []
    missing = S.decide_single({"l1seq": {2: {}}}, COMP, **kw)["arms"]["l1seq"]
    assert missing["verdict"] == S.UNDECIDED and "missing" in missing["reason"]
    with pytest.raises(S.ScoreError, match="min_abs_gain must be > 0"):
        S.decide_single(_gains([0.05] * 36), COMP, **{**kw, "min_abs_gain": 0.0})
    # reproducible in the rng seed, like the two-seed rule
    assert S.decide_single(_gains([0.05] * 30 + [0.02] * 6), COMP, **kw) == \
        S.decide_single(_gains([0.05] * 30 + [0.02] * 6), COMP, **kw)


def test_the_decision_floor_is_the_paired_gain_seed_spread_rounded_up():
    """r4 change #12 / review F3. The single-run rule reads a PAIRED GAIN, so the seed noise it must
    clear is the spread of that gain across seeds — which v5e measured on four two-seed arms. The
    fixture carries the eight per-seed rows verbatim from the two campaign summaries; the floor is
    the largest spread rounded UP to the next 0.01, and the stanza key stays authoritative."""
    import json
    import math
    from pathlib import Path

    fx = json.loads((Path(__file__).resolve().parents[2] / "tests" / "fixtures"
                     / "v5e_paired_gain_spread.json").read_text(encoding="utf-8"))
    spreads = {a: abs(r["seed1"] - r["seed2"]) for a, r in fx["paired_gain"].items()}
    assert set(spreads) == {"lean_core", "top100", "lean_core_shown", "init_shown"}
    assert spreads["lean_core"] == pytest.approx(0.019217, abs=1e-6)
    assert spreads["top100"] == pytest.approx(0.005641, abs=1e-6)
    assert spreads["lean_core_shown"] == pytest.approx(0.011014, abs=1e-6)
    assert spreads["init_shown"] == pytest.approx(0.002579, abs=1e-6)
    floor = math.ceil(max(spreads.values()) / 0.01 - 1e-9) * 0.01
    assert floor == pytest.approx(0.02) and fx["min_abs_gain"] == S.MIN_ABS_GAIN_DECK == 0.02
    # the superseded r3 figure is a LEVEL spread — the rule never reads a level
    lv = fx["level_pass32_complement"]["lean_core"]
    assert abs(lv["seed1"] - lv["seed2"]) == pytest.approx(0.011508, abs=1e-6)
    assert fx["superseded_r3_floor"]["value"] == S.MIN_ABS_GAIN_R3
    # and the floor is wider than every spread it was built from, as a floor must be
    assert all(sp < S.MIN_ABS_GAIN_DECK for sp in spreads.values())


def test_the_two_sided_bootstrap_p_and_the_holm_adjustment():
    """`p_two_sided` reads the SAME resampled means the interval does; `holm_adjust` is the
    step-down with the running maximum and the clamp (Holm 1979), on a hand-computed case."""
    import numpy as np

    g = [0.05] * 30 + [0.02] * 6
    st = S.bootstrap_means(g, resamples=2000, seed=7)
    assert S.ci_of(st, 0.95) == S.bootstrap_ci(g, resamples=2000, seed=7, ci=0.95)
    assert S.p_two_sided(st, float(np.mean(g))) == 0.0            # no resample crosses 0
    assert S.p_two_sided(np.asarray([-1.0, 1.0, 2.0, 3.0]), 1.25) == pytest.approx(0.5)
    assert S.p_two_sided(np.asarray([-1.0, 1.0, 2.0, 3.0]), -0.5) == pytest.approx(1.0)  # 3/4 x 2, clamped
    assert S.p_two_sided(np.asarray([1.0, 2.0]), 0.0) == 1.0
    # Holm on (0.01, 0.04, 0.03): sorted 0.01 x3 = 0.03, 0.03 x2 = 0.06, 0.04 x1 = 0.04 -> running max 0.06
    assert S.holm_adjust({"a": 0.01, "b": 0.04, "c": 0.03}) == {
        "a": pytest.approx(0.03), "c": pytest.approx(0.06), "b": pytest.approx(0.06)}
    assert S.holm_adjust({"x": 0.5, "y": 0.9}) == {"x": 1.0, "y": 1.0}
    assert S.holm_adjust({"only": 0.02}) == {"only": pytest.approx(0.02)}
    assert S.holm_adjust({}) == {}


def test_decide_single_under_holm_needs_the_adjusted_p_and_the_floor():
    """`holm = True`: the family is every arm with the seed; an arm whose raw p clears alpha but
    whose Holm-adjusted p does not is `undecided`, and the interval no longer decides. The raw and
    adjusted p are on the record either way; `holm = False` is the pre-v6 rule unchanged."""
    kw = dict(seed_id=1, resamples=4000, seed=11, ci=0.95, min_abs_gain=0.012)
    rng = __import__("numpy").random.default_rng(3)
    # a: a strong effect; b: a borderline one (raw p just under 0.05 at this draw); c: nothing
    a = [0.05] * 30 + [0.02] * 6
    b = list(rng.normal(0.03, 0.09, size=36))
    c = list(rng.normal(0.0, 0.1, size=36))
    gains = {"a": {1: dict(zip(COMP, a))}, "b": {1: dict(zip(COMP, b))},
             "c": {1: dict(zip(COMP, c))}, "d": {2: {}}}
    plain = S.decide_single(gains, COMP, **kw)
    assert plain["holm"] is False and plain["arms"]["a"]["rule"] == "ci"
    assert plain["arms"]["a"]["p_holm"] is None and plain["arms"]["a"]["p"] == 0.0
    assert plain["arms"]["a"]["verdict"] == S.BETTER
    h = S.decide_single(gains, COMP, holm=True, **kw)
    assert h["holm"] is True and h["alpha"] == pytest.approx(0.05)
    assert h["arms"]["d"]["verdict"] == S.UNDECIDED and "p" not in h["arms"]["d"]
    fam = {k: v for k, v in h["arms"].items() if "p" in v}
    assert all(v["family_size"] == 3 for v in fam.values())
    assert h["arms"]["a"]["verdict"] == S.BETTER and h["arms"]["a"]["rejects"]
    assert h["arms"]["c"]["verdict"] == S.UNDECIDED and not h["arms"]["c"]["rejects"]
    # the adjusted p is never below the raw one and is the Holm map of the raw family
    raw = {k: v["p"] for k, v in fam.items()}
    assert {k: v["p_holm"] for k, v in fam.items()} == S.holm_adjust(raw)
    assert all(v["p_holm"] >= v["p"] for v in fam.values())
    # a borderline arm: find one deterministic case where raw < alpha <= adjusted, and show the two
    # rules disagree on it in the one direction Holm exists for
    rb = h["arms"]["b"]
    if rb["p"] < 0.05 <= rb["p_holm"]:
        assert rb["verdict"] == S.UNDECIDED and plain["arms"]["b"]["verdict"] != S.UNDECIDED or \
            not plain["arms"]["b"]["abs_gain_ge_min"]
    # the same CI numbers under both rules: Holm changes the test, not the interval
    assert h["arms"]["a"]["ci"] == plain["arms"]["a"]["ci"]


def _single_gate(**kw):
    return _gate(seeds=[1], min_abs_gain=0.012, **kw)


def _single_campaign(gain=4, base=2, **kw):
    return [_job("none", 1, {t: base for t in COMP}, **kw),
            _job("lean_core", 1, {t: max(0, base + gain) for t in COMP}, **kw),
            _job("top100", 1, {t: base for t in COMP}, **kw)]


def test_a_one_seed_stanza_emits_the_single_run_rows_and_never_the_two_seed_rule_s():
    jobs = _single_campaign()
    detail = _detail(jobs, ptr16={(a, 1): {"ratio": 0.9, "pred_share": 0.09, "gold_share": 0.1,
                                          "n_rows": 10, "n_real_masked": 100} for a in ARMS})
    r = _rows(detail, _single_gate())
    assert r["eval.s43f_runs_complete"]["measured"] == 3
    assert r["eval.s43f_single_verdict.lean_core"]["measured"] == S.BETTER
    assert r["eval.s43f_single_gain.lean_core"]["measured"] > 0.012
    lo, hi = r["eval.s43f_single_ci95.lean_core"]["measured"]
    assert 0 < lo <= hi
    assert r["eval.s43f_single_verdict.top100"]["measured"] == S.UNDECIDED
    assert "eval.s43f_paired_gain.lean_core.seed1" in r            # the per-seed input stays
    # the raw p row is emitted on every one-seed stanza; the Holm row only when the stanza says so
    assert r["eval.s43f_single_p.lean_core"]["measured"] == 0.0
    assert r["eval.s43f_single_p.top100"]["measured"] == 1.0
    assert "eval.s43f_single_p_holm.lean_core" not in r
    hr = _rows(detail, _single_gate(holm=True))
    assert hr["eval.s43f_single_p_holm.lean_core"]["measured"] == 0.0
    assert hr["eval.s43f_single_p_holm.top100"]["measured"] == 1.0
    assert hr["eval.s43f_single_verdict.lean_core"]["measured"] == S.BETTER
    assert "Holm" in hr["eval.s43f_single_verdict.lean_core"]["source"]
    for k in ("eval.s43f_d7", "eval.s43f_paired_gain_ci95.lean_core", "eval.s43f_qualifies.lean_core"):
        assert k not in r, k                                         # the two-seed rule did not run
    worse = _rows(_detail(_single_campaign(gain=-2), ptr16=detail["ptr16"]), _single_gate())
    assert worse["eval.s43f_single_verdict.lean_core"]["measured"] == S.WORSE
    # a validity failure leaves every verdict undecided, by the same UNREAD discipline
    unread = _rows(_detail(jobs, conflicts=3, ptr16=detail["ptr16"]), _single_gate())
    assert unread["eval.s43f_single_verdict.lean_core"]["measured"] == S.UNDECIDED
    assert "UNREAD" in unread["eval.s43f_single_verdict.lean_core"]["source"]
    with pytest.raises(S.ScoreError, match="min_abs_gain"):
        S.s43f_measurements(detail, _gate(seeds=[1]))
    # the two-seed stanzas are byte-for-byte what they were
    two = _rows(_detail(_campaign(gain_lc=(4, 4))))
    assert two["eval.s43f_d7"]["measured"] == "lean_core" and "eval.s43f_single_gain.lean_core" not in two


def test_jobs_are_keyed_by_run_tier_when_the_stage_declares_arms_by_tier():
    """X-074's defect: a flat control and a flat AR arm on one view both record the view's D7
    arm `none`, so the scorer saw "two headline jobs for none" and, had it not, would have filed
    the AR arm as a control. Keyed by the run's tier they are two arms, and the control is the
    declared `control_tier`'s."""
    def job(arm, tier, seed, solved, run_arm=None):
        j = _job(arm, seed, solved)
        j.run_tier, j.run_arm = tier, run_arm
        return j

    jobs = []
    for s in SEEDS:
        jobs += [job("none", "pilot-ctl", s, {t: 2 for t in COMP}),
                 job("none", "pilot-ar", s, {t: 6 for t in COMP}, run_arm="ar")]
    with pytest.raises(S.ScoreError, match="two headline jobs for none"):
        S.s43f_measurements(_detail(jobs, r9={"none": True, "ar": True}),
                            _gate(arms=["none", "ar"]))
    gate = _gate(arms=["none", "ar"], arms_by_tier={"pilot-ctl": "none", "pilot-ar": "ar"},
                 control_tier="pilot-ctl")
    assert S.label_jobs(jobs, gate) == "none" and [j.label for j in jobs[:2]] == ["none", "ar"]
    r = {m["key"]: m for m in S.s43f_measurements(_detail(jobs, r9={"none": True, "ar": True}), gate)}
    assert r["eval.s43f_paired_gain.ar.seed1"]["measured"] > 0
    assert "pass@32(none)" in r["eval.s43f_paired_gain.ar.seed1"]["source"]
    assert r["eval.s43f_d7"]["measured"] == "ar"
    # the control may be an arm NOT named `none`, and `none` need not exist at all
    swapped = _gate(arms=["ctl", "ar"], arms_by_tier={"pilot-ctl": "ctl", "pilot-ar": "ar"},
                    control_tier="pilot-ctl")
    assert S.label_jobs(jobs, swapped) == "ctl"
    r2 = {m["key"]: m for m in S.s43f_measurements(_detail(jobs, r9={"ctl": True, "ar": True}), swapped)}
    assert "pass@32(ctl)" in r2["eval.s43f_paired_gain.ar.seed1"]["source"]
    # refusals: no run_tier, an unmapped tier, a control tier outside the table, a table without
    # `none` and without a control, a control_tier without a table
    bare = _job("none", 1, {})
    with pytest.raises(S.ScoreError, match="records no run_tier"):
        S.label_jobs([bare], gate)
    bare.run_tier = "other"
    with pytest.raises(S.ScoreError, match="not in arms_by_tier"):
        S.label_jobs([bare], gate)
    with pytest.raises(S.ScoreError, match="control_tier 'x' is not"):
        S.label_jobs(jobs, {**gate, "control_tier": "x"})
    with pytest.raises(S.ScoreError, match="no control"):
        S.label_jobs(jobs, {"arms_by_tier": {"pilot-ctl": "ctl", "pilot-ar": "ar"}})
    with pytest.raises(S.ScoreError, match="without arms_by_tier"):
        S.label_jobs(jobs, {"control_tier": "pilot-ctl"})
    # no table: the pre-v6 reading, label = the view's arm, control = none
    assert S.label_jobs(jobs, _gate()) == "none" and {j.label for j in jobs} == {"none"}


def test_the_per_slice_population_sha_map_is_read_at_the_population_key():
    jobs = _campaign()
    detail = _detail(jobs, population={"names": NAMES, "sha": SHA, "final": True, "key": "init"})
    gate = {**GATE, "populations_sha": {"init": SHA, "std": "b" * 64}}
    r = _rows(detail, gate)
    assert r["eval.s43f_population_sha"]["verdict"] == "pass"
    assert "populations_sha.init" in r["eval.s43f_population_sha"]["source"]
    # the wrong key for this sha, and a key the map does not pin, both fail
    assert _rows(_detail(jobs, population={**detail["population"], "key": "std"}), gate)[
        "eval.s43f_population_sha"]["verdict"] == "fail"
    bad = _rows(_detail(jobs, population={**detail["population"], "key": "p2m"}), gate)[
        "eval.s43f_population_sha"]
    assert bad["verdict"] == "fail" and bad["target"] == "(not yet committed)"
    # the scalar pin is untouched for the default key, and ignored for a slice
    assert _rows(_detail(jobs))["eval.s43f_population_sha"]["verdict"] == "pass"
    assert _rows(_detail(jobs, population={**detail["population"], "key": "init"}))[
        "eval.s43f_population_sha"]["verdict"] == "fail"


def test_load_jobs_reads_run_arm_and_filters_by_population_sha(tmp_path):
    import json

    from scmd.eval.v5e_cli import load_job, load_jobs

    def write(d, man):
        d.mkdir(parents=True)
        (d / "draws.jsonl").write_text(json.dumps({"target": "t", "draw": 0, "text": ":= x",
                                                   "proof_sha": "p", "decode_error": None}) + "\n")
        (d / "manifest.json").write_text(json.dumps(man))

    base = {"arm": "none", "seed": 1, "draw_identity": "h|cuda:0|c", "checkpoint": {}}
    write(tmp_path / "draws" / "ctl" / "seed1", {**base, "population_sha": "a" * 64, "run_tier": "t-ctl"})
    write(tmp_path / "draws" / "ar" / "seed1", {**base, "population_sha": "a" * 64, "run_tier": "t-ar",
                                                 "run_arm": "ar"})
    write(tmp_path / "draws" / "other" / "seed1", {**base, "population_sha": "b" * 64, "run_tier": "t-ctl"})
    jobs = load_jobs(tmp_path, {})
    assert len(jobs) == 3 and {j.run_arm for j in jobs} == {None, "ar"}
    assert {j.label for j in jobs} == {"none"}                      # until a stage labels them
    assert [j.run_tier for j in load_jobs(tmp_path, {}, population_sha="a" * 64)] == ["t-ar", "t-ctl"]
    assert len(load_jobs(tmp_path, {}, population_sha="b" * 64)) == 1
    assert load_job(tmp_path / "draws" / "ar" / "seed1", {}).run_arm == "ar"


def test_a_floor_from_another_population_is_refused(tmp_path):
    """`cmd_v5e_score`'s floor check (WP-M X2-08): a floor is one population's. A `floor.json` whose
    recorded `population_sha` is not the scored population's — a slice's population from the
    committed fixture, or the default key's from the jobs — is refused before anything is scored,
    whether it is found at the slice's default path or named by `--floor`."""
    import json

    from scmd.eval import v5e_population as P
    from scmd.eval.cli import main

    init = ["A.a", "B.b"]
    pops = {"init": {"names": init, "names_sha256": P.names_sha(init), "n": 2},
            "std": {"names": ["C.c"], "names_sha256": P.names_sha(["C.c"]), "n": 1}}
    fixture = tmp_path / "pops.json"
    fixture.write_text(json.dumps(P.fixture_doc_slices(pops, final=False)))
    camp = tmp_path / "c"
    d = camp / "draws" / "none" / "seed1"
    d.mkdir(parents=True)
    (d / "draws.jsonl").write_text("".join(json.dumps(
        {"target": t, "draw": 0, "text": ":= x", "proof_sha": "p", "decode_error": None}) + "\n"
        for t in init))
    (d / "manifest.json").write_text(json.dumps(
        {"arm": "none", "seed": 1, "draw_identity": "node1|cuda:0|NVIDIA GeForce RTX 4090",
         "population_sha": pops["init"]["names_sha256"], "checkpoint": {}}))

    def floor(path, sha):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"reachable": [], "battery": [], "n_unverified": 0,
                                    "population_sha": sha}))
        return path

    def score(*extra):
        return main(["v5e-score", "--campaign", str(camp), "--out", str(tmp_path / "o"), *extra])

    slice_args = ("--population", str(fixture), "--population-key", "init")
    # the slice's own floor path, carrying the std slice's population: refused, naming both
    std_floor = floor(camp / "floor" / "init" / "floor.json", pops["std"]["names_sha256"])
    with pytest.raises(SystemExit, match="a floor is one population's") as exc:
        score(*slice_args)
    assert str(std_floor) in str(exc.value) and pops["std"]["names_sha256"][:16] in str(exc.value)
    assert pops["init"]["names_sha256"][:16] in str(exc.value) and "'init'" in str(exc.value)
    # the same floor named by --floor: refused alike
    with pytest.raises(SystemExit, match="a floor is one population's"):
        score(*slice_args, "--floor", str(std_floor))
    # the default key: the population is the jobs' targets, and a floor of another is refused
    floor(camp / "floor" / "floor.json", pops["std"]["names_sha256"])
    with pytest.raises(SystemExit, match="a floor is one population's"):
        score()
    # the scored population's own floor passes the check and the campaign is scored (its rows fail
    # for want of runs, which is not this test's business)
    own = floor(tmp_path / "own" / "floor.json", pops["init"]["names_sha256"])
    assert not (tmp_path / "o" / "measurements.json").exists()
    assert score(*slice_args, "--floor", str(own)) in (0, 1)
    assert (tmp_path / "o" / "measurements.json").is_file()


# ══ WP-H: the bridge check, the per-slice controls, deps_removed as its own label ════════════════
def test_the_sampler_signature_names_the_two_v5e_samplers_and_ignores_performance_knobs():
    """[S43f]'s headline manifest entry and the l1seq re-draw's (x064_draws/l1seq160/full1000), as
    recorded on node1, read as two different samplers; early exit / compaction / shared memory /
    oom halving do not change the distribution, so they do not change the signature."""
    headline = {"class": "ConfidenceSampler", "steps": 32, "temperature": 0.7}
    l1seq = {"class": "ConfidenceSampler", "early_exit": True, "max_take_per_step": 1, "steps": 512,
             "syntax": "l1", "temperature": 0.7}
    assert S.sampler_signature(headline) == "confidence/steps=32/T=0.7"
    assert S.sampler_signature(l1seq) == "l1seq/steps=512/T=0.7"
    assert S.sampler_signature({**l1seq, "compact": True, "shared_memory": True, "oom_halve": True,
                                "early_exit": False}) == S.sampler_signature(l1seq)
    # a distribution knob this table does not name is part of the signature
    assert S.sampler_signature({**l1seq, "seq_prefix_frac": 0.25}) != S.sampler_signature(l1seq)
    assert S.sampler_signature({**headline, "temperature": 1.0}) != S.sampler_signature(headline)
    assert S.sampler_signature({**l1seq, "steps": 1024}) != S.sampler_signature(l1seq)
    assert S.sampler_signature(None) == "unknown"
    assert S.sampler_signature({"class": "ArSampler", "temperature": 0.7, "early_exit": True}) == \
        "ArSampler/temperature=0.7"


def _bridge(job_solved, ref_solved, *, n=64, ref_n=None, identical=None, ref_floor=()):
    j = _job("a1", 1, {t: job_solved for t in NAMES}, n=n)
    j.manifest = {"sampler": {"class": "ConfidenceSampler", "steps": 32, "temperature": 0.7}}
    br = {"reference": {t: (ref_n or n, ref_solved) for t in NAMES}, "reference_floor": list(ref_floor),
          "reference_sampler": "confidence/steps=32/T=0.7",
          "identical": NAMES[:30] if identical is None else identical, "source": "ref"}
    return j, br


def test_the_bridge_reads_the_statement_identical_complement_and_decides_on_the_mean():
    j, br = _bridge(4, 4, ref_floor=["t010"])
    b = S.bridge_check(j, br, NAMES, set(FLOOR), tolerance=0.02, resamples=2000, seed=1, ci=0.95)
    assert not b["problems"]
    # identical t000..t029, minus this side's floor (t000..t003) and the reference's (t010)
    assert b["n"] == 25 and b["n_floor_excluded"] == 5 and "t010" not in b["targets"]
    assert b["gain"] == 0.0 and b["bridge_pass"] and b["ci_inside"]
    # a small gap: the verdict is the point estimate's, the interval is read separately
    j2, br2 = _bridge(4, 3)
    b2 = S.bridge_check(j2, br2, NAMES, set(FLOOR), tolerance=0.02, resamples=2000, seed=1, ci=0.95)
    from scmd.eval.passk import pass_at_k
    assert b2["gain"] == pytest.approx(pass_at_k(64, 4, 32) - pass_at_k(64, 3, 32)) and b2["gain"] > 0
    assert b2["bridge_pass"] is (abs(b2["gain"]) <= 0.02)
    # a far miss fails, and the interval is outside too
    j3, br3 = _bridge(1, 20)
    b3 = S.bridge_check(j3, br3, NAMES, set(FLOOR), tolerance=0.02, resamples=2000, seed=1, ci=0.95)
    assert b3["gain"] < -0.02 and not b3["bridge_pass"] and not b3["ci_inside"]


def test_the_bridge_refuses_unlike_draw_counts_samplers_an_unknown_identity_or_no_reference():
    kw = dict(tolerance=0.02, resamples=200, seed=1, ci=0.95)
    j, br = _bridge(4, 4, n=64, ref_n=160)
    assert any("draw counts differ" in p for p in S.bridge_check(j, br, NAMES, set(), **kw)["problems"])
    j, br = _bridge(4, 4)
    br["reference_sampler"] = "l1seq/steps=512/T=0.7"
    assert any("sampler differs" in p for p in S.bridge_check(j, br, NAMES, set(), **kw)["problems"])
    j, br = _bridge(4, 4)
    br["identical"] = None
    assert any("stmt_identical" in p for p in S.bridge_check(j, br, NAMES, set(), **kw)["problems"])
    j, br = _bridge(4, 4)
    assert "no reference campaign" in S.bridge_check(j, None, NAMES, set(), **kw)["problems"][0]
    assert any("no headline job" in p for p in S.bridge_check(None, br, NAMES, set(), **kw)["problems"])
    j, br = _bridge(4, 4, n=32)
    assert any("cannot carry pass@32" in p for p in S.bridge_check(j, br, NAMES, set(), **kw)["problems"])
    j, br = _bridge(4, 4, identical=["nope"])
    assert any("no statement-identical" in p for p in S.bridge_check(j, br, NAMES, set(), **kw)["problems"])


def test_control_rows_fail_absent_mismatched_or_empty_controls_and_pass_clean_ones():
    gate = {"gold_accept_frac_min": 0.99, "corrupt_accepted_max": 0}
    good = {"gold": {"n": 200, "accepted": 199, "population_sha": SHA, "source": "g"},
            "corrupt": {"n": 600, "accepted": 0, "excluded": 3, "population_sha": SHA, "source": "c"}}
    rows, ok = S.control_rows(good, "init", SHA, gate)
    r = {x["key"]: x for x in rows}
    assert ok and r["eval.s43f_gold_accept_frac.init"]["measured"] == 0.995
    assert r["eval.s43f_corrupt_accepted.init"]["measured"] == 0 and "3 excluded" in r["eval.s43f_corrupt_accepted.init"]["source"]
    assert not S.control_rows({**good, "gold": {**good["gold"], "accepted": 197}}, "init", SHA, gate)[1]
    assert not S.control_rows({**good, "corrupt": {**good["corrupt"], "accepted": 1}}, "init", SHA, gate)[1]
    assert not S.control_rows({**good, "corrupt": {**good["corrupt"], "n": 0, "accepted": 0}}, "init", SHA, gate)[1]
    rows, ok = S.control_rows({**good, "gold": {**good["gold"], "population_sha": "b" * 64}}, "init", SHA, gate)
    assert not ok and "REFUSED" in rows[0]["source"]
    rows, ok = S.control_rows({}, "std", SHA, gate)
    assert not ok and all(x["verdict"] == "fail" and x["measured"] is None for x in rows)
    # [S43f]/[S43h] declare no control bound: the emitter adds no control row and no validity key
    assert not any("gold_accept" in k for k in _rows(_detail(_campaign())))


def test_an_ablated_job_is_its_own_label_and_feeds_the_deps_removed_ratio_only():
    jobs = _campaign()
    abl = _job("none", 1, {t: 1 for t in COMP})
    abl.ablation = "deps_removed"
    S.label_jobs(jobs + [abl], _gate())
    assert abl.label == "none+deps_removed"
    S.label_jobs(jobs + [abl], _gate())                      # idempotent: never "+deps_removed+deps_removed"
    assert abl.label == "none+deps_removed"
    r = _rows(_detail(jobs + [abl]))
    assert r["eval.s43f_d7"]["measured"] == "lean_core"     # the decision is untouched
    from scmd.eval.passk import pass_at_k
    want = pass_at_k(64, 1, 32) / pass_at_k(64, 2, 32)
    assert r["eval.s43f_deps_removed_ratio.none"]["measured"] == pytest.approx(want, abs=1e-6)
    assert "eval.s43f_pass32_deps_removed.none.seed1" in r


def test_the_bridge_reference_loader_reads_one_column_and_refuses_a_disagreeing_declaration(tmp_path):
    import json

    from scmd.eval import v5e_cli as C
    p = tmp_path / "per_target.jsonl"
    p.write_text("".join(json.dumps({"target": t, "floor": t == "t000", "none.seed1.e100": [160, 3],
                                     "none.seed2.e100": [160, 9]}) + "\n" for t in NAMES))
    with pytest.raises(SystemExit, match="name its sampler"):
        C.load_bridge_reference(p)
    b = C.load_bridge_reference(p, sampler="confidence/steps=32/T=0.7")
    assert b["reference"]["t005"] == (160, 3) and b["reference_floor"] == ["t000"]
    assert C.load_bridge_reference(p, column="none.seed2.e100", sampler="x")["reference"]["t005"] == (160, 9)
    with pytest.raises(SystemExit, match="no line carries"):
        C.load_bridge_reference(p, column="none.seed9.e100", sampler="x")
    # S50 round 8: a reference that records no accept rule is recorded under the pre-S50 rule
    assert b["reference_rule"] == C.BRIDGE_RULE_PRE_S50 and b["reference_rule"].startswith("off ")
    (tmp_path / "per_target.jsonl.meta.json").write_text(json.dumps({"sampler": "l1seq/steps=512/T=0.7"}))
    assert C.load_bridge_reference(p)["reference_sampler"] == "l1seq/steps=512/T=0.7"
    assert C.load_bridge_reference(p)["reference_rule"] == C.BRIDGE_RULE_PRE_S50
    (tmp_path / "per_target.jsonl.meta.json").write_text(json.dumps({"sampler": "l1seq/steps=512/T=0.7",
                                                                      "citations": "on"}))
    assert C.load_bridge_reference(p)["reference_rule"] == "on"
    (tmp_path / "per_target.jsonl.meta.json").write_text(json.dumps({"sampler": "l1seq/steps=512/T=0.7"}))
    with pytest.raises(SystemExit, match="records the reference"):
        C.load_bridge_reference(p, sampler="confidence/steps=32/T=0.7")
    assert C.identical_keys({"carry_entries": [{"key": "b", "stmt_identical": True},
                                               {"key": "a", "stmt_identical": False},
                                               {"key": "c", "stmt_identical": None}]}) == ["b"]
    assert C.identical_keys({"names": ["a"]}) is None


def test_the_committed_v6_fixture_carries_the_805_statement_identical_keys():
    """The carry resolves 975 of [S43f]'s test1000 by name, 805 with an identical statement and 759
    with a matched decl_uid; the per-entry record (`carry_entries`) the bridge reads agrees with the
    fixture's own `carry` block. Re-derived on the v6b encode view (WP-P7, 2026-10-26; design-A
    held-out): the slice holds 961 rows = 975 carried − 14 the encode view does not ship (12 of them
    statement-identical) + 0 alpha twins (the v6a view's 3 closed-in twins are design-A `held`: a
    twin of a held row is evaluated nowhere) — so the bridge's population is the SAME 793 identical
    keys IN the slice as on v6a (`bridge_check` intersects; it never reads a key the population
    lacks)."""
    from scmd.common.paths import repo_root
    from scmd.eval import v5e_cli as C
    from scmd.eval import v5e_population as P

    doc = P.load_fixture(repo_root() / P.FIXTURE_V6)
    e = P.population_entry(doc, "mathlib")
    ident = C.identical_keys(e)
    assert len(e["carry_entries"]) == doc["carry"]["name_present"] == 975
    assert len(ident) == doc["carry"]["statement_identical"] == 805
    assert sum(x["decl_uid_matched"] for x in e["carry_entries"]) == doc["carry"]["decl_uid_matched"]
    assert e["view_id"].startswith("6e3dd3e5") and e["view_stage"] == "encode" and e["n"] == 961
    keys = {x["key"] for x in e["carry_entries"]}
    assert (len(keys - set(e["names"])), len(set(e["names"]) - keys)) == (14, 0)
    assert len(set(ident) & set(e["names"])) == 793
