"""The code-tree campaign's scoring (`scmd.eval.tt_score`) on synthetic campaigns: K7 and K8 by the
signed pre-registration, every validity refusal, the report-only epochs, the job refusals, and that
the scorer's constants are the pre-registration's (a mutated copy is followed or refused).

No Lean, no GPU: per-target verdict lists are written directly. The rule is read from the REAL
`tests/fixtures/tree_train_prereg.json` (never edited here — every mutation is of a deep copy), so a
changed pre-registration changes these tests' expectations or turns them red.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

import numpy as np
import pytest

from scmd.eval import tt_score as T
from scmd.eval.v5e_score import Job, ScoreError

REPO = Path(__file__).resolve().parents[2]
PREREG = json.loads((REPO / "tests/fixtures/tree_train_prereg.json").read_text(encoding="utf-8"))
R = T.parse_prereg(PREREG)
SHA = PREREG["population"]["sha"]
NAMES = [f"t{i:03d}" for i in range(40)]
FLOOR = NAMES[:4]
COMP = NAMES[4:]
TIER = {a["arm"]: a["run_tier"] for a in PREREG["arms"]}
NODE1 = "node1|cuda:0|NVIDIA GeForce RTX 4090"


def _manifest(arm, seed, *, epoch=100, init=None, bugs=0, printed=True, tier=None, n=40,
              wall=None):
    tree = arm in ("tree", "tree_ar")
    m = {"run_tier": TIER[arm] if tier is None else tier, "seed": seed,
         "init_seed": seed if init is None else init,
         "checkpoint": {"epochs_completed": epoch, "run_epochs": 100, "run_seed": seed,
                        "run_tier": TIER[arm] if tier is None else tier},
         # the TreeAr control is drawn in its own order (`preorder`: a causal tree model is refused
         # by `TreeSampler` under any other); the tree arm under the pre-registered `sequential`
         "sampler": ({"class": "TreeSampler", "policy": "preorder" if arm == "tree_ar" else "sequential",
                      "temperature": 0.7, "ln": 1024, "render_safe": {"x": 1}} if tree else
                     {"class": "ConfidenceSampler", "syntax": "l1", "max_take_per_step": 1,
                      "steps": 512, "early_exit": True, "compact": True, "shared_memory": True,
                      "temperature": 0.7}),
         "draw": {"n": n}, "n_candidates": n * len(NAMES)}
    if tree:
        m["tree_statuses"] = {"ok": n * len(NAMES) - bugs, **({"illegal": bugs} if bugs else {})}
        if printed:
            m["printed_by"] = "render -> tree_print"
    if wall is not None:
        m["wall_s"] = wall
    return m


def _job(arm, seed, solved, *, n=40, epoch=100, ident=NODE1, sha=SHA, unverified=0, init=None,
         bugs=0, printed=True, tier=None, short=None, wall=None, floor_solved=0):
    """`solved[t]` accepted draws of `n` per target (default 0); floor targets get `floor_solved`."""
    per = {}
    for t in NAMES:
        nn = short if (short is not None and t == COMP[0]) else n
        c = min(nn, solved.get(t, floor_solved if t in FLOOR else 0))
        u = min(unverified, nn - c)
        per[t] = ["accepted"] * c + ["unverified"] * u + ["rejected"] * (nn - c - u)
    man = _manifest(arm, seed, epoch=epoch, init=init, bugs=bugs, printed=printed, tier=tier, n=n,
                    wall=wall)
    st = None
    if arm in ("tree", "tree_ar"):
        st = {"ok": n * len(NAMES) - bugs, **({"illegal": bugs} if bugs else {})}
    return Job("none", seed, epoch, 100, ident, sha, per, run_tier=man["run_tier"],
               init_seed=man["init_seed"], manifest=man, tree_statuses=st)


def _campaign(g7=(4, 4), g8=(4, 4), *, base=1, n=40, **kw):
    """`flat_ctl` and `tree_ar` solve `base` + nothing / `tree` adds `g7` over flat_ctl and `g8`
    over tree_ar, per seed (tree_ar solves base + g7 - g8)."""
    jobs = []
    for s, a, b in zip(R.seeds, g7, g8):
        jobs.append(_job("flat_ctl", s, {t: base for t in COMP}, n=n, **kw))
        jobs.append(_job("tree", s, {t: max(0, base + a) for t in COMP}, n=n, **kw))
        jobs.append(_job("tree_ar", s, {t: max(0, base + a - b) for t in COMP}, n=n, **kw))
    return jobs


def _detail(jobs, **kw):
    d = {"population": {"names": NAMES, "sha": SHA, "final": True, "name": "test1000"},
         "floor": {"reachable": FLOOR}, "jobs": jobs, "conflicts": 0,
         "gold": {"accepted": 997, "n": 1000, "source": "control.json"}}
    d.update(kw)
    return d


def _rows(detail, prereg=None):
    return {r["key"]: r for r in T.tt_measurements(detail, prereg or PREREG)}


VALIDITY = ["tt.runs_complete", "tt.draw_card_class", "tt.distinct_init", "tt.population_sha",
            "tt.draws_min", "tt.unverified_frac", "tt.verdict_conflicts", "tt.tree_bug_counters",
            "tt.gold_control"]


# ══ the decision rules ═══════════════════════════════════════════════════════════════════════════
def test_k7_and_k8_qualify_on_a_clear_gain_at_both_seeds():
    r = _rows(_detail(_campaign()))
    for key in VALIDITY:
        assert r[key]["verdict"] == "pass", (key, r[key])
    assert r["tt.k7"]["measured"] == T.QUALIFIES
    assert r["tt.k8"]["measured"] == T.QUALIFIES
    for s in R.seeds:
        assert r[f"tt.k7_gain.seed{s}"]["measured"] > 0
    lo, hi = r["tt.k7_gain_ci95"]["measured"]
    assert 0 < lo <= hi


def test_k7_fires_when_one_seed_mean_is_not_positive():
    r = _rows(_detail(_campaign(g7=(10, 0), g8=(10, 0))))
    assert r["tt.k7_gain.seed2"]["measured"] == 0.0
    assert r["tt.k7"]["measured"] == T.FIRES
    assert r["tt.k8"]["measured"] == T.FIRES


def test_k8_mirrors_k7_with_tree_ar_as_the_comparator():
    # tree beats flat_ctl (K7 qualifies) but tree_ar matches tree (K8 fires): the gain is the
    # representation's, not the order's
    r = _rows(_detail(_campaign(g7=(4, 4), g8=(0, 0))))
    assert r["tt.k7"]["measured"] == T.QUALIFIES
    assert r["tt.k8"]["measured"] == T.FIRES
    assert r["tt.k8_gain.seed1"]["measured"] == 0.0


def test_positive_means_with_an_interval_that_includes_zero_fire():
    # one target the tree always solves and flat_ctl never does (+1), one the reverse (-0.8): the
    # mean is positive at both seeds, and a resample missing the +1 target is negative
    jobs = []
    for s in R.seeds:
        jobs.append(_job("flat_ctl", s, {COMP[0]: 0, COMP[1]: 1}))
        jobs.append(_job("tree", s, {COMP[0]: 40, COMP[1]: 0}))
        jobs.append(_job("tree_ar", s, {COMP[0]: 0, COMP[1]: 1}))
    r = _rows(_detail(jobs))
    assert all(r[f"tt.k7_gain.seed{s}"]["measured"] > 0 for s in R.seeds)
    lo, hi = r["tt.k7_gain_ci95"]["measured"]
    assert lo <= 0 <= hi
    assert r["tt.k7"]["measured"] == T.FIRES


def test_the_bootstrap_is_the_declared_one_shared_across_seeds_and_reproducible():
    jobs = []
    rng = np.random.default_rng(7)
    for s in R.seeds:
        jobs.append(_job("flat_ctl", s, {t: int(rng.integers(0, 3)) for t in COMP}))
        jobs.append(_job("tree", s, {t: int(rng.integers(0, 6)) for t in COMP}))
        jobs.append(_job("tree_ar", s, {t: 0 for t in COMP}))
    d = _detail(jobs)
    r1, r2 = _rows(d), _rows(d)
    assert r1["tt.k7_gain_ci95"]["measured"] == r2["tt.k7_gain_ci95"]["measured"]
    # by hand: one index draw per resample over the complement, applied to BOTH seeds' gains
    by = {(j.manifest["run_tier"], j.seed): j for j in jobs}
    from scmd.eval.passk import pass_at_k

    def p32(j, t):
        return pass_at_k(len(j.per_target[t]), sum(v == "accepted" for v in j.per_target[t]), 32)

    g = {s: np.array([p32(by[(TIER["tree"], s)], t) - p32(by[(TIER["flat_ctl"], s)], t)
                      for t in COMP]) for s in R.seeds}
    gen = np.random.default_rng(20261004)
    idx = gen.integers(0, len(COMP), size=(10_000, len(COMP)))
    per_seed = [g[s][idx].mean(axis=1) for s in R.seeds]      # each seed under the SAME indices
    stats = (per_seed[0] + per_seed[1]) / 2
    lo, hi = np.quantile(stats, [0.025, 0.975])
    assert r1["tt.k7_gain_ci95"]["measured"] == [round(float(lo), 6), round(float(hi), 6)]
    # K8's interval is drawn from a FRESH generator at the declared seed, not K7's continuation
    g8 = (np.array([p32(by[(TIER["tree"], 1)], t) - p32(by[(TIER["tree_ar"], 1)], t) for t in COMP])
          + np.array([p32(by[(TIER["tree"], 2)], t) - p32(by[(TIER["tree_ar"], 2)], t)
                      for t in COMP])) / 2
    idx8 = np.random.default_rng(20261004).integers(0, len(COMP), size=(10_000, len(COMP)))
    lo8, hi8 = np.quantile(g8[idx8].mean(axis=1), [0.025, 0.975])
    assert r1["tt.k8_gain_ci95"]["measured"] == [round(float(lo8), 6), round(float(hi8), 6)]


def test_floor_targets_are_not_scored():
    # the tree's whole advantage is on the floor: on the complement the arms are equal
    jobs = []
    for s in R.seeds:
        jobs.append(_job("flat_ctl", s, {t: 1 for t in COMP}))
        jobs.append(_job("tree", s, {t: 1 for t in COMP}, floor_solved=40))
        jobs.append(_job("tree_ar", s, {t: 1 for t in COMP}))
    r = _rows(_detail(jobs))
    assert r["tt.k7_gain.seed1"]["measured"] == 0.0
    assert r["tt.k7"]["measured"] == T.FIRES
    assert r["tt.floor_complement"]["measured"] == len(COMP)
    assert r["tt.floor_complement"]["target"] == 881      # the prereg's, read from its prose
    # and a floor target short of draws is not a draws_min failure
    j = _job("tree", 1, {t: 5 for t in COMP})
    j.per_target[FLOOR[0]] = ["rejected"] * 3
    jobs = [x for x in _campaign() if not (x.run_tier == TIER["tree"] and x.seed == 1)] + [j]
    assert _rows(_detail(jobs))["tt.draws_min"]["verdict"] == "pass"


# ══ validity: each refusal flips K7 and K8 to UNREAD ═════════════════════════════════════════════
def _swap(jobs, arm, seed, **kw):
    out = [j for j in jobs if not (j.run_tier == TIER[arm] and j.seed == seed)]
    return out + [_job(arm, seed, {t: 5 for t in COMP}, **kw)]


BREAKS = {
    "shared_init": ("tt.distinct_init", lambda: _swap(_campaign(), "tree", 2, init=1), {}),
    "init_not_seed": ("tt.distinct_init", lambda: _swap(_campaign(), "flat_ctl", 2, init=7), {}),
    "missing_init": ("tt.distinct_init",
                     lambda: [Job(**{**j.__dict__, "init_seed": None}) if j.seed == 1 else j
                              for j in _campaign()], {}),
    "split_card_host": ("tt.draw_card_class",
                        lambda: _swap(_campaign(), "tree", 1,
                                      ident="ws-rtx4090|cuda:0|NVIDIA GeForce RTX 4090"), {}),
    "split_card_class": ("tt.draw_card_class",
                         lambda: _swap(_campaign(), "flat_ctl", 2,
                                       ident="node1|cuda:0|NVIDIA GeForce RTX 5080"), {}),
    "pop_sha_job": ("tt.population_sha", lambda: _swap(_campaign(), "tree_ar", 1, sha="b" * 64), {}),
    "pop_not_final": ("tt.population_sha", _campaign,
                      {"population": {"names": NAMES, "sha": SHA, "final": False,
                                      "name": "test1000"}}),
    "short_draws": ("tt.draws_min", lambda: _swap(_campaign(), "tree", 1, short=32), {}),
    "unverified_2pct": ("tt.unverified_frac", lambda: _campaign(unverified=1), {}),
    "conflict_1": ("tt.verdict_conflicts", _campaign, {"conflicts": 1}),
    "conflicts_missing": ("tt.verdict_conflicts", _campaign, {"conflicts": None}),
    "tree_bug_1": ("tt.tree_bug_counters", lambda: _swap(_campaign(), "tree_ar", 2, bugs=1), {}),
    "gold_low": ("tt.gold_control", _campaign, {"gold": {"accepted": 98, "n": 100}}),
    "gold_missing": ("tt.gold_control", _campaign, {"gold": None}),
    "missing_e100": ("tt.runs_complete",
                     lambda: [j for j in _campaign()
                              if not (j.run_tier == TIER["tree_ar"] and j.seed == 2)], {}),
}


@pytest.mark.parametrize("case", sorted(BREAKS))
def test_each_validity_refusal_makes_k7_and_k8_unread(case):
    key, jobs, extra = BREAKS[case]
    r = _rows(_detail(jobs(), **extra))
    assert r[key]["verdict"] == "fail", r[key]
    assert r["tt.k7"]["measured"] == T.UNREAD
    assert r["tt.k8"]["measured"] == T.UNREAD
    assert "tt.k7_gain_ci95" not in r and "tt.k7_gain.seed1" not in r   # verdict NOT computed
    assert key in r["tt.k7"]["source"]


def test_unverified_two_percent_is_over_the_bound():
    r = _rows(_detail(_campaign(unverified=1)))
    assert r["tt.unverified_frac"]["measured"] == pytest.approx(0.025, abs=1e-3)


def test_a_bug_count_the_manifest_and_the_records_disagree_on_fails():
    jobs = _campaign()
    jobs[1].tree_statuses = {"ok": 1599, "canvas_overflow": 1}     # manifest still says 0
    r = _rows(_detail(jobs))
    assert r["tt.tree_bug_counters"]["verdict"] == "fail"


def test_a_missing_floor_leaves_the_rules_unread():
    r = _rows(_detail(_campaign(), floor=None))
    assert r["tt.k7"]["measured"] == T.UNREAD
    assert "floor" in r["tt.k7"]["source"]


# ══ refusals of jobs that cannot be placed ═══════════════════════════════════════════════════════
def test_a_manifest_without_run_tier_is_refused():
    jobs = _campaign()
    jobs[0].run_tier = None
    with pytest.raises(ScoreError, match="no run_tier"):
        T.tt_measurements(_detail(jobs), PREREG)


@pytest.mark.parametrize("mut,match", [
    (lambda js: js.append(_job("tree", 1, {}, tier="pilot40m-v5e-none")), "no pre-registered arm"),
    (lambda js: js.append(_job("tree", 1, {})), "two draw jobs"),
    (lambda js: js.append(_job("tree", 3, {})), "seed 3"),
    (lambda js: js.__setitem__(1, _job("tree", 1, {}, printed=False)), "no rendered text layer"),
])
def test_unplaceable_jobs_are_refused(mut, match):
    jobs = _campaign()
    mut(jobs)
    with pytest.raises(ScoreError, match=match):
        T.tt_measurements(_detail(jobs), PREREG)


def test_a_tree_arm_drawn_with_the_flat_sampler_is_refused():
    jobs = _campaign()
    jobs[1].manifest = {**jobs[1].manifest, "sampler": {"class": "ConfidenceSampler"}}
    with pytest.raises(ScoreError, match="drawn with TreeSampler"):
        T.tt_measurements(_detail(jobs), PREREG)


@pytest.mark.parametrize("arm,policy", [("tree", "frontier-random"), ("tree", None),
                                        ("tree_ar", "sequential")])
def test_a_tree_job_drawn_under_another_policy_than_the_pre_registered_one_is_refused(arm, policy):
    """WP-M V13-02, ruling R22 (2026-10-25, option B+D): `tt_score.assign` refuses a tree arm's job
    whose recorded sampler POLICY is not the pre-registered draw policy — `samplers.tree.policy`
    (`sequential`) for the tree arm, the arm's own `tree_policy` (`preorder`) for the causal TreeAr
    control — the way it refuses a wrong sampler CLASS: `v5e-draw --sampler tree` defaults to
    `frontier-random`, and a K7 read on such draws was scored to a verdict with only the report-only
    `tt.sampler_as_declared` row noticing. A job recording no policy is refused too."""
    jobs = _campaign()
    j = next(x for x in jobs if x.run_tier == TIER[arm])
    smp = {k: v for k, v in j.manifest["sampler"].items() if k != "policy"}
    j.manifest = {**j.manifest, "sampler": smp if policy is None else {**smp, "policy": policy}}
    want = "preorder" if arm == "tree_ar" else "sequential"
    with pytest.raises(ScoreError, match=rf"drawn under the {want!r} policy.*this job under {policy!r}"):
        T.tt_measurements(_detail(jobs), PREREG)
    assert T.declared_tree_policy(R, arm) == want


# ══ report-only epochs ═══════════════════════════════════════════════════════════════════════════
def test_report_only_epochs_never_decide():
    early = [_job(a, s, {t: (40 if a == "tree" else 0) for t in COMP}, epoch=e)
             for e in R.report_only_epochs for a in R.arms for s in R.seeds]
    r = _rows(_detail(early))
    assert r["tt.k7"]["measured"] == T.UNREAD and r["tt.k8"]["measured"] == T.UNREAD
    assert r["tt.runs_complete"]["verdict"] == "fail"
    for e in R.report_only_epochs:
        assert r[f"tt.pass32_epoch{e}"]["tol"] == "report-only"
    assert not any(k.startswith("tt.k7_gain") for k in r)


def test_the_e50_stop_reading_is_report_only_and_does_not_touch_k7():
    full = _campaign()
    trailing = [_job(a, s, {t: (0 if a == "tree" else 5) for t in COMP}, epoch=50)
                for a in R.arms for s in R.seeds]
    r = _rows(_detail(full + trailing))
    assert r["tt.k7"]["measured"] == T.QUALIFIES
    st = r["tt.stop_for_cost_e50"]
    assert st["tol"] == "report-only" and st["measured"]["may_stop"] is True
    assert st["target"] == 0.03


def test_a_job_at_another_epoch_is_listed_not_read():
    r = _rows(_detail(_campaign() + [_job("tree", 1, {}, epoch=30)]))
    assert r["tt.jobs_not_read"]["measured"] == ["tree.seed1.e30"]
    assert r["tt.k7"]["measured"] == T.QUALIFIES


def test_report_only_inputs_absent_yield_no_row_and_present_yield_one():
    r = _rows(_detail(_campaign()))
    assert "tt.incumbent_check" not in r and "tt.matched_compute" not in r
    jobs = _campaign(wall=100.0)
    inc = [Job("none", s, 100, 100, NODE1, SHA, {t: ["rejected"] * 40 for t in NAMES},
               manifest={"sampler": {"class": "ConfidenceSampler"}}) for s in R.seeds]
    r = _rows(_detail(jobs, incumbent=inc))
    assert r["tt.incumbent_check"]["measured"]["seed1"]["incumbent"] == 0.0
    mc = r["tt.matched_compute"]["measured"]["K7.seed1"]
    assert mc["tree_k"] == 32 and mc["flat_ctl_k"] == 32       # equal costs: equal draws
    # the synthetic jobs carry 40 draws, not the declared 160: that is the one difference reported
    assert r["tt.sampler_as_declared"]["measured"]["tree.seed1"] == {
        "draws_per_target": {"declared": R.draws_per_target, "drawn": 40}}
    assert r["tt.sampler_as_declared"]["tol"] == "report-only"
    # the TreeAr control is read at its own declared order (preorder) — a job drawn otherwise is
    # refused at assignment (R22), so the one difference left to report is the draw count
    assert r["tt.sampler_as_declared"]["measured"]["tree_ar.seed1"] == {
        "draws_per_target": {"declared": R.draws_per_target, "drawn": 40}}


def test_pass128_needs_129_draws():
    r = _rows(_detail(_campaign()))
    assert "tt.pass128_complement" not in r and "tt.pass1_complement" in r
    r = _rows(_detail(_campaign(n=R.draws_min_pass128)))
    assert set(r["tt.pass128_complement"]["measured"]) == {f"{a}.seed{s}" for a in R.arms
                                                            for s in R.seeds}


# ══ the constants are the pre-registration's ═════════════════════════════════════════════════════
def test_the_scorer_follows_a_changed_seed_list():
    p = copy.deepcopy(PREREG)
    for a in p["arms"]:
        a["seeds"] = [1, 3]
    k7 = p["decision_rules"]["K7_tree_vs_flat"]
    p["decision_rules"]["K7_tree_vs_flat"] = k7.replace("s = 2", "s = 3")
    jobs = []
    for s in (1, 3):
        jobs += [_job("flat_ctl", s, {t: 1 for t in COMP}), _job("tree", s, {t: 5 for t in COMP}),
                 _job("tree_ar", s, {t: 1 for t in COMP})]
    r = _rows(_detail(jobs), p)
    assert r["tt.k7"]["measured"] == T.QUALIFIES and "tt.k7_gain.seed3" in r
    with pytest.raises(ScoreError, match="seed 2"):
        T.tt_measurements(_detail(_campaign()), p)


def test_a_one_seed_stanza_is_accepted_when_its_text_names_the_one_seed():
    """corpus v6 runs one seed per arm (WP-C). The seed-set check reads the rule's own text, so a
    one-seed stanza passes exactly when K7's words name that one seed and no other."""
    p = copy.deepcopy(PREREG)
    for a in p["arms"]:
        a["seeds"] = [1]
    k7 = p["decision_rules"]["K7_tree_vs_flat"]
    p["decision_rules"]["K7_tree_vs_flat"] = k7.replace("for s = 1 AND s = 2", "for the single seed s = 1") \
        .replace("two-seed mean gain", "one-seed mean gain")
    R1 = T.parse_prereg(p)
    assert R1.seeds == (1,)
    jobs = [_job("flat_ctl", 1, {t: 1 for t in COMP}), _job("tree", 1, {t: 5 for t in COMP}),
            _job("tree_ar", 1, {t: 1 for t in COMP})]
    r = _rows(_detail(jobs), p)
    assert r["tt.k7"]["measured"] == T.QUALIFIES and "tt.k7_gain.seed1" in r and "tt.k7_gain.seed2" not in r
    # the text still naming two seeds against a one-seed arm list is refused, as before
    q = copy.deepcopy(PREREG)
    for a in q["arms"]:
        a["seeds"] = [1]
    with pytest.raises(ScoreError, match="names seeds"):
        T.parse_prereg(q)


def test_seeds_the_rule_text_does_not_name_are_refused():
    p = copy.deepcopy(PREREG)
    for a in p["arms"]:
        a["seeds"] = [1, 3]
    with pytest.raises(ScoreError, match="names seeds"):
        T.parse_prereg(p)


def test_the_scorer_follows_a_changed_ranking_k_or_refuses_an_inconsistent_one():
    p = copy.deepcopy(PREREG)
    p["ranking_key"] = p["ranking_key"].replace("pass@32", "pass@16")
    with pytest.raises(ScoreError, match="draws_min"):
        T.parse_prereg(p)
    p["samplers"]["draws_min"] = 17
    with pytest.raises(ScoreError, match="pass@32"):
        T.parse_prereg(p)          # K7's text still differences pass@32
    p["decision_rules"]["K7_tree_vs_flat"] = p["decision_rules"]["K7_tree_vs_flat"].replace(
        "pass@32", "pass@16")
    p["stop_for_cost_report_only"] = p["stop_for_cost_report_only"].replace("pass@32", "pass@16")
    r = _rows(_detail(_campaign()), p)
    assert "tt.pass16_complement.tree.seed1" in r and "tt.pass32_complement.tree.seed1" not in r
    assert r["tt.draws_min"]["target"] == 17


def test_thresholds_in_prose_are_parsed_not_retyped():
    p = copy.deepcopy(PREREG)
    vr = p["validity_refusals"]
    i = next(i for i, t in enumerate(vr) if "unverified fraction" in t)
    vr[i] = vr[i].replace("> 0.01", "> 0.05")
    j = next(i for i, t in enumerate(vr) if "gold positive control" in t)
    vr[j] = vr[j].replace("below 0.99", "below 0.999")
    r = _rows(_detail(_campaign(unverified=1)), p)
    assert r["tt.unverified_frac"]["verdict"] == "pass"
    assert r["tt.gold_control"]["verdict"] == "fail"               # 0.997 < 0.999


@pytest.mark.parametrize("mut,match", [
    (lambda p: p.__setitem__("status", "draft"), "SIGNED"),
    (lambda p: p["validity_refusals"].append("a refusal nobody implemented"), "not one refusal"),
    (lambda p: p["validity_refusals"].pop(0), "no entry for"),
    (lambda p: p["decision_rules"].__setitem__(
        "K8_tree_vs_tree_ar", "the same rule with tree_ar in place of nothing"), "substitutes"),
    (lambda p: p["arms"][0].__setitem__("arm", "flat"), "does not declare"),
])
def test_a_prereg_the_scorer_cannot_read_is_refused(mut, match):
    p = copy.deepcopy(PREREG)
    mut(p)
    with pytest.raises(ScoreError, match=match):
        T.parse_prereg(p)


def test_the_real_prereg_parses_to_its_stated_constants():
    assert R.comparisons == {"K7": ("tree", "flat_ctl"), "K8": ("tree", "tree_ar")}
    assert (R.k, R.report_ks, R.draws_min, R.draws_min_pass128) == (32, (1, 128), 33, 129)
    assert (R.resamples, R.rng_seed, R.ci) == (10_000, 20261004, 0.95)
    assert R.card_hosts == ("node1", "jiaming-US-Desktop-Infinite-RS") and R.card_class == "4090"
    assert (R.unverified_max, R.conflicts_max, R.gold_min) == (0.01, 0, 0.99)
    assert R.bug_statuses == ("illegal", "canvas_overflow") and R.bug_max == 0
    assert set(R.refusals) == {k for k, _ in T._REFUSAL_KINDS}


# ══ the CLI half: manifests carry the run, load_jobs carries it into the Job ═════════════════════
def test_init_seed_of_mirrors_run_py():
    from scmd.eval.v5e_cli import init_seed_of
    from scmd.train.run import RunSpec

    assert init_seed_of({"seed": 2, "run": {"init_seed_from_run": True}}) == 2
    assert init_seed_of({"seed": 2, "run": {"init_seed_from_run": False}}) == 0
    assert init_seed_of({"seed": 2, "run": {}}) == 0           # pre-key runs built at 0
    assert init_seed_of({}) is None
    for arm in PREREG["arms"]:
        for s in arm["seeds"]:
            spec = RunSpec.load(REPO / arm["config"], [f"seed={s}"])
            assert spec.tier == arm["run_tier"]
            assert init_seed_of(spec.resolved) == s


def _write_job(d: Path, man: dict, draws: list[dict]) -> None:
    d.mkdir(parents=True)
    (d / "manifest.json").write_text(json.dumps(man))
    (d / "draws.jsonl").write_text("".join(json.dumps(x) + "\n" for x in draws))


def test_tt_score_end_to_end_on_a_tmp_campaign(tmp_path):
    import argparse

    from scmd.eval import v5e_population as P
    from scmd.eval.v5e_cli import cmd_tt_score, load_jobs

    names = ["a", "b", "c"]
    fx = tmp_path / "pop.json"
    fx.write_text(json.dumps({"format": P.FORMAT, "final": True, "populations": {
        "test1000": {"names": names, "names_sha256": P.names_sha(names)}}}))
    p = copy.deepcopy(PREREG)
    p["population"]["sha"] = P.names_sha(names)
    pp = tmp_path / "prereg.json"
    pp.write_text(json.dumps(p))
    camp = tmp_path / "camp"
    verdicts = []
    for arm in R.arms:
        for s in R.seeds:
            man = {**_manifest(arm, s, n=40), "arm": "none", "draw_identity": NODE1,
                   "population_sha": P.names_sha(names)}
            draws = []
            for t in names:
                for i in range(40):
                    sha = f"{arm}{s}{t}{i}"
                    rec = {"target": t, "draw": i, "text": "by simp", "proof_sha": sha,
                           "decode_error": None}
                    if arm != "flat_ctl":
                        rec["tree_status"] = "ok"
                    draws.append(rec)
                    ok = (arm == "tree" and i < 10) or i < 2
                    verdicts.append({"target": t, "proof_sha": sha,
                                     "verdict": "accepted" if ok else "rejected"})
            _write_job(camp / "draws" / arm / f"seed{s}" / "epoch100", man, draws)
    (camp / "verdicts").mkdir()
    (camp / "verdicts" / "v.jsonl").write_text("".join(json.dumps(v) + "\n" for v in verdicts))
    (camp / "floor").mkdir()
    (camp / "floor" / "floor.json").write_text(json.dumps({"reachable": ["a"]}))
    g = tmp_path / "control.json"
    g.write_text(json.dumps({"accepted": 997, "n_targets": 1000, "population_key": "test1000"}))

    jobs = load_jobs(camp, {})
    assert {(j.run_tier, j.seed, j.init_seed) for j in jobs} == {
        (TIER[a], s, s) for a in R.arms for s in R.seeds}
    assert all((j.tree_statuses is None) == (j.run_tier == TIER["flat_ctl"]) for j in jobs)

    args = argparse.Namespace(campaign=str(camp), prereg=str(pp), population=str(fx), floor="",
                              gold_control=str(g), incumbent=[], out="")
    assert cmd_tt_score(args) == 0
    rows = {r["key"]: r for r in json.loads((camp / "tt-score" / "measurements.json").read_text())}
    # every complement target gains identically, so the interval is a point above 0
    assert rows["tt.k7"]["measured"] == T.QUALIFIES
    assert rows["tt.k8"]["measured"] == T.QUALIFIES
    assert rows["tt.floor_complement"]["measured"] == 2

    # a manifest with no run_tier in the campaign is refused, not dropped
    man = {**_manifest("tree", 1), "draw_identity": NODE1}
    man.pop("run_tier")
    _write_job(camp / "draws" / "legacy", man, [{"target": "a", "draw": 0, "text": "x",
                                                 "proof_sha": "p", "decode_error": None,
                                                 "tree_status": "ok"}])
    with pytest.raises(SystemExit, match="no run_tier"):
        cmd_tt_score(args)
