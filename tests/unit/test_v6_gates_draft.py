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
    assert t["control_tier"] in t["arms_by_tier"] and t["arms_by_tier"][t["control_tier"]] == "a0"
    assert set(t["arms_by_tier"].values()) == set(t["arms"])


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


def test_the_draft_scores_a_synthetic_one_seed_campaign_through_v5e_score(draft, tmp_path):
    """`v5e-score --gates <draft> --stage S50 --population-key mathlib`: the stage rename, the
    single-run rows, the per-slice sha map and the tier-keyed jobs, end to end on a tmp campaign."""
    import json

    from scmd.eval import v5e_population as P
    from scmd.eval.cli import main
    from scmd.lean.v5e_verify import proof_sha

    t = draft[STAGE]["thresholds"]
    names = [f"t{i:03d}" for i in range(40)]
    sha = P.names_sha(names)
    gates = tmp_path / "gates.toml"
    text = DRAFT.read_text(encoding="utf-8")
    text = text.replace('populations_sha = { mathlib = "", p2m = "", ns_euler = "", init = "", std = "" }',
                        f'populations_sha = {{ mathlib = "{sha}", p2m = "", ns_euler = "", init = "", std = "" }}')
    text = text.replace('draw_hosts = ["node1"]', 'draw_hosts = ["h"]')
    gates.write_text(text, encoding="utf-8")
    fx = tmp_path / "pops.json"
    fx.write_text(json.dumps({"format": P.FORMAT_V6, "final": True,
                              "populations": {"mathlib": {"names": names, "names_sha256": sha,
                                                          "const_ids": list(range(40)), "n": 40,
                                                          "view_id": "v" * 64}}}))
    camp = tmp_path / "c"
    verdicts = []
    for arm, tier, solved in (("a0", "pilot40m-v6-a0", 1), ("a4", "pilot40m-v6-a4", 4), ("a8", "pilot40m-v6-a8", 1)):
        d = camp / "draws" / arm / "seed1" / "epoch24"
        d.mkdir(parents=True)
        rows = []
        for tname in names:
            for j in range(40):
                txt = f":= {arm} {tname} {j}"
                rows.append({"target": tname, "draw": j, "text": txt, "proof_sha": proof_sha(txt),
                             "decode_error": None})
                verdicts.append({"target": tname, "proof_sha": proof_sha(txt),
                                 "verdict": "accepted" if j < solved else "rejected"})
        (d / "draws.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
        # every job records the VIEW's arm as `none` (X-074's shape); the tier tells them apart
        (d / "manifest.json").write_text(json.dumps({
            "arm": "none", "seed": 1, "draw_identity": "h|cuda:0|c", "population_sha": sha,
            "run_tier": tier, "checkpoint": {"epochs_completed": 24, "run_epochs": 24}}))
    (camp / "verdicts").mkdir()
    (camp / "verdicts" / "all.jsonl").write_text("".join(json.dumps(v) + "\n" for v in verdicts))
    (camp / "floor" / "mathlib").mkdir(parents=True)
    (camp / "floor" / "mathlib" / "floor.json").write_text(json.dumps(
        {"reachable": names[:4], "battery": [], "n_unverified": 0, "population_sha": sha,
         "population_key": "mathlib"}))
    r9 = tmp_path / "r9.json"
    r9.write_text(json.dumps({"a0": True, "a4": True, "a8": True}))
    rc = main(["v5e-score", "--campaign", str(camp), "--gates", str(gates), "--stage", STAGE,
               "--population", str(fx), "--population-key", "mathlib", "--r9", str(r9),
               "--out", str(tmp_path / "o")])
    rows = {r["key"]: r for r in json.loads((tmp_path / "o" / "measurements.json").read_text())}
    assert rows["eval.s50_population_sha"]["verdict"] == "pass"
    assert rows["eval.s50_runs_complete"]["measured"] == 3
    assert rows["eval.ambient_floor_v5e_mathlib"]["measured"] == pytest.approx(0.1)
    assert rows["eval.s50_single_verdict.a4"]["measured"] == "better"
    assert rows["eval.s50_single_verdict.a8"]["measured"] == "undecided"
    assert rows["eval.s50_single_gain.a4"]["measured"] > t["min_abs_gain"]
    # r4: the test behind the verdict is the Holm-adjusted bootstrap p, and both p rows are emitted
    assert rows["eval.s50_single_p.a4"]["measured"] <= rows["eval.s50_single_p_holm.a4"]["measured"] < 0.05
    assert rows["eval.s50_single_p_holm.a8"]["measured"] == 1.0            # a8 == a0 exactly
    assert "Holm" in rows["eval.s50_single_verdict.a4"]["source"]
    assert "eval.s50_d7" not in rows
    required = set(draft[STAGE]["required_measurements"])
    not_here = {k for k in required if k.startswith("eval.s50_pointer_emission_ratio_epoch16.")
                or k == "eval.s50_pass128"}           # no ptr files; 40 draws < 129
    assert required - not_here <= set(rows), sorted(required - not_here - set(rows))
    per = [json.loads(l) for l in (tmp_path / "o" / "per_target.jsonl").read_text().splitlines()]
    assert set(per[0]) == {"target", "floor", "a0.seed1.e24", "a4.seed1.e24", "a8.seed1.e24"}
    assert rc == 0                                        # every validity row passes on this campaign
