"""The v6 DRAFT gate block (`doc/v6-gates-draft-2026-10-19.toml`), held to the gates file's guards.

It is a draft, unsigned, outside `config/gates.toml` — but a draft whose required rows nothing can
produce, or whose stop clause names no instrument, is a wish (WR-38, WR-79), and finding that out
at signing time is the expensive way. So the two guards `tests/unit/test_harness_report.py` and
`tests/unit/test_gate_key_producers.py` apply to the real file are applied to the draft here, with
the one mechanical difference the draft exists for: the stage-rename rule (`v5e_cli.stage_keys`)
is applied by hand, because the scanner's own copy of it covers `s43*` stages only.
"""
from __future__ import annotations

import re
import tomllib
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
DRAFT = REPO / "doc" / "v6-gates-draft-2026-10-19.toml"
STAGE = "S50"


@pytest.fixture(scope="module")
def draft():
    return tomllib.loads(DRAFT.read_text(encoding="utf-8"))


def test_the_draft_says_it_is_a_draft_and_is_shaped_like_a_stage_block(draft):
    text = DRAFT.read_text(encoding="utf-8")
    assert "DRAFT" in text and "UNSIGNED" in text
    assert "DRAFT" in draft[STAGE]["title"] and "DRAFT" in draft[STAGE]["do_not_proceed_if"]
    b = draft[STAGE]
    assert b["module"] == "runs" and set(b["required_tiers"]) >= {"unit", "cpu"}
    assert all(isinstance(k, str) and "." in k for k in b["required_measurements"])
    # the regex the plan-tree guard parses stage headers with would admit it once moved
    assert re.match(r"^S[0-9]+[b-h]?$", STAGE)


def test_the_thresholds_are_the_decks_and_nothing_else_moved(draft):
    """l1seq primary; 160 draws at e_final; 64 at min-val; min_abs_gain 0.02 + Holm (r4); seeds [1];
    draws >= 33."""
    from scmd.eval.v5e_score import MIN_ABS_GAIN_DECK, MIN_ABS_GAIN_R3

    t = draft[STAGE]["thresholds"]
    assert t["seeds"] == [1]
    assert t["min_abs_gain"] == MIN_ABS_GAIN_DECK == 0.02 != MIN_ABS_GAIN_R3
    assert t["holm"] is True
    assert t["draws_per_target"] == 160 and t["draws_per_target_minval"] == 64
    assert t["draws_min"] == 33 and t["draws_min_pass128"] == 129
    assert t["sampler_syntax"] == "l1" and t["sampler_max_take_per_step"] == 1 and t["sampler_early_exit"]
    assert t["primary_slice"] == "mathlib"
    assert set(t["populations_sha"]) == {"mathlib", "p2m", "ns_euler", "init", "std"}
    # filled from the committed fixture (WP-L, the encode view): every slice's sha is its entry's
    import json as _json
    from scmd.common.paths import repo_root
    fx = _json.loads((repo_root() / t["population_fixture"]).read_text(encoding="utf-8"))
    assert t["populations_sha"] == {k: e["names_sha256"] for k, e in fx["populations"].items()}
    assert t["control_tier"] in t["arms_by_tier"] and t["arms_by_tier"][t["control_tier"]] == "a0"
    assert set(t["arms_by_tier"].values()) == set(t["arms"])
    # WP-H: the bridge (r4 ruling (9)) and the deck's control bounds
    from scmd.eval.v5e_score import BRIDGE_TOLERANCE_DECK
    assert t["bridge_tolerance"] == BRIDGE_TOLERANCE_DECK == 0.02
    assert t["bridge_reference"] == "s43f none e100" and t["bridge_arm"] in t["arms"]
    assert t["bridge_slice"] == t["primary_slice"] == "mathlib"
    assert t["gold_accept_frac_min"] == 0.99 and t["corrupt_accepted_max"] == 0


def test_the_rulings_of_2026_10_20_are_in_the_draft(draft):
    """R8 (A2: measure, then rescale — the rule pre-registered, the ratio a required row with a real
    producer), R10 (the bridge as built: the interval decides nothing) and R11 (controls per view and
    slice: A4's tree view has its own gold control row)."""
    import importlib.util

    b, t = draft[STAGE], draft[STAGE]["thresholds"]
    assert t["a2_clip_norm_rule"] == ("1.0 x median D_base/D_content on an A0 trunk checkpoint, "
                                      "measured before launch")
    assert t["a2_clip_norm_base"] == 1.0 and t["a2_clip_ratio_key"] == "train.a2_clip_ratio_median"
    assert "train.a2_clip_ratio_median" in b["required_measurements"]
    spec = importlib.util.spec_from_file_location("_pnc", REPO / "tools" / "measure" / "pad_norm_content.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.A2_RATIO_KEY == t["a2_clip_ratio_key"]
    row = mod.a2_ratio_row({"median_ratio_d_base_over_d_content": 8.4, "clip_norm": 1.0,
                            "clip_norm_rescaled_by_median_ratio": 8.4, "run": "a0", "step": 235480})
    assert row["key"] == "train.a2_clip_ratio_median" and row["measured"] == 8.4 and row["verdict"] == "report"
    assert mod.a2_ratio_row({"median_ratio_d_base_over_d_content": None})["verdict"] == "fail"
    assert t["bridge_ci_decides"] is False
    assert set(t["control_views"]) == {"text", "tree"} and "tt.gold_control" in t["control_views"]["tree"]
    assert "tt.gold_control" in b["required_measurements"]
    clause = b["do_not_proceed_if"]
    assert "A2 DOES NOT LAUNCH" in clause and "`a2_clip_norm_rule`" in clause
    assert "`bridge_ci_decides`" in clause and "(VIEW, slice)" in clause


def test_every_stop_condition_of_the_draft_names_a_live_instrument(draft):
    test_names: set[str] = set()
    for p in (REPO / "tests").rglob("test_*.py"):
        test_names |= set(re.findall(r"^def (test_\w+)\(", p.read_text(encoding="utf-8"), re.MULTILINE))
    clause = draft[STAGE]["do_not_proceed_if"]
    named = re.findall(r"`([A-Za-z_][A-Za-z0-9_]*)`", clause)
    keys = set(draft[STAGE]["thresholds"])
    live = [n for n in named if n in keys or n in test_names]
    assert live, f"no backticked identifier in the draft's clause resolves: {named}"
    # the four the single-run rule rests on are each named
    assert {"min_abs_gain", "populations_sha", "draws_min", "holm"} <= set(live)
    assert {"bridge_tolerance", "bridge_reference", "gold_accept_frac_min", "corrupt_accepted_max"} <= set(live)


def _producible(key: str, blob: str, templates) -> str:
    """The scanner's three rules (`tools/measure/gate_key_producers.scan`), on one key."""
    if f'"{key}"' in blob:
        return "literal"
    suffix = key.split(".", 1)[1]
    if f'"{suffix}"' in blob:
        return "suffix"
    for rx, t in templates:
        if rx.match(key):
            return f"template {t}"
    return ""


def test_every_required_measurement_of_the_draft_has_a_producer(draft):
    """WR-79's shape, caught before signing: each key, after the stage rename to its [S43f]
    spelling (`v5e_cli.stage_keys` inverted), must clear one of the scanner's three rules."""
    from tools.measure.gate_key_producers import _TEMPLATE, _template_regex

    sources = {p: p.read_text(encoding="utf-8", errors="replace")
               for d in ("scmd", "tools") for p in (REPO / d).rglob("*.py")}
    blob = "\n".join(sources.values())
    templates = [(_template_regex(m.group(1)), m.group(1))
                 for s in sources.values() for m in _TEMPLATE.finditer(s)]
    low = STAGE.lower()
    missing = []
    for key in draft[STAGE]["required_measurements"]:
        k = key
        for fam in ("eval", "train"):
            if k.startswith(f"{fam}.{low}_"):
                k = f"{fam}.s43f_" + k[len(f"{fam}.{low}_"):]
        if not _producible(k, blob, templates):
            missing.append(key)
    assert not missing, f"draft keys nothing under scmd/ or tools/ can emit: {missing}"


L1SEQ = {"class": "ConfidenceSampler", "steps": 512, "temperature": 0.7, "syntax": "l1",
         "max_take_per_step": 1, "early_exit": True}


def _write_job(d, rows, man):
    import json
    d.mkdir(parents=True)
    (d / "draws.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (d / "manifest.json").write_text(json.dumps(man))


def _draft_campaign(tmp_path, *, ref_sampler="l1seq/steps=512/T=0.7", ref_a1_offset=0,
                    with_controls=True, corrupt_accepts=0, sampler_of=None):
    """A synthetic one-seed v6 campaign on the mathlib slice: a0/a1/a4/a8 (40 draws each), an
    ablated a0 job, the slice's gold/corrupt controls, a population fixture whose mathlib entry
    carries `carry_entries`, and a reference per_target.jsonl for the bridge."""
    import json

    from scmd.eval import v5e_population as P
    from scmd.lean.v5e_verify import proof_sha

    tmp_path.mkdir(parents=True, exist_ok=True)
    text = DRAFT.read_text(encoding="utf-8")
    names = [f"t{i:03d}" for i in range(40)]
    sha = P.names_sha(names)
    gates = tmp_path / "gates.toml"
    # the synthetic campaign's own population replaces the draft's (filled from the real fixture)
    text, n_sub = re.subn(r'(?m)^populations_sha = \{.*\}$',
                          f'populations_sha = {{ mathlib = "{sha}", p2m = "", ns_euler = "", init = "", std = "" }}',
                          text)
    assert n_sub == 1
    text = text.replace('draw_hosts = ["node1"]', 'draw_hosts = ["h"]')
    gates.write_text(text, encoding="utf-8")
    # the carried mathlib entry: t000..t029 statement-identical, t030..t039 changed
    carry = [{"key": t, "stmt_identical": i < 30, "decl_uid_matched": i < 25} for i, t in enumerate(names)]
    fx = tmp_path / "pops.json"
    fx.write_text(json.dumps({"format": P.FORMAT_V6, "final": True,
                              "populations": {"mathlib": {"names": names, "names_sha256": sha,
                                                          "const_ids": list(range(40)), "n": 40,
                                                          "view_id": "v" * 64,
                                                          "carry_entries": carry}}}))
    camp = tmp_path / "c"
    verdicts = []
    solved_of = {"a0": 1, "a1": 1, "a4": 4, "a8": 1}
    for arm, solved in solved_of.items():
        for abl in ((None, "deps_removed") if arm == "a0" else (None,)):
            d = camp / "draws" / arm / "seed1" / ("epoch24" if abl is None else "epoch24-deps_removed")
            rows = []
            for tname in names:
                for j in range(40):
                    txt = f":= {arm} {abl} {tname} {j}"
                    rows.append({"target": tname, "draw": j, "text": txt, "proof_sha": proof_sha(txt),
                                 "decode_error": None})
                    ok = j < (0 if abl else solved)
                    verdicts.append({"target": tname, "proof_sha": proof_sha(txt),
                                     "verdict": "accepted" if ok else "rejected"})
            # every job records the VIEW's arm as `none` (X-074's shape); the tier tells them apart
            _write_job(d, rows, {"arm": "none", "seed": 1, "draw_identity": "h|cuda:0|c",
                                 "population_sha": sha, "run_tier": f"pilot40m-v6-{arm}",
                                 "sampler": (sampler_of or {}).get(arm, L1SEQ),
                                 "checkpoint": {"epochs_completed": 24, "run_epochs": 24},
                                 **({"ablation": abl} if abl else {})})
    (camp / "verdicts").mkdir()
    (camp / "verdicts" / "all.jsonl").write_text("".join(json.dumps(v) + "\n" for v in verdicts))
    (camp / "floor" / "mathlib").mkdir(parents=True)
    (camp / "floor" / "mathlib" / "floor.json").write_text(json.dumps(
        {"reachable": names[:4], "battery": [], "n_unverified": 0, "population_sha": sha,
         "population_key": "mathlib"}))
    if with_controls:
        cdir = camp / "controls" / "mathlib"
        for kind in ("gold", "corrupt"):
            rows, vs = [], []
            for tname in names:
                txt = f"{kind} {tname}"
                rows.append({"target": tname, "draw": 0, "text": txt, "proof_sha": proof_sha(txt),
                             "decode_error": None})
                acc = (kind == "gold") or (tname in names[:corrupt_accepts])
                vs.append({"target": tname, "proof_sha": proof_sha(txt),
                           "verdict": "accepted" if acc else "rejected"})
            _write_job(cdir / kind, rows, {"gold": kind, "population_sha": sha})
            (cdir / f"{kind}.verdicts.jsonl").write_text("".join(json.dumps(v) + "\n" for v in vs))
    # the reference (v5e none, as [S43f]'s per_target.jsonl writes it): 40 draws, a1's own
    # solve count + `ref_a1_offset`, its floor t000 only
    ref = tmp_path / "ref_per_target.jsonl"
    ref.write_text("".join(json.dumps({"target": t, "floor": t == "t000",
                                       "none.seed1.e100": [40, solved_of["a1"] + ref_a1_offset],
                                       "lean_core.seed1.e100": [40, 9]}) + "\n" for t in names))
    r9 = tmp_path / "r9.json"
    r9.write_text(json.dumps({"a0": True, "a1": True, "a4": True, "a8": True}))
    argv = ["v5e-score", "--campaign", str(camp), "--gates", str(gates), "--stage", STAGE,
            "--population", str(fx), "--population-key", "mathlib", "--r9", str(r9),
            "--bridge-reference", str(ref), "--bridge-reference-sampler", ref_sampler]
    return argv, names


def _score(argv, out):
    import json

    from scmd.eval.cli import main
    rc = main([*argv, "--out", str(out)])
    rows = {r["key"]: r for r in json.loads((out / "measurements.json").read_text())}
    return rc, rows


def test_the_draft_scores_a_synthetic_one_seed_campaign_through_v5e_score(draft, tmp_path):
    """`v5e-score --gates <draft> --stage S50 --population-key mathlib`: the stage rename, the
    single-run rows, the per-slice sha map, the tier-keyed jobs, the slice's controls, the A1
    bridge and the deps_removed control, end to end on a tmp campaign."""
    import json

    t = draft[STAGE]["thresholds"]
    argv, names = _draft_campaign(tmp_path)
    rc, rows = _score(argv, tmp_path / "o")
    assert rows["eval.s50_population_sha"]["verdict"] == "pass"
    assert rows["eval.s50_runs_complete"]["measured"] == 4
    assert rows["eval.ambient_floor_v5e_mathlib"]["measured"] == pytest.approx(0.1)
    assert rows["eval.s50_single_verdict.a4"]["measured"] == "better"
    assert rows["eval.s50_single_verdict.a8"]["measured"] == "undecided"
    assert rows["eval.s50_single_gain.a4"]["measured"] > t["min_abs_gain"]
    # r4: the test behind the verdict is the Holm-adjusted bootstrap p, and both p rows are emitted
    assert rows["eval.s50_single_p.a4"]["measured"] <= rows["eval.s50_single_p_holm.a4"]["measured"] < 0.05
    assert rows["eval.s50_single_p_holm.a8"]["measured"] == 1.0            # a8 == a0 exactly
    assert "Holm" in rows["eval.s50_single_verdict.a4"]["source"]
    assert "eval.s50_d7" not in rows
    # WP-H: the controls of the mathlib slice
    assert rows["eval.s50_gold_accept_frac.mathlib"]["measured"] == 1.0
    assert rows["eval.s50_corrupt_accepted.mathlib"]["measured"] == 0
    # WP-H: the bridge — identical t000..t029, minus the floors (t000..t003 here, t000 there)
    assert rows["eval.s50_bridge_n"]["measured"] == 26
    assert rows["eval.s50_bridge_gain"]["measured"] == 0.0
    assert rows["eval.s50_bridge_pass"]["measured"] is True and rows["eval.s50_bridge_pass"]["verdict"] == "pass"
    assert rows["eval.s50_bridge_ci_inside"]["measured"] is True
    assert "l1seq/steps=512/T=0.7" in rows["eval.s50_bridge_n"]["source"]
    # WP-H: the deps_removed control on a0 is its own label, never an arm
    assert rows["eval.s50_deps_removed_ratio.a0"]["measured"] == 0.0
    required = set(draft[STAGE]["required_measurements"])
    other_slices = {k for k in required if k.split(".")[-1] in ("p2m", "ns_euler", "init", "std")}
    not_here = {k for k in required if k.startswith("eval.s50_pointer_emission_ratio_epoch16.")
                or k == "eval.s50_pass128"} | other_slices   # no ptr files; 40 draws < 129; one slice run
    # R11's tree control is tt-score's row and R8's ratio pad_norm_content.py's, never v5e-score's
    not_here |= {"tt.gold_control", "train.a2_clip_ratio_median"}
    assert required - not_here <= set(rows), sorted(required - not_here - set(rows))
    per = [json.loads(l) for l in (tmp_path / "o" / "per_target.jsonl").read_text().splitlines()]
    assert set(per[0]) == {"target", "floor", "a0.seed1.e24", "a1.seed1.e24", "a4.seed1.e24",
                           "a8.seed1.e24", "a0+deps_removed.seed1.e24"}
    assert rc == 0                                        # every validity row passes on this campaign


def test_the_bridge_refuses_unlike_samplers_and_a_miss_leaves_every_arm_unread(tmp_path):
    """The bridge compares like with like or not at all: a reference declared under another
    sampler is REFUSED, and a refused or failed bridge leaves every arm UNREAD (r4 ruling (9))."""
    argv, _ = _draft_campaign(tmp_path / "a", ref_sampler="confidence/steps=32/T=0.7")
    rc, rows = _score(argv, tmp_path / "a" / "o")
    assert rows["eval.s50_bridge_pass"]["verdict"] == "fail" and "sampler differs" in rows["eval.s50_bridge_pass"]["source"]
    assert "eval.s50_bridge_gain" not in rows
    assert rows["eval.s50_single_verdict.a4"]["measured"] == "undecided"
    assert "UNREAD" in rows["eval.s50_single_verdict.a4"]["source"] and "bridge" in rows["eval.s50_single_verdict.a4"]["source"]
    assert rc == 1
    # the reference solves 10 more of 40 draws per target: pass@32 differs by far more than 0.02
    argv, _ = _draft_campaign(tmp_path / "b", ref_a1_offset=10)
    rc, rows = _score(argv, tmp_path / "b" / "o")
    assert rows["eval.s50_bridge_gain"]["measured"] < -0.02
    assert rows["eval.s50_bridge_pass"]["measured"] is False and rows["eval.s50_bridge_ci_inside"]["measured"] is False
    assert rows["eval.s50_single_verdict.a4"]["measured"] == "undecided" and rc == 1


def test_a_slice_without_its_controls_or_with_an_accepted_near_miss_is_unread(tmp_path):
    argv, _ = _draft_campaign(tmp_path / "a", with_controls=False)
    rc, rows = _score(argv, tmp_path / "a" / "o")
    assert rows["eval.s50_gold_accept_frac.mathlib"]["measured"] is None
    assert rows["eval.s50_gold_accept_frac.mathlib"]["verdict"] == "fail" and "MISSING" in rows["eval.s50_gold_accept_frac.mathlib"]["source"]
    assert rows["eval.s50_single_verdict.a4"]["measured"] == "undecided" and rc == 1
    argv, _ = _draft_campaign(tmp_path / "b", corrupt_accepts=1)
    rc, rows = _score(argv, tmp_path / "b" / "o")
    assert rows["eval.s50_corrupt_accepted.mathlib"]["measured"] == 1
    assert rows["eval.s50_corrupt_accepted.mathlib"]["verdict"] == "fail"
    assert rows["eval.s50_single_verdict.a4"]["measured"] == "undecided" and rc == 1


def test_an_arm_drawn_under_another_sampler_is_not_read_better(tmp_path):
    """The decision pairs a4 with a0 draw for draw. a4 drawn under [S43f]'s parallel sampler
    (confidence, 32 steps) against the stanza's l1seq pins was paired anyway and read `better`
    (WP-M V12-06): the protocol row now fails and every arm is UNREAD. The l1seq campaign passes
    it (`eval.s50_sampler`, one signature, every pin matched)."""
    parallel = {"class": "ConfidenceSampler", "steps": 32, "temperature": 0.7}
    argv, _ = _draft_campaign(tmp_path / "b", sampler_of={"a4": parallel})
    rc, rows = _score(argv, tmp_path / "b" / "o")
    assert rows["eval.s50_single_verdict.a4"]["measured"] == "undecided", rows["eval.s50_single_verdict.a4"]
    assert "UNREAD" in rows["eval.s50_single_verdict.a4"]["source"]
    assert "sampler" in rows["eval.s50_single_verdict.a4"]["source"] and rc == 1
    assert rows["eval.s50_sampler"]["verdict"] == "fail"
    assert "a4.seed1: syntax 'off', the stanza pins 'l1'" in rows["eval.s50_sampler"]["source"]
    argv, _ = _draft_campaign(tmp_path / "a")
    rc, rows = _score(argv, tmp_path / "a" / "o")
    assert rows["eval.s50_sampler"]["verdict"] == "pass" and rc == 0
    assert rows["eval.s50_sampler"]["measured"] == "l1seq/steps=512/T=0.7"
