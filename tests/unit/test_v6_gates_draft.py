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


#: how the draft marks a key that names no real run tier yet (a4's, until configs/pilot40m-v6-tree.toml)
PLACEHOLDER = "PLACEHOLDER"


def _config_tiers() -> dict[str, str]:
    """`run.tier` -> the config file that sets it, over every `configs/*.toml` (each file's own
    `[run]` table; an included file's tier is that file's)."""
    out: dict[str, str] = {}
    for p in sorted((REPO / "configs").glob("*.toml")):
        tier = (tomllib.loads(p.read_text(encoding="utf-8")).get("run") or {}).get("tier")
        if tier:
            out[str(tier)] = p.name
    return out


def test_arms_by_tier_keys_are_real_tiers(draft):
    """WP-O (2026-10-24): every key of the draft's `arms_by_tier` that is not an explicit placeholder
    is the `run.tier` some `configs/*.toml` sets — the tier `v5e-draw` writes into a job's manifest
    and `label_jobs` keys it by — and `control_tier` is one of those keys. The draft's first keys
    (`pilot40m-v6-a0`, `-a8`) named no config, so A0's real jobs (`pilot40m-v6-none`) would have been
    REFUSED at scoring (the Lean model's `a0_handoff_refused`) and A8's (`pilot40m-v6-curriculum`)
    too. a4's key stays a PLACEHOLDER until its tree config exists, and says so."""
    t = draft[STAGE]["thresholds"]
    tiers = _config_tiers()
    abt = {str(k): str(v) for k, v in t["arms_by_tier"].items()}
    real = {k: v for k, v in abt.items() if PLACEHOLDER not in k}
    placeholders = {k: v for k, v in abt.items() if PLACEHOLDER in k}
    missing = sorted(k for k in real if k not in tiers)
    assert not missing, f"arms_by_tier keys no configs/*.toml run.tier sets: {missing}"
    assert t["control_tier"] in abt and PLACEHOLDER not in t["control_tier"]
    assert abt[t["control_tier"]] == "a0"
    # the real arms, each its own config (the deck's A0/A1/A8, and A4 since WP-P3 committed
    # configs/pilot40m-v6-tree.toml)
    assert {real[k]: tiers[k] for k in real} == {"a0": "pilot40m-v6-none.toml", "a1": "pilot40m-v6-a1.toml",
                                                 "a8": "pilot40m-v6-curriculum.toml",
                                                 "a4": "pilot40m-v6-tree.toml"}
    # a4: a placeholder, explicitly, and only while no v6 tree config exists
    assert set(placeholders.values()) <= {"a4"}
    tree_cfg = [n for n in tiers.values() if n.startswith("pilot40m-v6-tree")]
    assert bool(placeholders) == (not tree_cfg), (
        "a v6 tree config exists: replace the a4 PLACEHOLDER key with its run.tier" if tree_cfg else
        "a4 has no v6 tree config, so its key must be the explicit PLACEHOLDER")
    assert "a4" in t["tree_arms"] and set(t["tree_arms"]) <= set(t["arms"])


def test_the_draft_states_the_accept_rule_change_and_flags_min_abs_gain():
    """Ruling #20 (2026-10-24) changed the verifier's accept rule (the citation check:
    `refused_citation` is a failure); an unsigned draft must say so before it is signed. And the
    `min_abs_gain` disagreement with the implementation document is FLAGGED, not chosen."""
    text = DRAFT.read_text(encoding="utf-8")
    assert "refused_citation" in text and "THE ACCEPT RULE CHANGED" in text and "a FAILURE, never a pass" in text
    assert "FLAGGED, NOT CHOSEN: `min_abs_gain`" in text and "0.012" in text
    impl = (REPO / "doc" / "v6-gen1-implementation-2026-10-19.md").read_text(encoding="utf-8")
    assert "`min_abs_gain = 0.012`" in impl and "`min_abs_gain = 0.02`" in impl, (
        "the implementation doc no longer disagrees with itself: drop the flag from the draft header")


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
#: a4 is a TREE arm (the draft's `tree_arms`): drawn by the TreeSampler under the draft's
#: `tree_sampler_policy` (R22 / V13-02), never under the flat l1seq pins.
TREE_SEQ = {"class": "TreeSampler", "policy": "sequential", "temperature": 0.7}



def _write_job(d, rows, man):
    import json
    d.mkdir(parents=True)
    (d / "draws.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (d / "manifest.json").write_text(json.dumps(man))


def _tier_of(arm: str) -> str:
    """The run tier a job of `arm` records: the draft's own `arms_by_tier`, inverted."""
    t = tomllib.loads(DRAFT.read_text(encoding="utf-8"))[STAGE]["thresholds"]["arms_by_tier"]
    return {v: k for k, v in t.items()}[arm]


def _tree_control(names, *, accepted=None, **kw):
    """tools/measure/tree_gold_control.py's control.json for the mathlib slice (the fields read)."""
    n = len(names)
    acc = n if accepted is None else accepted
    return {"n_targets": n, "accepted": acc, "accepted_rate": round(acc / n, 6), "pass": acc / n >= 0.99,
            "tree_print_failed": 0, "tree_print_failed_rate": 0.0, "refuse_tree_comparisons": False,
            "no_gold_tree": 0, "render_error": 0, "printed": n, "source": "sidecar",
            "population_key": "mathlib", "view_id": "v" * 64, "limit": None, "citations": "on", **kw}


def _tree_corrupt_control(names, *, accepted=0, **kw):
    """`tree_gold_control.py --corrupt 2`'s control.json for the mathlib slice (WP-P3; the fields read):
    two near misses per target, none accepted, every one answered."""
    return {"kind": "corrupt", "corrupt_k": 2, "n_targets": len(names), "n_near_misses": 2 * len(names),
            "n_excluded_no_pointer": 0, "unanswered": 0, "accepted": accepted, "source": "sidecar",
            "population_key": "mathlib", "view_id": "v" * 64, "limit": None, "citations": "on", **kw}


def _verdict_meta(path, rule):
    """`<verdicts>.meta.json` recording the accept rule (`v5e-verify`'s `citations`); None: no meta."""
    import json
    if rule is not None:
        Path(str(path) + ".meta.json").write_text(json.dumps({"citations": rule}))


def _draft_campaign(tmp_path, *, ref_sampler="l1seq/steps=512/T=0.7", ref_a1_offset=0,
                    with_controls=True, corrupt_accepts=0, sampler_of=None,
                    tree_control="default", solved=None, rule="on", draws_base=True,
                    tree_corrupt="default"):
    """A synthetic one-seed v6 campaign on the mathlib slice: a0/a1/a4/a8 (40 draws each), an
    ablated a0 job, the slice's gold/corrupt controls, a4's TREE gold control
    (`controls/mathlib/tree_gold/control.json`, R11; None = absent, a dict = that doc), a
    population fixture whose mathlib entry carries `carry_entries`, and a reference
    per_target.jsonl for the bridge. Every job records its arm's REAL tier (`_tier_of`).

    `rule` is the accept rule every verdict file's meta records (S50 #20: "on", "off", or None for
    no meta). Under "on" every draw record and verdict line carries a BASE digest (one per job), and
    the ablated a0 job (`deps_removed`: another slot set, so another BASE) draws the SAME texts as
    a0's headline — answered `refused_citation` under its BASE where a0's is `accepted`, so the
    scorer must look verdicts up base-aware (`draws_base=False` strips the digests from the draw
    records: a two-part lookup, which two BASEs answering differently must refuse)."""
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
    solved_of = {"a0": 1, "a1": 1, "a4": 4, "a8": 1, **(solved or {})}
    for arm, solved in solved_of.items():
        for abl in ((None, "deps_removed") if arm == "a0" else (None,)):
            d = camp / "draws" / arm / "seed1" / ("epoch24" if abl is None else "epoch24-deps_removed")
            rows = []
            bdg = (f"{arm}-{abl}".ljust(16, "0")[:16]) if rule == "on" else None
            for tname in names:
                for j in range(40):
                    shared = rule == "on" and abl == "deps_removed"
                    txt = f":= {arm} {None if shared else abl} {tname} {j}"
                    rows.append({"target": tname, "draw": j, "text": txt, "proof_sha": proof_sha(txt),
                                 "decode_error": None,
                                 **({"base": bdg} if bdg is not None and draws_base else {})})
                    ok = j < (0 if abl else solved)
                    v = ("accepted" if ok else "refused_citation" if (shared and j < solved) else "rejected")
                    verdicts.append({"target": tname, "proof_sha": proof_sha(txt), "verdict": v,
                                     **({"base": bdg} if bdg is not None else {})})
            # every job records the VIEW's arm as `none` (X-074's shape); the tier tells them apart
            _write_job(d, rows, {"arm": "none", "seed": 1, "draw_identity": "h|cuda:0|c",
                                 "population_sha": sha, "run_tier": _tier_of(arm),
                                 "sampler": (sampler_of or {}).get(arm, TREE_SEQ if arm == "a4" else L1SEQ),
                                 "checkpoint": {"epochs_completed": 24, "run_epochs": 24},
                                 # a tree job is scored only through its printed text layer
                                 **({"printed_by": {"tool": "v5e-print-trees (synthetic)"}}
                                    if (sampler_of or {}).get(arm, TREE_SEQ if arm == "a4" else L1SEQ)
                                    .get("class") == "TreeSampler" else {}),
                                 **({"ablation": abl} if abl else {})})
    (camp / "verdicts").mkdir()
    (camp / "verdicts" / "all.jsonl").write_text("".join(json.dumps(v) + "\n" for v in verdicts))
    _verdict_meta(camp / "verdicts" / "all.jsonl", rule)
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
                cb = {"base": "c" * 16} if rule == "on" else {}
                rows[-1].update(cb)
                vs.append({"target": tname, "proof_sha": proof_sha(txt),
                           "verdict": "accepted" if acc else "rejected", **cb})
            _write_job(cdir / kind, rows, {"gold": kind, "population_sha": sha})
            (cdir / f"{kind}.verdicts.jsonl").write_text("".join(json.dumps(v) + "\n" for v in vs))
            _verdict_meta(cdir / f"{kind}.verdicts.jsonl", rule)
    if tree_control is not None:
        tdir = camp / "controls" / "mathlib" / "tree_gold"
        tdir.mkdir(parents=True)
        doc = (_tree_control(names, names_sha256=sha, citations=rule) if tree_control == "default"
               else tree_control)
        (tdir / "control.json").write_text(json.dumps(doc))
    if tree_corrupt is not None:
        # WP-P3: R11's other half, the tree view's corrupt control (None = absent, a dict = that doc)
        tdir = camp / "controls" / "mathlib" / "tree_corrupt"
        tdir.mkdir(parents=True)
        doc = (_tree_corrupt_control(names, names_sha256=sha, citations=rule) if tree_corrupt == "default"
               else tree_corrupt)
        (tdir / "control.json").write_text(json.dumps(doc))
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
    # S50 round 8: the reference (a pre-S50 per_target.jsonl) was scored without the citation check
    # and the arm with it — the row records the mix and says so; it decides nothing
    rr = rows["eval.s50_bridge_reference_rule"]
    assert rr["measured"]["arm"] == "on" and rr["measured"]["reference"].startswith("off ")
    assert rr["measured"]["mixed"] is True and "MIXES ACCEPT RULES" in rr["source"]
    assert rr["tol"] == "report-only" and rr["verdict"] == "pass"
    # WP-H: the deps_removed control on a0 is its own label, never an arm
    assert rows["eval.s50_deps_removed_ratio.a0"]["measured"] == 0.0
    # WP-O, R11 (#33): a4's tree gold control on this slice is read and passes
    assert rows["eval.s50_tree_gold_accept_frac.mathlib"]["measured"] == 1.0
    assert rows["eval.s50_tree_gold_accept_frac.mathlib"]["verdict"] == "pass"
    # WP-P3, R11's other half: and its tree corrupt control (no near miss accepted, all answered)
    assert rows["eval.s50_tree_corrupt_accepted.mathlib"]["measured"] == 0
    assert rows["eval.s50_tree_corrupt_accepted.mathlib"]["verdict"] == "pass"
    # WP-O, #23: every input hashed; no sidecar was written, so none is verified and none fails
    prov = rows["eval.s50_input_sha256"]
    assert prov["verdict"] == "pass" and prov["measured"]["absent"] == prov["measured"]["n_files"] > 0
    assert any(p.startswith("verdicts/") for p in prov["measured"]["files"])
    assert any(p.endswith("draws.jsonl") for p in prov["measured"]["files"])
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
    """The decision pairs a8 with a0 draw for draw. a8 drawn under [S43f]'s parallel sampler
    (confidence, 32 steps) against the stanza's l1seq pins was paired anyway and read `better`
    (WP-M V12-06): the protocol row now fails and every arm is UNREAD. The l1seq campaign passes
    it (`eval.s50_sampler`, one signature, every pin matched; a4, the tree arm, is held to the
    TreeSampler pins instead)."""
    parallel = {"class": "ConfidenceSampler", "steps": 32, "temperature": 0.7}
    argv, _ = _draft_campaign(tmp_path / "b", sampler_of={"a8": parallel})
    rc, rows = _score(argv, tmp_path / "b" / "o")
    assert rows["eval.s50_single_verdict.a8"]["measured"] == "undecided", rows["eval.s50_single_verdict.a8"]
    assert "UNREAD" in rows["eval.s50_single_verdict.a8"]["source"]
    assert "sampler" in rows["eval.s50_single_verdict.a8"]["source"] and rc == 1
    assert rows["eval.s50_sampler"]["verdict"] == "fail"
    assert "a8.seed1: syntax 'off', the stanza pins 'l1'" in rows["eval.s50_sampler"]["source"]
    argv, _ = _draft_campaign(tmp_path / "a")
    rc, rows = _score(argv, tmp_path / "a" / "o")
    assert rows["eval.s50_sampler"]["verdict"] == "pass" and rc == 0
    assert rows["eval.s50_sampler"]["measured"] == "l1seq/steps=512/T=0.7"


def test_a4_without_its_tree_gold_control_is_unread_and_the_text_arms_are_not(tmp_path):
    """R11 (#33), as the scorer enforces it: A4 cannot be decided with a failing or absent TREE gold
    control, whatever the text controls say — and the text arms are read as before. a8 is made a
    winner here so 'the other arms are untouched' has a verdict to keep."""
    win = {"a8": 4}
    argv, names = _draft_campaign(tmp_path / "ok", solved=win)
    rc, rows = _score(argv, tmp_path / "ok" / "o")
    assert rows["eval.s50_single_verdict.a4"]["measured"] == "better"
    assert rows["eval.s50_single_verdict.a8"]["measured"] == "better" and rc == 0
    cases = {"absent": None,
             "below": _tree_control(names, accepted=38),
             "foreign": _tree_control(names, population_key="p2m"),
             "raw": _tree_control(names, source="raw"),
             "sample": _tree_control(names[:20], limit=20),
             "print_refusal": _tree_control(names, refuse_tree_comparisons=True,
                                            tree_print_failed_rate=0.05)}
    for why, doc in cases.items():
        d = tmp_path / why
        argv, _ = _draft_campaign(d, tree_control=doc, solved=win)
        rc, rows = _score(argv, d / "o")
        tr = rows["eval.s50_tree_gold_accept_frac.mathlib"]
        assert tr["verdict"] == "fail", why
        v4 = rows["eval.s50_single_verdict.a4"]
        assert v4["measured"] == "undecided" and "tree_control.mathlib" in v4["source"], why
        assert rows["eval.s50_single_verdict.a8"]["measured"] == "better", why
        assert rows["eval.s50_gold_accept_frac.mathlib"]["verdict"] == "pass", why
        assert rc == 1, why
    assert "MISSING" in _score(_draft_campaign(tmp_path / "m2", tree_control=None)[0],
                               tmp_path / "m2" / "o")[1]["eval.s50_tree_gold_accept_frac.mathlib"]["source"]


def test_a4_without_a_passing_tree_corrupt_control_is_unread_and_the_text_arms_are_not(tmp_path):
    """R11's other half (WP-P3), as the scorer enforces it: A4 cannot be decided on a slice whose TREE
    corrupt control is absent, accepted a near miss, left one unanswered, scored none, is the gold
    control in the corrupt one's place, or is foreign — whatever the text controls and the tree gold
    control say — and the text arms are read as before."""
    win = {"a8": 4}
    names = [f"t{i:03d}" for i in range(40)]
    cases = {"absent": None,
             "accepted": _tree_corrupt_control(names, accepted=1),
             "unanswered": _tree_corrupt_control(names, unanswered=3),
             "all_excluded": _tree_corrupt_control(names, n_near_misses=0, n_excluded_no_pointer=40),
             "gold_in_its_place": _tree_corrupt_control(names, kind="gold"),
             "foreign": _tree_corrupt_control(names, population_key="p2m"),
             "sample": _tree_corrupt_control(names[:20], limit=20)}
    for why, doc in cases.items():
        d = tmp_path / why
        argv, _ = _draft_campaign(d, tree_corrupt=doc, solved=win)
        rc, rows = _score(argv, d / "o")
        tr = rows["eval.s50_tree_corrupt_accepted.mathlib"]
        assert tr["verdict"] == "fail", why
        v4 = rows["eval.s50_single_verdict.a4"]
        assert v4["measured"] == "undecided" and "tree_corrupt.mathlib" in v4["source"], why
        assert rows["eval.s50_single_verdict.a8"]["measured"] == "better", why
        assert rows["eval.s50_tree_gold_accept_frac.mathlib"]["verdict"] == "pass", why
        assert rc == 1, why
    assert "MISSING" in _score(_draft_campaign(tmp_path / "m2", tree_corrupt=None)[0],
                               tmp_path / "m2" / "o")[1]["eval.s50_tree_corrupt_accepted.mathlib"]["source"]


def test_a_draw_or_verdict_file_that_disagrees_with_its_sha256_sidecar_leaves_every_arm_unread(tmp_path):
    """#23: a write-time `<file>.sha256` sidecar beside a draw or verdict file is checked; a match is
    recorded as verified in measurements.json, a mismatch (the file changed after its writer hashed
    it) fails validity and every arm is UNREAD."""
    import hashlib

    argv, _ = _draft_campaign(tmp_path / "a")
    camp = tmp_path / "a" / "c"
    vf = camp / "verdicts" / "all.jsonl"
    df = camp / "draws" / "a4" / "seed1" / "epoch24" / "draws.jsonl"
    for f in (vf, df):
        Path(str(f) + ".sha256").write_text(hashlib.sha256(f.read_bytes()).hexdigest() + f"  {f.name}\n")
    rc, rows = _score(argv, tmp_path / "a" / "o")
    prov = rows["eval.s50_input_sha256"]
    assert prov["verdict"] == "pass" and prov["measured"]["verified"] == 2 and rc == 0
    assert prov["measured"]["files"]["verdicts/all.jsonl"]["sidecar"] == "verified"
    assert prov["measured"]["files"]["verdicts/all.jsonl"]["sha256"] == hashlib.sha256(vf.read_bytes()).hexdigest()
    # the draws file's sidecar records another digest: the file is not the one its writer hashed
    Path(str(df) + ".sha256").write_text("0" * 64 + "\n")
    rc, rows = _score(argv, tmp_path / "a" / "o2")
    prov = rows["eval.s50_input_sha256"]
    assert prov["verdict"] == "fail" and prov["measured"]["mismatch"] == 1
    assert rows["eval.s50_single_verdict.a4"]["measured"] == "undecided"
    assert "input_sha256" in rows["eval.s50_single_verdict.a4"]["source"] and rc == 1


def test_s50_refuses_verdicts_not_produced_under_the_citation_check(tmp_path):
    """Round-7 review, finding 2: the draft pre-registers `verify_citations = "on"`, so a campaign
    whose verdict files were written under the old accept rule — meta `citations = "off"`, no meta
    at all (a pre-S50 file), or an `on` meta beside a line with no BASE digest — is REFUSED:
    `eval.s50_accept_rule` fails, every arm is UNREAD, the rows are still written, and v5e-score
    exits 1 with a SystemExit naming the files."""
    import json

    from scmd.eval.cli import main

    t = tomllib.loads(DRAFT.read_text(encoding="utf-8"))[STAGE]["thresholds"]
    assert t["verify_citations"] == "on"
    for why in ("off", None, "unbased"):
        d = tmp_path / str(why)
        argv, _ = _draft_campaign(d, rule="off" if why == "off" else (None if why is None else "on"))
        if why == "unbased":
            vf = d / "c" / "verdicts" / "all.jsonl"
            lines = vf.read_text().splitlines()
            o = json.loads(lines[-1])
            o.pop("base")
            vf.write_text("\n".join(lines[:-1] + [json.dumps(o)]) + "\n")
        out = d / "o"
        with pytest.raises(SystemExit, match="verify_citations") as ei:
            main([*argv, "--out", str(out)])
        assert "not all produced" in str(ei.value), why
        rows = {r["key"]: r for r in json.loads((out / "measurements.json").read_text())}
        ar = rows["eval.s50_accept_rule"]
        assert ar["verdict"] == "fail" and "REFUSED" in ar["source"], why
        assert rows["eval.s50_single_verdict.a4"]["measured"] == "undecided", why
        assert "accept_rule" in rows["eval.s50_single_verdict.a4"]["source"], why
    # the default (rule "on", every line based) reads: the row passes and names every file it read
    argv, _ = _draft_campaign(tmp_path / "on")
    rc, rows = _score(argv, tmp_path / "on" / "o")
    ar = rows["eval.s50_accept_rule"]
    assert ar["verdict"] == "pass" and ar["measured"]["by_rule"] == {"on": 3} and rc == 0
    assert {f["role"] for f in ar["measured"]["files"].values()} == {"verdicts", "control:gold", "control:corrupt"}


def test_s50_looks_each_draw_up_under_its_own_base(tmp_path):
    """Round-7 review, finding 3: a0's headline and its `deps_removed` job draw the SAME texts under
    two BASEs, answered `accepted` and `refused_citation` (the synthetic campaign). The scorer reads
    each record's own `base` (`v5e_score.verdict_of` -> `VerdictMap.lookup`), so a0 keeps its solves
    and the ablated job scores 0. Strip the digests from the DRAW records and the lookup can only be
    two-part, which two BASEs answering differently must refuse — as a SystemExit, not a traceback."""
    from scmd.eval.cli import main

    argv, _ = _draft_campaign(tmp_path / "a")
    rc, rows = _score(argv, tmp_path / "a" / "o")
    assert rows["eval.s50_deps_removed_ratio.a0"]["measured"] == 0.0
    assert rows["eval.s50_single_verdict.a4"]["measured"] == "better" and rc == 0
    argv, _ = _draft_campaign(tmp_path / "b", draws_base=False)
    with pytest.raises(SystemExit, match="two BASEs") as ei:
        main([*argv, "--out", str(tmp_path / "b" / "o")])
    assert str(ei.value).startswith("v5e-score:")


def test_a_verdict_file_whose_bytes_moved_is_a_refusal_not_a_traceback(tmp_path):
    """`read_verdicts` refuses a verdict file whose write-time sidecar disagrees (VerifyError);
    `v5e-score` turns it into a SystemExit carrying the message (round-7 review, finding 3)."""
    from scmd.common.sidecar import write_sha256_sidecar
    from scmd.eval.cli import main

    argv, _ = _draft_campaign(tmp_path)
    vf = tmp_path / "c" / "verdicts" / "all.jsonl"
    write_sha256_sidecar(vf)
    vf.write_text(vf.read_text() + "\n")
    with pytest.raises(SystemExit, match="v5e-score: .*its writer recorded"):
        main([*argv, "--out", str(tmp_path / "o")])


def test_the_tree_control_must_run_under_the_stanzas_rule_and_population(tmp_path):
    """R11 under S50 #20 (round-7 review, findings 1 and 7): a tree control verified with the old
    rule (`citations` off or absent) is refused; so is one whose `names_sha256` is another
    population's; one that records no `names_sha256` is read, and its row SAYS the population
    identity was checked by key and size only."""
    import json

    from scmd.eval import v5e_population as P

    names = [f"t{i:03d}" for i in range(40)]
    sha = P.names_sha(names)
    cases = {"off": _tree_control(names, names_sha256=sha, citations="off"),
             "absent": {k: v for k, v in _tree_control(names, names_sha256=sha).items() if k != "citations"},
             "foreign_pop": _tree_control(names, names_sha256="f" * 64)}
    for why, doc in cases.items():
        d = tmp_path / why
        argv, _ = _draft_campaign(d, tree_control=doc)
        rc, rows = _score(argv, d / "o")
        tr = rows["eval.s50_tree_gold_accept_frac.mathlib"]
        assert tr["verdict"] == "fail" and "REFUSED" in tr["source"], why
        assert rows["eval.s50_single_verdict.a4"]["measured"] == "undecided" and rc == 1, why
    assert "verify_citations" in _score(_draft_campaign(tmp_path / "x", tree_control=cases["off"])[0],
                                        tmp_path / "x" / "o")[1]["eval.s50_tree_gold_accept_frac.mathlib"]["source"]
    d = tmp_path / "nosha"
    argv, _ = _draft_campaign(d, tree_control=_tree_control(names))
    rc, rows = _score(argv, d / "o")
    tr = rows["eval.s50_tree_gold_accept_frac.mathlib"]
    assert tr["verdict"] == "pass" and "NOT checked: names_sha256" in tr["source"] and rc == 0
    d = tmp_path / "full"
    rc, rows = _score(_draft_campaign(d)[0], d / "o")
    assert "NOT checked" not in rows["eval.s50_tree_gold_accept_frac.mathlib"]["source"]
