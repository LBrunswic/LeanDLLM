"""WP-P6 (2026-10-25): A6 is read INSIDE the main campaign, through its own view's controls — pure.

R11 makes controls per (VIEW, slice). The tree arm got its view's controls inside the main campaign
from WP-P3 (`tree_control_rows` / `tree_corrupt_rows`); A6 had none, so WP-P5's launcher put a6 in a
campaign of its own — where `v5e-score`, which pairs arms inside ONE campaign, could never read it
against a0. Now an arm read through A6's view (the stanza's `dv_arms`, or any arm drawn by a
`DvSampler`) is UNREAD on a slice unless that slice's DV gold control (`controls/<slice>/dv_gold/`:
`v5e-draw --sampler dv --gold` on A6's config) accepts at least `gold_accept_frac_min` AND its DV
corrupt control (`dv_corrupt/`: `--gold-corrupt K`) accepts at most `corrupt_accepted_max` with every
near miss answered. Absent, of another population or another view, empty, failing — the DV arms are
`undecided` and the text and tree arms are read as before; a DV CONTROL arm unread is every arm
unread. The text controls never stand in for A6, and A6's controls never for the text arms (a text
control recorded on A6's view is refused).

Also here: a target A6's producer refused at the eval load is `n` FAILURES in a6's pass@k, paired
against a0 on that target, never a dropped term (WP-P4's note).
"""
from __future__ import annotations

import pytest

from scmd.eval import v5e_score as S

NAMES = [f"t{i:03d}" for i in range(40)]
FLOOR = NAMES[:4]
COMP = NAMES[4:]
SHA = "b" * 64
TEXT_VIEW, DV_VIEW = "v" * 64, "d" * 64
FLAT = {"class": "ConfidenceSampler", "steps": 512, "temperature": 0.7, "syntax": "l1"}
DV = {"class": "DvSampler", "steps": 512, "temperature": 0.7, "syntax": "l1"}


def _job(label, seed, c, *, n=64, dv=False, refused=()):
    """`c` of `n` draws accepted per target; a target in `refused` is A6's producer refusing the eval
    load: `n` records with no text, joined exactly as `v5e_cli.load_job` joins them."""
    draws = []
    for t in NAMES:
        for j in range(n):
            if t in refused:
                draws.append({"target": t, "draw": j, "text": None, "proof_sha": None,
                              "decode_error": "dv_refused: dynamic_capacity"})
            else:
                draws.append({"target": t, "draw": j, "text": f"{label} {t} {j}", "proof_sha": f"{label}{t}{j}",
                              "decode_error": None})
    verdicts = {(d["target"], d["proof_sha"]): ("accepted" if d["draw"] < c else "rejected")
                for d in draws if d["text"] is not None}
    per, _ = S.join(draws, verdicts)
    return S.Job("none", seed, 24, 24, "node1|cuda:0|NVIDIA GeForce RTX 4090", SHA, per,
                 manifest={"sampler": DV if dv else FLAT, "view_id": DV_VIEW if dv else TEXT_VIEW},
                 run_tier=f"tier-{label}")


def _gate(arms=("a0", "a1", "a6"), seeds=(1,), **kw):
    g = {"arms": list(arms), "seeds": list(seeds), "epochs": 24, "draws_min": 33,
         "unverified_frac_max": 0.01, "verdict_conflicts_max": 0,
         "pointer_emission_ratio_epoch16_min": 0.5, "decision_resamples": 2000, "decision_seed": 7,
         "decision_ci": 0.95, "min_abs_gain": 0.02, "holm": True,
         "arms_by_tier": {f"tier-{a}": a for a in arms}, "control_tier": "tier-a0",
         "populations_sha": {"mathlib": SHA}, "gold_accept_frac_min": 0.99, "corrupt_accepted_max": 0,
         "dv_arms": ["a6"], "sampler": "ConfidenceSampler", "sampler_steps": 512, "sampler_temperature": 0.7,
         "sampler_syntax": "l1"}
    g.update(kw)
    return g


def _ctl(kind, *, view=TEXT_VIEW, **kw):
    d = {"n": 40, "accepted": 40 if kind == "gold" else 0, "decode_errors": 0, "unverified": 0,
         "excluded": 0, "population_sha": SHA, "gold": "gold" if kind == "gold" else "corrupted_gold x4",
         "view_id": view, "source": f"controls/mathlib/{kind}"}
    d.update(kw)
    return d


def _text():
    return {"gold": _ctl("gold"), "corrupt": _ctl("corrupt")}


def _dvc(gold=None, corrupt=None):
    return {"gold": _ctl("gold", view=DV_VIEW, source="controls/mathlib/dv_gold") if gold is None else gold,
            "corrupt": (_ctl("corrupt", view=DV_VIEW, source="controls/mathlib/dv_corrupt")
                        if corrupt is None else corrupt)}


def _detail(jobs, *, dv_controls="default", controls="default", arms=("a0", "a1", "a6")):
    return {"population": {"names": NAMES, "sha": SHA, "final": True, "key": "mathlib", "view_id": TEXT_VIEW},
            "floor": {"reachable": FLOOR, "battery": [], "n_unverified": 0}, "jobs": jobs, "conflicts": 0,
            "r9": {a: True for a in arms}, "controls": _text() if controls == "default" else controls,
            "dv_controls": _dvc() if dv_controls == "default" else dv_controls}


def _rows(detail, gate):
    return {r["key"]: r for r in S.s43f_measurements(detail, gate)}


def _jobs(*, a6_dv=True, refused=()):
    """a0 solves 2/64 everywhere; a1 and a6 solve 8/64: both clearly better than a0."""
    return [_job("a0", 1, 2), _job("a1", 1, 8), _job("a6", 1, 8, dv=a6_dv, refused=refused)]


# ══ which arms are DV arms ═══════════════════════════════════════════════════════════════════════
def test_dv_arms_are_the_declared_ones_plus_any_arm_drawn_by_a_dv_sampler():
    jobs = _jobs()
    g = _gate()
    S.label_jobs(jobs, g)
    assert S.dv_arm_labels(jobs, g) == ["a6"]
    assert S.dv_arm_labels(jobs, _gate(dv_arms=[])) == ["a6"]         # drawn by DvSampler: still one
    jobs = _jobs(a6_dv=False)
    S.label_jobs(jobs, g)
    assert S.dv_arm_labels(jobs, g) == ["a6"] and S.dv_arm_labels(jobs, _gate(dv_arms=[])) == []
    with pytest.raises(S.ScoreError, match="not among the stanza's arms"):
        S.dv_arm_labels(jobs, _gate(dv_arms=["a9"]))


# ══ the single-run rule ══════════════════════════════════════════════════════════════════════════
def test_passing_dv_controls_leave_a6_read_against_a0_in_the_one_campaign():
    r = _rows(_detail(_jobs()), _gate())
    g, c = r["eval.s43f_dv_gold_accept_frac.mathlib"], r["eval.s43f_dv_corrupt_accepted.mathlib"]
    assert (g["measured"], g["verdict"], c["measured"], c["verdict"]) == (1.0, "pass", 0, "pass")
    assert "Gates DV arm(s) a6 only" in g["source"]
    assert r["eval.s43f_single_verdict.a6"]["measured"] == "better"
    assert r["eval.s43f_single_verdict.a1"]["measured"] == "better"
    assert r["eval.s43f_gold_accept_frac.mathlib"]["verdict"] == "pass"     # the text view's, untouched


@pytest.mark.parametrize("why,kind,doc,needle", [
    ("absent", "gold", None, "MISSING"),
    ("below the bar", "gold", _ctl("gold", view=DV_VIEW, accepted=39), "DV arm(s) a6 are UNREAD"),
    ("another population", "gold", _ctl("gold", view=DV_VIEW, population_sha="e" * 64), "population"),
    ("the TEXT view's control in A6's place", "gold", _ctl("gold"), "not the DV arms' view"),
    ("no view recorded", "gold", _ctl("gold", view=None), "records no view_id"),
    ("zero records", "gold", _ctl("gold", view=DV_VIEW, n=0, accepted=0), "zero scored records"),
    ("a corrupt control in the gold place", "gold", _ctl("corrupt", view=DV_VIEW, accepted=0), "not the gold"),
    ("absent", "corrupt", None, "MISSING"),
    ("a near miss accepted", "corrupt", _ctl("corrupt", view=DV_VIEW, accepted=1), "DV arm(s) a6 are UNREAD"),
    ("near misses unanswered", "corrupt", _ctl("corrupt", view=DV_VIEW, unverified=3), "never verified"),
    ("near misses undecodable", "corrupt", _ctl("corrupt", view=DV_VIEW, decode_errors=2), "did not decode"),
    ("the gold control in the corrupt place", "corrupt", _ctl("gold", view=DV_VIEW, accepted=0), "not the corrupt"),
    ("the TEXT view's control in A6's place", "corrupt", _ctl("corrupt"), "not the DV arms' view"),
])
def test_a6_is_unread_on_a_failing_dv_control_and_the_text_arms_are_read(why, kind, doc, needle):
    dvc = _dvc()
    if doc is None:
        dvc.pop(kind)
    else:
        dvc[kind] = doc
    r = _rows(_detail(_jobs(), dv_controls=dvc), _gate())
    key = "eval.s43f_dv_gold_accept_frac.mathlib" if kind == "gold" else "eval.s43f_dv_corrupt_accepted.mathlib"
    assert r[key]["verdict"] == "fail" and needle in r[key]["source"], (why, r[key]["source"])
    v6 = r["eval.s43f_single_verdict.a6"]
    assert v6["measured"] == "undecided" and f"dv_{kind}.mathlib" in v6["source"], why
    assert r["eval.s43f_single_verdict.a1"]["measured"] == "better", why
    assert "dv_" not in r["eval.s43f_single_verdict.a1"]["source"]
    assert r["eval.s43f_single_gain.a6"]["measured"] > 0          # unread, not unmeasured


def test_no_dv_controls_at_all_leaves_only_a6_unread():
    r = _rows(_detail(_jobs(), dv_controls=None), _gate())
    for k in ("eval.s43f_dv_gold_accept_frac.mathlib", "eval.s43f_dv_corrupt_accepted.mathlib"):
        assert r[k]["verdict"] == "fail" and "MISSING" in r[k]["source"]
    assert r["eval.s43f_single_verdict.a6"]["measured"] == "undecided"
    assert r["eval.s43f_single_verdict.a1"]["measured"] == "better"


def test_the_text_controls_never_stand_in_for_a6_and_a6s_never_for_the_text_arms():
    # A6's controls in the TEXT controls' place: refused there (another view), so every arm is unread
    # (the control arm a0 is a text arm), whatever the DV controls say
    r = _rows(_detail(_jobs(), controls={"gold": _ctl("gold", view=DV_VIEW), "corrupt": _ctl("corrupt", view=DV_VIEW)}),
              _gate())
    assert r["eval.s43f_gold_accept_frac.mathlib"]["verdict"] == "fail"
    assert "the DV arms' view" in r["eval.s43f_gold_accept_frac.mathlib"]["source"]
    assert all(r[f"eval.s43f_single_verdict.{a}"]["measured"] == "undecided" for a in ("a1", "a6"))
    # a text control on the text arms' own view is read as before
    assert _rows(_detail(_jobs()), _gate())["eval.s43f_gold_accept_frac.mathlib"]["verdict"] == "pass"


def test_a_text_control_is_refused_as_a6s_only_where_a6s_view_is_another_view():
    """If the DV arm's jobs record the TEXT arms' own view (no A6 view to tell apart), a text control on
    that view is the text view's and is read; the DV controls then fail their own view check instead."""
    jobs = _jobs()
    jobs[2].manifest["view_id"] = TEXT_VIEW
    r = _rows(_detail(jobs), _gate())
    assert r["eval.s43f_gold_accept_frac.mathlib"]["verdict"] == "pass"
    assert r["eval.s43f_dv_gold_accept_frac.mathlib"]["verdict"] == "fail"
    assert "not the DV arms' view" in r["eval.s43f_dv_gold_accept_frac.mathlib"]["source"]


def test_no_dv_arm_no_dv_row():
    r = _rows(_detail(_jobs(a6_dv=False), dv_controls=None), _gate(dv_arms=[]))
    assert not any(k.startswith("eval.s43f_dv_") for k in r)
    assert r["eval.s43f_single_verdict.a6"]["measured"] == "better"


def test_a_dv_control_arm_unread_is_every_arm_unread():
    g = _gate(dv_arms=["a0"])
    jobs = [_job("a0", 1, 2, dv=True), _job("a1", 1, 8), _job("a6", 1, 8)]
    r = _rows(_detail(jobs, dv_controls=None), g)
    for a in ("a1", "a6"):
        assert r[f"eval.s43f_single_verdict.{a}"]["measured"] == "undecided"
        assert "dv_gold.mathlib" in r[f"eval.s43f_single_verdict.{a}"]["source"]


def test_the_two_seed_rule_withdraws_an_unread_dv_arm_from_d7():
    arms = ("a0", "a1", "a6")
    mk = lambda: [_job(a, s, c, dv=a == "a6") for s in (1, 2) for a, c in (("a0", 2), ("a1", 6), ("a6", 12))]  # noqa: E731
    g = _gate(seeds=(1, 2), holm=False)
    assert _rows(_detail(mk(), arms=arms), g)["eval.s43f_d7"]["measured"] == "a6"
    bad = _rows(_detail(mk(), dv_controls=None, arms=arms), g)
    assert bad["eval.s43f_qualifies.a6"]["measured"] is False and "UNREAD" in bad["eval.s43f_qualifies.a6"]["source"]
    assert bad["eval.s43f_d7"]["measured"] == "a1"


# ══ WP-P4's note: a target refused at A6's eval load is n failures, never dropped ═════════════════
def test_a_target_a6s_producer_refused_is_n_failures_paired_against_a0():
    refused = COMP[:5]
    jobs = _jobs(refused=refused)
    a6 = jobs[2]
    for t in refused:
        assert a6.nc(t) == (64, 0) and a6.per_target[t] == [S.DECODE_ERROR] * 64
    r = _rows(_detail(jobs), _gate())
    assert r["eval.s43f_draws_min"]["measured"] == 64 and r["eval.s43f_draws_min"]["verdict"] == "pass"
    # the gain is over EVERY complement target, the refused ones at pass@32 = 0 for a6
    tab = {t: (0.0 if t in refused else S.pass_at_k(64, 8, 32)) - S.pass_at_k(64, 2, 32) for t in COMP}
    assert r["eval.s43f_paired_gain.a6.seed1"]["measured"] == pytest.approx(S.mean(list(tab.values())), abs=1e-6)
    dropped = [v for t, v in tab.items() if t not in refused]
    assert r["eval.s43f_paired_gain.a6.seed1"]["measured"] < S.mean(dropped) - 0.01


# ══ the S50 draft requires A6's control rows on every slice, in both stanzas ═════════════════════
def test_the_s50_draft_requires_a6s_control_rows_on_every_slice_and_says_so():
    """Both stanzas (`[S50]`, `[S50b]`: a test holds them identical but for the read) require
    `eval.<stage>_dv_gold_accept_frac.<slice>` and `eval.<stage>_dv_corrupt_accepted.<slice>` on all
    five slices, as the tree rows are; `control_views` gains `dv`; the UNREAD clause names A6's
    controls; and the DvSampler pins WP-P1 set are untouched."""
    import tomllib
    from pathlib import Path

    from scmd.common.schemas import V6_SLICES

    doc = tomllib.loads((Path(__file__).resolve().parents[2] / "doc" / "v6-gates-draft-2026-10-19.toml")
                        .read_text(encoding="utf-8"))
    stanzas = [k for k, b in doc.items() if isinstance(b, dict) and (b.get("thresholds") or {}).get("dv_arms")]
    assert sorted(stanzas) == ["S50", "S50b"]
    for st in stanzas:
        b, t, low = doc[st], doc[st]["thresholds"], st.lower()
        for sl in V6_SLICES:
            assert f"eval.{low}_dv_gold_accept_frac.{sl}" in b["required_measurements"], (st, sl)
            assert f"eval.{low}_dv_corrupt_accepted.{sl}" in b["required_measurements"], (st, sl)
        assert set(t["control_views"]) == {"text", "tree", "dv"}
        assert "dv_gold_accept_frac" in t["control_views"]["dv"] and "dv_corrupt_accepted" in t["control_views"]["dv"]
        clause = b["do_not_proceed_if"]
        assert "A6's view" in clause and "`dv_arms`" in clause and "dv_gold" in clause
        assert t["dv_arms"] == ["a6"]
        assert (t["sampler_steps"], t["sampler_temperature"], t["sampler_syntax"]) == (512, 0.7, "l1")
