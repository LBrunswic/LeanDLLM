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
