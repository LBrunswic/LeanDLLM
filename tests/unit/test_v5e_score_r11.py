"""WP-O (2026-10-24): the scorer's R11 conjunct (#33) and its input provenance (#23), pure.

R11 (the maintainer, 2026-10-20): controls are per (VIEW, slice), and an arm read through the TREE
view is UNREAD on a slice unless that slice's tree gold control accepts at least
`gold_accept_frac_min`. These tests hold `scmd.eval.v5e_score` to it on synthetic `detail`s — both
decision rules (the one-seed rule of the v6 draft and the two-seed rule of [S43f]/[S43h]) — and hold
the sha256-sidecar reader to its three formats. The end-to-end CLI cases are in
`tests/unit/test_v6_gates_draft.py`.
"""
from __future__ import annotations

import hashlib
import json

import pytest

from scmd.eval import v5e_score as S

NAMES = [f"t{i:03d}" for i in range(40)]
FLOOR = NAMES[:4]
COMP = NAMES[4:]
SHA = "b" * 64
TREE_SAMPLER = {"class": S.TREE_SAMPLER}
FLAT_SAMPLER = {"class": "ConfidenceSampler", "steps": 512, "temperature": 0.7}


def _job(label, seed, c, *, n=64, tree=False, ident="node1|cuda:0|NVIDIA GeForce RTX 4090", epoch=24):
    per = {t: ["accepted"] * c + ["rejected"] * (n - c) for t in NAMES}
    j = S.Job("none", seed, epoch, epoch, ident, SHA, per,
              manifest={"sampler": TREE_SAMPLER if tree else FLAT_SAMPLER}, run_tier=f"tier-{label}")
    return j


def _gate(arms=("a0", "a1", "a4"), seeds=(1,), **kw):
    g = {"arms": list(arms), "seeds": list(seeds), "epochs": 24, "draws_min": 33,
         "unverified_frac_max": 0.01, "verdict_conflicts_max": 0,
         "pointer_emission_ratio_epoch16_min": 0.5, "decision_resamples": 2000, "decision_seed": 7,
         "decision_ci": 0.95, "min_abs_gain": 0.02, "holm": True,
         "arms_by_tier": {f"tier-{a}": a for a in arms}, "control_tier": "tier-a0",
         "populations_sha": {"mathlib": SHA}, "gold_accept_frac_min": 0.99, "corrupt_accepted_max": 0,
         "tree_arms": ["a4"],
         # the flat pins (WP-M V10-03): a4, the tree arm, is held to the TreeSampler pins instead
         "sampler": "ConfidenceSampler", "sampler_steps": 512, "sampler_temperature": 0.7}
    g.update(kw)
    return g


def _controls():
    return {k: {"n": 40, "accepted": 40 if k == "gold" else 0, "population_sha": SHA, "source": k}
            for k in ("gold", "corrupt")}


def _tc(**kw):
    d = {"n_targets": 40, "accepted": 40, "source": "sidecar", "population_key": "mathlib",
         "view_id": "v" * 64, "limit": None, "refuse_tree_comparisons": False,
         "tree_print_failed": 0, "tree_print_failed_rate": 0.0, "path": "controls/mathlib/tree_gold/control.json"}
    d.update(kw)
    return d


def _tcc(**kw):
    """R11's other half (WP-P3): the tree view's corrupt control, passing — no near miss accepted,
    every one answered (`v5e_score.tree_corrupt_rows`; its refusals are test_eval_tree_corrupt_control.py's)."""
    d = {"kind": "corrupt", "corrupt_k": 4, "n_targets": 40, "n_near_misses": 160, "n_excluded_no_pointer": 0,
         "unanswered": 0, "accepted": 0, "source": "sidecar", "population_key": "mathlib",
         "view_id": "v" * 64, "limit": None, "path": "controls/mathlib/tree_corrupt/control.json"}
    d.update(kw)
    return d


def _detail(jobs, *, tree_control="default", tree_corrupt="default", arms=("a0", "a1", "a4"), **kw):
    d = {"population": {"names": NAMES, "sha": SHA, "final": True, "key": "mathlib", "view_id": "v" * 64},
         "floor": {"reachable": FLOOR, "battery": [], "n_unverified": 0}, "jobs": jobs, "conflicts": 0,
         "r9": {a: True for a in arms}, "controls": _controls(),
         "tree_control": _tc() if tree_control == "default" else tree_control,
         "tree_corrupt": _tcc() if tree_corrupt == "default" else tree_corrupt}
    d.update(kw)
    return d


def _rows(detail, gate):
    return {r["key"]: r for r in S.s43f_measurements(detail, gate)}


def _single_jobs(*, a4_tree=True):
    """a0 solves 2/64 everywhere; a1 and a4 solve 8/64: both clearly better than a0. a4 is drawn
    by the TreeSampler, as a declared tree arm must be (a flat-drawn tree arm is refused by the
    draw protocol, WP-P / R22)."""
    return [_job("a0", 1, 2), _job("a1", 1, 8), _job("a4", 1, 8, tree=a4_tree)]


# ══ which arms are tree arms ═════════════════════════════════════════════════════════════════════
def test_tree_arms_are_the_declared_ones_plus_any_arm_drawn_by_a_tree_sampler():
    jobs = _single_jobs(a4_tree=True)
    g = _gate()
    S.label_jobs(jobs, g)
    assert S.tree_arm_labels(jobs, g) == ["a4"]
    # undeclared, but drawn by a TreeSampler: still a tree arm (it cannot escape its control)
    assert S.tree_arm_labels(jobs, _gate(tree_arms=[])) == ["a4"]
    # declared, drawn flat: still a tree arm (the stanza says which view it is read through)
    jobs = _single_jobs(a4_tree=False)
    S.label_jobs(jobs, g)
    assert S.tree_arm_labels(jobs, g) == ["a4"]
    assert S.tree_arm_labels(jobs, _gate(tree_arms=[])) == []
    with pytest.raises(S.ScoreError, match="not among the stanza's arms"):
        S.tree_arm_labels(jobs, _gate(tree_arms=["a9"]))


# ══ the single-run rule (the v6 draft) ═══════════════════════════════════════════════════════════
def test_a_passing_tree_control_leaves_a4_read():
    r = _rows(_detail(_single_jobs()), _gate())
    assert r["eval.s43f_tree_gold_accept_frac.mathlib"]["measured"] == 1.0
    assert r["eval.s43f_tree_gold_accept_frac.mathlib"]["verdict"] == "pass"
    assert r["eval.s43f_tree_corrupt_accepted.mathlib"]["verdict"] == "pass"
    assert r["eval.s43f_single_verdict.a4"]["measured"] == "better"
    assert r["eval.s43f_single_verdict.a1"]["measured"] == "better"


def test_a_failing_tree_corrupt_control_leaves_a4_unread_and_a1_read():
    """WP-P3: the tree view's NEGATIVE control gates a4 the way its gold control does — a near miss
    accepted, or the control absent, and a4 is UNREAD; the text arm a1 is read as before."""
    for tcc in (_tcc(accepted=1), None):
        r = _rows(_detail(_single_jobs(), tree_corrupt=tcc), _gate())
        assert r["eval.s43f_tree_corrupt_accepted.mathlib"]["verdict"] == "fail"
        v4 = r["eval.s43f_single_verdict.a4"]
        assert v4["measured"] == "undecided" and "tree_corrupt.mathlib" in v4["source"]
        assert r["eval.s43f_single_verdict.a1"]["measured"] == "better"


@pytest.mark.parametrize("why,tc,needle", [
    ("absent", None, "MISSING"),
    ("below the bar", _tc(accepted=39), "Tree arm(s) a4 are UNREAD"),
    ("another slice", _tc(population_key="p2m"), "control of slice 'p2m'"),
    ("raw source", _tc(source="raw"), "not 'sidecar'"),
    ("a --limit sample", _tc(n_targets=20, accepted=20, limit=20), "--limit 20 sample"),
    ("short of the population", _tc(n_targets=39, accepted=39), "39 targets, not the slice's 40"),
    ("print refusal fired", _tc(refuse_tree_comparisons=True, tree_print_failed_rate=0.02), "refusal fired"),
    ("another view", _tc(view_id="w" * 64), "not the population's"),
    ("zero targets", _tc(n_targets=0, accepted=0), "zero targets"),
])
def test_a4_is_unread_on_a_failing_or_absent_tree_control_and_a1_is_not(why, tc, needle):
    r = _rows(_detail(_single_jobs(), tree_control=tc), _gate())
    row = r["eval.s43f_tree_gold_accept_frac.mathlib"]
    assert row["verdict"] == "fail" and needle in row["source"], (why, row["source"])
    v4 = r["eval.s43f_single_verdict.a4"]
    assert v4["measured"] == "undecided" and "tree_control.mathlib" in v4["source"], why
    # the text arm is read exactly as before, and its rows do not mention the tree control
    assert r["eval.s43f_single_verdict.a1"]["measured"] == "better", why
    assert "tree_control" not in r["eval.s43f_single_verdict.a1"]["source"]
    # a4's numbers are still emitted: it is unread, not unmeasured
    assert r["eval.s43f_single_gain.a4"]["measured"] > 0


def test_a_stanza_without_a_gold_bar_cannot_read_a_tree_arm():
    g = _gate()
    g.pop("gold_accept_frac_min")
    r = _rows(_detail(_single_jobs()), g)
    assert r["eval.s43f_tree_gold_accept_frac.mathlib"]["verdict"] == "fail"
    assert "pre-registers no" in r["eval.s43f_tree_gold_accept_frac.mathlib"]["source"]
    assert r["eval.s43f_single_verdict.a4"]["measured"] == "undecided"
    assert r["eval.s43f_single_verdict.a1"]["measured"] == "better"


def test_no_tree_arm_no_tree_row():
    """A stanza with no tree arm and no TreeSampler job emits no tree-control row (every pre-v6
    stanza is unchanged), and a missing tree control then gates nothing."""
    r = _rows(_detail(_single_jobs(a4_tree=False), tree_control=None), _gate(tree_arms=[]))
    assert not any(k.startswith("eval.s43f_tree_gold_accept_frac") for k in r)
    assert r["eval.s43f_single_verdict.a4"]["measured"] == "better"


def test_a_tree_control_arm_unread_is_every_arm_unread():
    g = _gate(tree_arms=["a0"])
    r = _rows(_detail(_single_jobs(a4_tree=False), tree_control=None), g)
    for a in ("a1", "a4"):
        assert r[f"eval.s43f_single_verdict.{a}"]["measured"] == "undecided"
        assert "tree_control.mathlib" in r[f"eval.s43f_single_verdict.{a}"]["source"]


# ══ the two-seed rule ([S43f]/[S43h] shape): D7 is re-picked without the unread tree arm ════════
def test_the_two_seed_rule_withdraws_an_unread_tree_arm_from_d7():
    arms = ("a0", "a1", "a4")
    jobs = [_job(a, s, c, tree=a == "a4") for s in (1, 2) for a, c in (("a0", 2), ("a1", 6), ("a4", 12))]
    g = _gate(seeds=(1, 2), holm=False)
    ok = _rows(_detail(jobs, arms=arms), g)
    assert ok["eval.s43f_d7"]["measured"] == "a4"          # the larger two-seed gain
    jobs = [_job(a, s, c, tree=a == "a4") for s in (1, 2) for a, c in (("a0", 2), ("a1", 6), ("a4", 12))]
    bad = _rows(_detail(jobs, tree_control=None, arms=arms), g)
    assert bad["eval.s43f_qualifies.a4"]["measured"] is False
    assert "UNREAD" in bad["eval.s43f_qualifies.a4"]["source"]
    assert bad["eval.s43f_qualifies.a1"]["measured"] is True
    assert bad["eval.s43f_d7"]["measured"] == "a1"


# ══ #23: the write-time sha256 sidecars ══════════════════════════════════════════════════════════
def test_sidecar_formats_and_statuses(tmp_path):
    f = tmp_path / "v.jsonl"
    f.write_bytes(b'{"x": 1}\n')
    h = hashlib.sha256(f.read_bytes()).hexdigest()
    assert S.read_sha256_sidecar(f) is None
    for text in (h, f"{h}  v.jsonl\n", json.dumps({"sha256": h.upper()})):
        (tmp_path / "v.jsonl.sha256").write_text(text)
        assert S.read_sha256_sidecar(f) == h
    (tmp_path / "v.jsonl.sha256").write_text("not a digest")
    assert S.read_sha256_sidecar(f) == ""
    g = tmp_path / "w.jsonl"
    g.write_bytes(b"other\n")
    (tmp_path / "w.jsonl.sha256").write_text(h)
    e = tmp_path / "e.jsonl"
    e.write_bytes(b"")
    prov = S.provenance_of([f, g, e, tmp_path / "missing.jsonl", f], root=tmp_path)
    by = {p["path"]: p for p in prov}
    assert set(by) == {"v.jsonl", "w.jsonl", "e.jsonl"}           # missing files skipped, dupes once
    assert by["v.jsonl"]["sidecar"] == "malformed" and by["w.jsonl"]["sidecar"] == "mismatch"
    assert by["e.jsonl"]["sidecar"] == "absent"
    assert by["e.jsonl"]["sha256"] == hashlib.sha256(b"").hexdigest()
    row, ok = S.provenance_row(prov)
    assert not ok and row["verdict"] == "fail" and row["measured"]["mismatch"] == 1
    assert row["measured"]["malformed"] == 1 and row["measured"]["absent"] == 1
    (tmp_path / "v.jsonl.sha256").write_text(h)
    row, ok = S.provenance_row(S.provenance_of([f, e], root=tmp_path))
    assert ok and row["measured"]["verified"] == 1 and row["measured"]["absent"] == 1


def test_a_provenance_mismatch_leaves_every_arm_unread_and_no_provenance_no_row():
    prov = [{"path": "verdicts/x.jsonl", "sha256": "0" * 64, "sidecar": "mismatch", "recorded": "1" * 64}]
    r = _rows(_detail(_single_jobs(), provenance=prov), _gate())
    assert r["eval.s43f_input_sha256"]["verdict"] == "fail"
    for a in ("a1", "a4"):
        assert r[f"eval.s43f_single_verdict.{a}"]["measured"] == "undecided"
    assert "eval.s43f_input_sha256" not in _rows(_detail(_single_jobs()), _gate())


def test_load_tree_control_reads_the_measure_tools_output(tmp_path):
    p = tmp_path / "control.json"
    assert S.load_tree_control(p) is None
    p.write_text(json.dumps({"n_targets": 964, "accepted": 960, "accepted_rate": 0.995851, "pass": True,
                             "tree_print_failed": 1, "tree_print_failed_rate": 0.001037,
                             "refuse_tree_comparisons": False, "source": "sidecar",
                             "population_key": "mathlib", "view_id": "9ba56a78", "limit": None,
                             "rows_not_read": [1, 2, 3]}))
    tc = S.load_tree_control(p)
    assert tc["path"] == str(p) and tc["accepted"] == 960 and "rows_not_read" not in tc
    rows, ok = S.tree_control_rows(tc, "mathlib", [f"n{i}" for i in range(964)],
                                   {"view_id": "9ba56a78"}, {"gold_accept_frac_min": 0.99}, ["a4"])
    assert ok and rows[0]["measured"] == round(960 / 964, 6)
