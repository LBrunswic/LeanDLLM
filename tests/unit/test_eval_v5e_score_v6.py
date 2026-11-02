"""`v5e-score` on v6-shaped reads (WP-M batch B11): checkpoints that are not whole epochs, the
draw protocol a stanza pins, and the negative verifier control.

r4 read v6 at fixed STEPS (252,300 and 756,900 — 29.24 and 87.72 epochs at 8,629 steps/epoch), so
`_checkpoint` recorded `epochs_completed = None` for every read, and every place the scorer keyed a
checkpoint by its epoch collapsed them into one (V12-02, V12-03). R19 (2026-10-25) has since moved
every v6 READ onto a whole epoch (`scmd.train.loop.epoch_schedule`), but a checkpoint off a whole
epoch is still drawable (a probe, a diagnostic) and must still be told apart, so these tests keep
r4's two step reads as their off-epoch examples — asserted off-epoch under R19's schedule. The
[S43f]-shaped cases these tests also run are the inertness half: whole-epoch checkpoints keep their
`e<epoch>` column and group, byte for byte.
"""
from __future__ import annotations

import json

import pytest

from scmd.eval import v5e_score as S
from scmd.report.queries import load_gates, thresholds

GATE = dict(thresholds(load_gates(), "S43f"))
ARMS, SEEDS = list(GATE["arms"]), list(GATE["seeds"])
NAMES = [f"t{i:03d}" for i in range(40)]
FLOOR, COMP = NAMES[:4], NAMES[4:]
SHA = "a" * 64
NODE1 = "node1|cuda:0|NVIDIA GeForce RTX 4090"
#: r4's two read steps of one arm (WP-F's 1x branch end and 3x trunk end, retired by R19): kept as
#: OFF-EPOCH checkpoints — under R19's schedule on the encode view neither is a whole epoch
STEP_1X, STEP_3X = 252300, 756900


def test_the_step_examples_are_off_epoch_under_r19s_schedule():
    """On the schedule of the view the v6 configs pin (A0's own `n_examples`, WP-P7)."""
    from pathlib import Path

    from scmd.train.loop import epoch_schedule
    from scmd.train.run import RunSpec

    a0 = RunSpec.load(Path(__file__).resolve().parents[2] / "configs" / "pilot40m-v6.toml", ["seed=1"])
    s = epoch_schedule(a0.n_examples, a0.micro_batch * a0.accum_steps)
    assert STEP_1X % s.spe and STEP_3X % s.spe, "an off-epoch example landed on a whole epoch"
    assert (s.read_1x, s.read_3x) != (STEP_1X, STEP_3X)


def _job(arm, seed, solved, *, n=64, epoch=100, step=None, ident=NODE1, sampler=None, label=""):
    per = {t: ["accepted"] * solved.get(t, 0) + ["rejected"] * (n - solved.get(t, 0)) for t in NAMES}
    man = {"checkpoint": {"step": step, "epochs_completed": epoch, "run_epochs": 100}}
    if sampler is not None:
        man["sampler"] = sampler
    return S.Job(arm, seed, epoch, 100, ident, SHA, per, manifest=man, label=label)


def _campaign(**kw):
    return [_job(a, s, {t: 2 + (4 if a == "lean_core" else 0) for t in COMP}, **kw)
            for s in SEEDS for a in ARMS]


def _detail(jobs, **kw):
    d = {"population": {"names": NAMES, "sha": SHA, "final": True},
         "floor": {"reachable": FLOOR, "battery": ["rfl"], "n_unverified": 0},
         "jobs": jobs, "conflicts": 0, "r9": {a: True for a in ARMS}}
    d.update(kw)
    return d


def _rows(detail, gate=None):
    return {r["key"]: r for r in S.s43f_measurements(detail, gate or {**GATE, "test1000_population_sha": SHA})}


# ══ V12-02: the per_target column of a step endpoint ═════════════════════════════════════════════
def _write_campaign(camp, extra):
    """[S43f]'s six headline jobs (epoch 100) plus `extra`: `(arm, seed, step, epochs_completed)`
    jobs of the same arm, as the CLI reads a campaign directory."""
    from scmd.lean.v5e_verify import proof_sha

    verdicts = {}
    jobs = [(a, s, 252300, 100) for a in ARMS for s in SEEDS] + list(extra)
    for i, (arm, s, step, ep) in enumerate(jobs):
        d = camp / "draws" / arm / f"seed{s}" / f"job{i}"
        d.mkdir(parents=True)
        rows = []
        for t in NAMES:
            for j in range(40):
                txt = f":= {arm} {t} {j % 8}"
                rows.append({"target": t, "draw": j, "text": txt, "proof_sha": proof_sha(txt),
                             "decode_error": None})
                verdicts[(t, proof_sha(txt))] = {"target": t, "proof_sha": proof_sha(txt),
                                                 "verdict": "accepted" if j % 8 == 0 else "rejected"}
        (d / "draws.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
        (d / "manifest.json").write_text(json.dumps({
            "arm": arm, "seed": s, "draw_identity": NODE1, "population_sha": SHA,
            "checkpoint": {"step": step, "epochs_completed": ep, "run_epochs": 100}}))
    (camp / "verdicts").mkdir()
    (camp / "verdicts" / "all.jsonl").write_text("".join(json.dumps(v) + "\n" for v in verdicts.values()))
    (camp / "floor").mkdir()
    (camp / "floor" / "floor.json").write_text(json.dumps({"reachable": FLOOR, "battery": [],
                                                           "n_unverified": 0}))


def test_two_step_endpoints_of_one_arm_get_distinct_columns(tmp_path):
    """Two reads of `none` seed 1 at steps 252,300 and 756,900 (`epochs_completed` None, as every
    v6 checkpoint is) are two columns, `.s252300` and `.s756900`. They both wrote `.eNone` and
    `v5e-score` died AFTER `measurements.json` was on disk, leaving a partial score directory. A
    whole-epoch job keeps its `.e<epoch>` column ([S43f]'s, which the bridge reads)."""
    from scmd.eval.cli import main

    camp = tmp_path / "c"
    _write_campaign(camp, [("none", 1, STEP_1X, None), ("none", 1, STEP_3X, None)])
    out = tmp_path / "o"
    main(["v5e-score", "--campaign", str(camp), "--out", str(out)])
    per = [json.loads(line) for line in (out / "per_target.jsonl").read_text().splitlines()]
    assert len(per) == len(NAMES)
    cols = set(per[0]) - {"target", "floor"}
    assert {f"none.seed1.s{STEP_1X}", f"none.seed1.s{STEP_3X}", "none.seed1.e100"} <= cols, cols
    assert per[0][f"none.seed1.s{STEP_1X}"] == [40, 5]
    assert (out / "SUMMARY.json").is_file()


def test_a_column_collision_is_refused_before_anything_is_written(tmp_path):
    """Two jobs that record neither a whole epoch nor a step still collide — the scorer will not
    tell them apart by a guess — and the refusal now comes before `measurements.json`, so a
    refused score leaves no partial directory."""
    from scmd.eval.cli import main

    camp = tmp_path / "c"
    _write_campaign(camp, [("none", 1, None, None), ("none", 1, None, None)])
    out = tmp_path / "o"
    with pytest.raises(SystemExit, match=r"two jobs write column 'none\.seed1\.eNone'"):
        main(["v5e-score", "--campaign", str(camp), "--out", str(out)])
    assert not (out / "measurements.json").exists()


# ══ V12-03: one card per (checkpoint, seed) — a step checkpoint is its own group ═════════════════
def test_step_endpoints_on_two_permitted_cards_are_valid():
    """The amended rule (2026-10-07) is one card per (checkpoint, seed) group, any of `draw_hosts`.
    Two step reads of seed 1 (`epochs_completed` None) are two checkpoints, so drawing one on node1
    and the other on another permitted card is valid; the two were one `epochNone` group, read as
    a split. The same checkpoint on two cards is still a split."""
    other = next(h for h in GATE["draw_hosts"] if h != "node1")
    far = f"{other}|cuda:0|NVIDIA GeForce RTX 4090"
    jobs = _campaign() + [_job("none", 1, {}, epoch=None, step=STEP_1X),
                          _job("none", 1, {}, epoch=None, step=STEP_3X, ident=far)]
    row = _rows(_detail(jobs))["eval.s43f_draw_host"]
    assert row["verdict"] == "pass", row["measured"]
    jobs.append(_job("lean_core", 1, {}, epoch=None, step=STEP_3X))          # STEP_3X now on two cards
    row = _rows(_detail(jobs))["eval.s43f_draw_host"]
    assert row["verdict"] == "fail"
    assert row["measured"]["split"] == {f"step{STEP_3X}.seed1": sorted([NODE1, far])}


# ══ X3-g01: the negative control must have reached the verifier ══════════════════════════════════
def _control(n, accepted, *, decode_errors=0, unverified=0):
    return {"n": n, "accepted": accepted, "decode_errors": decode_errors, "unverified": unverified,
            "excluded": 0, "population_sha": SHA, "source": "c"}


@pytest.mark.parametrize("corrupt", [_control(10, 0, decode_errors=10), _control(30, 0, unverified=30),
                                     _control(10, 0, decode_errors=9), _control(10, 0, unverified=1)],
                         ids=["all_decode_errors", "all_unverified", "one_verified", "one_unanswered"])
def test_a_corrupt_control_with_no_verified_near_miss_is_invalid(corrupt):
    """`corrupt_accepted <= 0` is evidence only over near misses the verifier ANSWERED. A near miss
    that did not decode (one raising corruption writes ONE `decode_error` record for the target,
    `v5e_cli`) or was never answered is no rejection, so the row used to pass vacuously — 0
    accepted of 10, all decode errors. Every scored near miss must reach a verdict, or the slice is
    UNREAD; the gold control and the bounds are untouched."""
    gate = {"gold_accept_frac_min": 0.99, "corrupt_accepted_max": 0}
    gold = _control(10, 10)
    rows, valid = S.control_rows({"gold": gold, "corrupt": corrupt}, "mathlib", SHA, gate)
    row = {r["key"]: r for r in rows}["eval.s43f_corrupt_accepted.mathlib"]
    assert valid is False and row["verdict"] == "fail", row
    assert "REFUSED" in row["source"] and "verdict" in row["source"]
    # the clean control still passes: every near miss answered, none accepted
    rows, valid = S.control_rows({"gold": gold, "corrupt": _control(10, 0)}, "mathlib", SHA, gate)
    assert valid is True


# ══ V10-03 / V12-06: the draw protocol the stanza pins ═══════════════════════════════════════════
S43F_SAMPLER = {"class": "ConfidenceSampler", "steps": 32, "temperature": 0.7}


def _v6_gate(**kw):
    """[S43f]'s stanza with WP-H's control bounds: a v6-shaped stanza (`gold_accept_frac_min`
    declared), which pins its sampler as [S43f]'s does (`sampler`, `sampler_steps`,
    `sampler_temperature`)."""
    return {**GATE, "test1000_population_sha": SHA, "gold_accept_frac_min": 0.99,
            "corrupt_accepted_max": 0, **kw}


#: WP-P6: A6's view, which a DV arm's jobs record and its own controls must name (R11)
DV_VIEW = "d" * 64


def _dv_control(n, accepted, kind):
    return {**_control(n, accepted), "gold": "gold" if kind == "gold" else "corrupted_gold x4",
            "view_id": DV_VIEW}


def _v6_detail(jobs):
    # the text view's controls, and A6's (`controls/<slice>/dv_*/`: read only where a DV arm exists)
    return _detail(jobs, controls={"gold": _control(10, 10), "corrupt": _control(10, 0)},
                   dv_controls={"gold": _dv_control(10, 10, "gold"), "corrupt": _dv_control(10, 0, "corrupt")})


def test_a_job_drawn_under_another_sampler_than_the_stanza_is_unread():
    """An arm drawn at temperature 1.0 under a stanza pinning 0.7 is another measurement: the
    protocol row fails and D7 stays `none`, UNREAD, where the job used to be paired and read. The
    clean campaign passes the row and decides; [S43f]'s own stanza (no WP-H key) emits no row."""
    assert {GATE["sampler"], GATE["sampler_steps"], GATE["sampler_temperature"]} == {
        "ConfidenceSampler", 32, 0.7}
    rows = _rows(_v6_detail(_campaign(sampler=S43F_SAMPLER)), _v6_gate())
    assert rows["eval.s43f_sampler"]["verdict"] == "pass"
    assert rows["eval.s43f_sampler"]["measured"] == "confidence/steps=32/T=0.7"
    assert rows["eval.s43f_d7"]["measured"] == "lean_core"
    jobs = _campaign(sampler=S43F_SAMPLER)
    jobs[-2] = _job("lean_core", SEEDS[1], {t: 6 for t in COMP},
                    sampler={**S43F_SAMPLER, "temperature": 1.0})
    rows = _rows(_v6_detail(jobs), _v6_gate())
    assert rows["eval.s43f_sampler"]["verdict"] == "fail"
    assert "temperature 1.0, the stanza pins 0.7" in rows["eval.s43f_sampler"]["source"]
    assert rows["eval.s43f_d7"]["measured"] == "none" and "sampler" in rows["eval.s43f_d7"]["source"]
    # a job whose manifest records no sampler at all is no match either
    jobs[-2] = _job("lean_core", SEEDS[1], {t: 6 for t in COMP})
    assert _rows(_v6_detail(jobs), _v6_gate())["eval.s43f_sampler"]["verdict"] == "fail"
    # [S43f]'s signed stanza is scored exactly as before: no protocol row
    assert "eval.s43f_sampler" not in _rows(_detail(_campaign(sampler=S43F_SAMPLER)))


def test_the_sampler_entry_defaults_are_the_draw_paths_own():
    """A `ConfidenceSampler` entry OMITS a knob at its default, and the protocol row reads an
    omitted key as that default — so the table must be the draw path's defaults, not a copy."""
    from scmd.eval.v5e_draw import DrawConfig
    from scmd.model.sample import SamplerConfig

    fields = DrawConfig.__dataclass_fields__
    assert S.SAMPLER_ENTRY_DEFAULTS == {"syntax": fields["syntax"].default,
                                        "max_take_per_step": SamplerConfig.max_take_per_step,
                                        "precision": fields["precision"].default,
                                        "abort_after_step": SamplerConfig.abort_after_step}
    assert "syntax" not in DrawConfig(n=1, steps=1, temperature=0.7, batch=1, draw_seed=0,
                                      load_seed=0, load_epoch=0).as_dict()


# ══ WP-P1: an arm whose question IS its sampler class (A5 natural AR, A6 dynamic vocabulary) ═══════
def _entry(kind: str) -> dict:
    """The manifest `sampler` entry the REAL draw path writes for an AR (`v5e_cli.ar_sampler`) or a
    DV (`v5e_cli.dv_sampler`) job at [S43f]'s steps/temperature (syntax off), so the protocol is
    tested against what a draw records, not a hand copy of it."""
    from scmd.eval import v5e_cli as V
    from scmd.eval.v5e_draw import DrawConfig

    dcfg = DrawConfig(n=1, steps=32, temperature=0.7, batch=1, draw_seed=0, load_seed=0, load_epoch=0)
    return dict((V.ar_sampler if kind == "ar" else V.dv_sampler)(dcfg)[1])


AR_ENTRY, DV_ENTRY = _entry("ar"), _entry("dv")


def _class_campaign(**samplers):
    """[S43f]'s six headline jobs, each arm drawn under `samplers.get(arm, S43F_SAMPLER)`; a DvSampler
    job records A6's view (WP-P6: its controls are matched to it)."""
    jobs = [_job(a, s, {t: 2 + (4 if a == "lean_core" else 0) for t in COMP},
                 sampler=samplers.get(a, S43F_SAMPLER)) for s in SEEDS for a in ARMS]
    for j in jobs:
        if (j.manifest.get("sampler") or {}).get("class") == "DvSampler":
            j.manifest["view_id"] = DV_VIEW
    return jobs


def test_ar_and_dv_arms_are_held_to_their_own_sampler_class_and_the_shared_pins():
    """A5 is drawn by `ArSampler` (`v5e-draw --sampler ar`) and A6 by `DvSampler` (`--sampler dv`):
    under the flat pins (a `ConfidenceSampler`) each would fail the protocol row and leave EVERY arm
    unread. A stanza declaring `ar_arms` / `dv_arms` holds those arms to their own class, one
    signature per class, and to the flat pins that class records: an AR draw has no step budget, so
    only `sampler_temperature`; a DV draw `sampler_steps`, `sampler_temperature`, `sampler_syntax`.
    The flat arms are read exactly as before."""
    gate = _v6_gate(ar_arms=["top100"], dv_arms=["lean_core"])
    ok = _class_campaign(top100=AR_ENTRY, lean_core=DV_ENTRY)
    rows = _rows(_v6_detail(ok), gate)
    assert rows["eval.s43f_sampler"]["verdict"] == "pass", rows["eval.s43f_sampler"]["source"]
    assert rows["eval.s43f_sampler"]["measured"] == "confidence/steps=32/T=0.7"
    src = rows["eval.s43f_sampler"]["source"]
    assert "ArSampler" in src and "DvSampler" in src
    assert rows["eval.s43f_d7"]["measured"] == "lean_core"
    sp = S.sampler_protocol(ok, gate)
    assert sp["class_pins"]["ar_arms"] == {"class": "ArSampler", "temperature": 0.7}
    assert sp["class_pins"]["dv_arms"] == {"class": "DvSampler", "steps": 32, "temperature": 0.7}
    # a stanza pinning the grammar holds the DV arm to it (an omitted `syntax` reads as `off`)
    l1 = _v6_gate(ar_arms=["top100"], dv_arms=["lean_core"], sampler_syntax="off")
    assert S.sampler_protocol(ok, l1)["class_pins"]["dv_arms"]["syntax"] == "off"
    assert not S.sampler_protocol(ok, l1)["problems"]
    # each refusal: another class, another temperature, another step budget, an undeclared AR arm
    cases = {"ar_as_confidence": (gate, dict(top100=S43F_SAMPLER, lean_core=DV_ENTRY), "class"),
             "ar_temperature": (gate, dict(top100={**AR_ENTRY, "temperature": 1.0}, lean_core=DV_ENTRY),
                                "temperature 1.0"),
             "dv_steps": (gate, dict(top100=AR_ENTRY, lean_core={**DV_ENTRY, "steps": 64}), "steps 64"),
             "dv_syntax": (_v6_gate(ar_arms=["top100"], dv_arms=["lean_core"], sampler_syntax="off"),
                           dict(top100=AR_ENTRY, lean_core={**DV_ENTRY, "syntax": "l1"}), "syntax 'l1'"),
             "undeclared_ar": (_v6_gate(), dict(top100=AR_ENTRY), "class 'ArSampler'")}
    for why, (g, smp, needle) in cases.items():
        r = _rows(_v6_detail(_class_campaign(**smp)), g)
        assert r["eval.s43f_sampler"]["verdict"] == "fail", why
        assert needle in r["eval.s43f_sampler"]["source"], (why, r["eval.s43f_sampler"]["source"])
        assert r["eval.s43f_d7"]["measured"] == "none", why
    # two AR signatures among the AR arm's own jobs is a split, as for the flat arms
    split = _class_campaign(top100=AR_ENTRY, lean_core=DV_ENTRY)
    split[-1] = _job("top100", SEEDS[-1], {t: 2 for t in COMP}, sampler={**AR_ENTRY, "top_k": 5})
    r = _rows(_v6_detail(split), gate)
    assert r["eval.s43f_sampler"]["verdict"] == "fail" and "ArSampler" in r["eval.s43f_sampler"]["source"]


def test_a_class_arm_must_be_a_labelled_arm_and_in_one_class_only():
    with pytest.raises(S.ScoreError, match="ar_arms"):
        S.sampler_protocol(_class_campaign(), _v6_gate(ar_arms=["a9"]))
    with pytest.raises(S.ScoreError, match="more than one sampler class"):
        S.sampler_protocol(_class_campaign(), _v6_gate(ar_arms=["top100"], dv_arms=["top100"]))
    with pytest.raises(S.ScoreError, match="more than one sampler class"):
        S.sampler_protocol(_class_campaign(), _v6_gate(ar_arms=["top100"]), tree_arms=["top100"])


# ══ V12-07 / V12-08: the stop clause keyed by the stage's arm label, its rows under the stage ═════
def _ptr(arm, seed, *, tier=None, epoch=16, ratio=0.8):
    rec = {"arm": arm, "seed": seed, "ratio": ratio, "pred_share": 0.08, "gold_share": 0.1,
           "n_rows": 10, "n_real_masked": 100, "checkpoint": {"epochs_completed": epoch, "step": 1}}
    if tier is not None:
        rec["run_tier"] = tier
    return rec


def test_the_epoch16_pointer_records_are_keyed_by_the_stages_arm_label():
    """Every flat v6 arm's VIEW arm is `none`, so keying the stop-clause records by it (as [S43f]
    did) let one arm's epoch-16 record overwrite another's (WP-M V12-07). Under `arms_by_tier` each
    record is keyed by its run tier's label — the label the score uses for the arm's jobs; without a
    table ([S43f], [S43h]) by the view's arm, exactly as before. Records at another epoch are not
    the stop clause's."""
    gate = {"arms_by_tier": {"t-none": "a0", "t-a1": "a1"}, "control_tier": "t-none"}
    recs = [("ptr/a0.json", _ptr("none", 1, tier="t-none", ratio=0.7)),
            ("ptr/a1.json", _ptr("none", 1, tier="t-a1", ratio=0.4)),
            ("ptr/a1-e17.json", _ptr("none", 1, tier="t-a1", epoch=17))]
    got = S.ptr16_by_label(recs, gate)
    assert sorted(got) == [("a0", 1), ("a1", 1)]
    assert (got[("a0", 1)]["ratio"], got[("a1", 1)]["ratio"]) == (0.7, 0.4)
    # [S43f]'s shape: no table, keyed by the view's arm (the run tier is not read)
    plain = S.ptr16_by_label([("p/x.json", _ptr("lean_core", 2)), ("p/y.json", _ptr("none", 2))], GATE)
    assert sorted(plain) == [("lean_core", 2), ("none", 2)]
    # refusals: no run tier under a table, an unmapped tier, two records for one (label, seed)
    with pytest.raises(S.ScoreError, match="records no run_tier"):
        S.ptr16_by_label([("p/x.json", _ptr("none", 1))], gate)
    with pytest.raises(S.ScoreError, match="'t-other' is not in arms_by_tier"):
        S.ptr16_by_label([("p/x.json", _ptr("none", 1, tier="t-other"))], gate)
    with pytest.raises(S.ScoreError, match=r"two epoch-16 pointer records for a1 seed 1: p/x.json, p/y.json"):
        S.ptr16_by_label([("p/x.json", _ptr("none", 1, tier="t-a1")), ("p/y.json", _ptr("none", 1, tier="t-a1"))], gate)
    with pytest.raises(S.ScoreError, match="two epoch-16 pointer records for none seed 1"):
        S.ptr16_by_label([("p/x.json", _ptr("none", 1)), ("p/y.json", _ptr("none", 1))], GATE)


def test_the_not_measured_line_names_the_stages_row(capsys):
    """V12-08: `pass@128 needs more than 128 draws` was printed as `eval.s43f_pass128` under every
    stage; it names the row the stage would have emitted (`stage_keys`' rename, one rule)."""
    from scmd.eval.v5e_cli import stage_keys

    S.s43f_measurements(_detail(_campaign()), {**GATE, "test1000_population_sha": SHA}, stage="S50b")
    out = capsys.readouterr().out
    assert "NOT MEASURED: eval.s50b_pass128" in out and "s43f_pass128" not in out
    S.s43f_measurements(_detail(_campaign()), {**GATE, "test1000_population_sha": SHA})
    assert "NOT MEASURED: eval.s43f_pass128" in capsys.readouterr().out          # [S43f]: unchanged
    for k in ("eval.s43f_x", "train.s43f_y", "eval.ambient_floor_v5e_mathlib"):
        assert S.stage_key(k, "S50") == stage_keys([{"key": k}], "S50")[0]["key"]


# ══ the 2026-10-31 relaxation: one card per (arm, checkpoint, seed), the host term stated ═════════
RTX4090_B = "jiaming-US-Desktop-Infinite-RS|cuda|NVIDIA GeForce RTX 4090"
RTX5080 = "ws-rtx5080-top|cuda|NVIDIA GeForce RTX 5080"
ARM_GATE = {**GATE, "test1000_population_sha": SHA, "draw_card_unit": "arm",
            "host_terms": {"ada-24g": "pass@32 +0.00388 (the measured term)"}}


def _spread():
    """none on node1, lean_core on the borrowed 4090, top100 on a 5080 — every arm on its own card."""
    card = {"none": NODE1, "lean_core": RTX4090_B, "top100": RTX5080}
    return [_job(a, s, {t: 2 for t in COMP}, ident=card[a]) for s in SEEDS for a in ARMS]


def test_arms_on_different_cards_are_valid_under_the_arm_unit_and_the_host_term_is_stated():
    rows = _rows(_detail(_spread()), ARM_GATE)
    assert rows["eval.s43f_draw_host"]["verdict"] == "pass", rows["eval.s43f_draw_host"]["measured"]
    term = rows["eval.s43f_host_term"]
    assert term["tol"] == "report-only" and term["verdict"] == "pass"
    pairs = term["measured"]["pairs"]
    assert term["measured"]["cross_card_pairs"] == 2 * len(SEEDS)
    for s in SEEDS:
        same_class = pairs[f"lean_core vs none @ epoch100.seed{s}"]
        assert same_class.startswith("two cards, one class ada-24g") and same_class.endswith("(the measured term)")
        cross = pairs[f"top100 vs none @ epoch100.seed{s}"]
        assert cross.startswith("two classes blackwell-16g / ada-24g") and cross.endswith("UNMEASURED")


def test_the_same_campaign_is_a_split_under_the_group_unit_and_its_rows_are_unchanged():
    """`draw_card_unit` absent ([S43f]/[S43h]) is the old rule, and no host-term row appears."""
    rows = _rows(_detail(_spread()))
    assert rows["eval.s43f_draw_host"]["verdict"] == "fail" and "eval.s43f_host_term" not in rows
    assert _rows(_detail(_spread()), {**ARM_GATE, "draw_card_unit": "group"})["eval.s43f_draw_host"]["verdict"] == "fail"


def test_one_arm_split_over_two_cards_is_refused_under_the_arm_unit():
    """GAP-M7-008's case: an ablation is read against its arm's own draws, so it is that arm's card."""
    jobs = _spread()
    per = {t: ["rejected"] * 64 for t in NAMES}
    man = {"checkpoint": {"step": None, "epochs_completed": 100, "run_epochs": 100}}
    jobs.append(S.Job("none", SEEDS[0], 100, 100, RTX4090_B, SHA, per, ablation="deps_removed", manifest=man))
    row = _rows(_detail(jobs), ARM_GATE)["eval.s43f_draw_host"]
    assert row["verdict"] == "fail"
    assert row["measured"]["split"] == {f"none.epoch100.seed{SEEDS[0]}": sorted([NODE1, RTX4090_B])}


def test_an_unknown_card_unit_is_refused_and_a_card_is_classed_by_its_name():
    with pytest.raises(S.ScoreError, match="draw_card_unit"):
        _rows(_detail(_spread()), {**ARM_GATE, "draw_card_unit": "card"})
    assert S.card_class(NODE1) == S.card_class(RTX4090_B) == "ada-24g"
    assert S.card_class(RTX5080) == "blackwell-16g"
    assert S.card_class("hyperlolipop|cuda|NVIDIA GeForce RTX 4090 Laptop GPU") == "ada-laptop-16g"
    assert S.card_class("h|cuda|Tesla T4").startswith("unclassified")


# ══ the 2026-11-01 ruling: rented RTX 4090s admitted by role, one card per draw JOB ═══════════════
RENTED_A, RENTED_B = "ab9b497d08eb", "c0ffee12ab34"


def _rented_ident(host, *, tflops=154.3, rec_host=None, torch_v="2.11.0+cu128"):
    card = "NVIDIA GeForce RTX 4090"
    return {"host": host, "device": "cuda", "card": card, "torch": torch_v, "host_config": "vast-4090",
            "host_role": "rented-gpu",
            "admission": {"format": "admission/1", "idle": True, "gemm_tflops": tflops, "card": card,
                          "host": rec_host or host, "boot_id": "b"}}


def _job_on(arm, ident, *, ablation=None, seed=None):
    per = {t: ["accepted"] * 2 + ["rejected"] * 62 for t in COMP} | {t: ["rejected"] * 64 for t in FLOOR}
    man = {"checkpoint": {"step": None, "epochs_completed": 100, "run_epochs": 100}}
    ident_s = NODE1
    if ident is not None:
        man["identity"] = ident
        ident_s = f"{ident['host']}|cuda|{ident['card']}"
    return S.Job(arm, seed or SEEDS[0], 100, 100, ident_s, SHA, per, ablation=ablation, manifest=man)


JOB_GATE = {**ARM_GATE, "draw_card_unit": "job", "draw_admission_tflops_min": 120.0,
            "draw_hosts": [*GATE["draw_hosts"], "role:rented-gpu"]}


def _rented_campaign(**over):
    jobs = []
    for s in SEEDS:
        jobs.append(_job_on("none", {"host": "node1", "device": "cuda:0", "card": "NVIDIA GeForce RTX 4090",
                                     "torch": "2.10.0+cu128"}, seed=s))
        jobs.append(_job_on("lean_core", over.get("lean_core", _rented_ident(RENTED_A)), seed=s))
        jobs.append(_job_on("top100", _rented_ident(RENTED_B), seed=s))
    jobs.append(_job_on("none", _rented_ident(RENTED_B), ablation="deps_removed"))
    return jobs


def test_rented_cards_admitted_by_role_and_one_card_per_job_read_valid_with_every_pair_stated():
    rows = _rows(_detail(_rented_campaign()), JOB_GATE)
    assert rows["eval.s43f_draw_host"]["verdict"] == "pass", rows["eval.s43f_draw_host"]["measured"]
    pairs = rows["eval.s43f_host_term"]["measured"]["pairs"]
    s0 = SEEDS[0]
    rented = pairs[f"lean_core vs none @ epoch100.seed{s0}"]
    assert rented.startswith("two cards, one class ada-24g") and "torch 2.11.0+cu128 / 2.10.0+cu128" in rented
    assert rented.endswith("(the measured term)")
    # under "job" an ablation is its own side, read against its arm — on another card here
    abl = pairs[f"none+deps_removed vs none @ epoch100.seed{s0}"]
    assert abl.startswith("two cards, one class ada-24g")


def test_a_rented_draw_without_a_passing_admission_record_is_outside():
    for bad in (_rented_ident(RENTED_A, tflops=100.0),                 # below the bar
                _rented_ident(RENTED_A, rec_host="someone-else")):     # a record from another container
        row = _rows(_detail(_rented_campaign(lean_core=bad)), JOB_GATE)["eval.s43f_draw_host"]
        assert row["verdict"] == "fail" and row["measured"]["outside"], bad
    # and a stanza that names no role admits no rented card at all
    no_role = {**JOB_GATE, "draw_hosts": [h for h in GATE["draw_hosts"] if not h.startswith("role:")]}
    assert _rows(_detail(_rented_campaign()), no_role)["eval.s43f_draw_host"]["verdict"] == "fail"


def test_a_same_build_pair_reads_its_build_term_and_a_cross_build_pair_the_class_term():
    """2026-11-01: two 4090s at torch 2.11.0+cu128 drew identically (1,280 of 1,280), so the term is
    keyed by class AND build when both sides share it; node1's torch 2.10 pair keeps the class term."""
    gate = {**JOB_GATE, "host_terms": {"ada-24g": "pass@32 +0.00388 (class)",
                                       "ada-24g|2.11.0+cu128": "ZERO measured (build)"}}
    pairs = _rows(_detail(_rented_campaign()), gate)["eval.s43f_host_term"]["measured"]["pairs"]
    s0 = SEEDS[0]
    assert pairs[f"top100 vs none @ epoch100.seed{s0}"].endswith("(class)")            # 2.11 vs node1's 2.10
    assert pairs[f"none+deps_removed vs none @ epoch100.seed{s0}"].endswith("(class)")  # likewise
    jobs = _rented_campaign()
    same = [j for j in jobs if j.label in ("lean_core", "top100") and j.seed == s0]
    rows = _rows(_detail(jobs), gate)
    # lean_core and top100 are both rentals at 2.11, but each is read against none (node1, 2.10)
    assert all(not v.endswith("(build)") for v in rows["eval.s43f_host_term"]["measured"]["pairs"].values())
    # put the control on a 2.11 rental too, and every rented pair reads the measured build term
    for j in jobs:
        if j.label == "none" and j.ablation is None:
            j.manifest["identity"] = _rented_ident("deadbeef0001")
            j.identity = f"deadbeef0001|cuda|NVIDIA GeForce RTX 4090"
    pairs = _rows(_detail(jobs), gate)["eval.s43f_host_term"]["measured"]["pairs"]
    assert pairs[f"lean_core vs none @ epoch100.seed{s0}"].endswith("ZERO measured (build)")
    assert same
