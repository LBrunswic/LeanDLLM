"""The v6 DRAFT gate block (`doc/v6-gates-draft-2026-10-19.toml`), held to the gates file's guards.

It is a draft, unsigned, outside `config/gates.toml` — but a draft whose required rows nothing can
produce, or whose stop clause names no instrument, is a wish (WR-38, WR-79), and finding that out
at signing time is the expensive way. So the two guards `tests/unit/test_harness_report.py` and
`tests/unit/test_gate_key_producers.py` apply to the real file are applied to the draft here, with
the one mechanical difference the draft exists for: the stage-rename rule (`v5e_cli.stage_keys`)
is applied by hand, because the scanner's own copy of it covers `s43*` stages only.

TWO STANZAS (R19, 2026-10-25): `[S50]` is the 1x read (each arm's cooldown branch at epoch E1) and
`[S50b]` the 3x read (the trunk at E3); they are held identical except `title`, `epochs`,
`checkpoint_epochs` and the row prefix, and every guard below runs on both.
"""
from __future__ import annotations

import functools
import re
import tomllib
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
DRAFT = REPO / "doc" / "v6-gates-draft-2026-10-19.toml"
STAGE = "S50"
#: R19: the 1x read and the 3x read, one stanza each
STAGES = ("S50", "S50b")
#: the only keys the two stanzas may differ in (besides the row prefix of `required_measurements`)
READ_KEYS = {"title", "thresholds.epochs", "thresholds.checkpoint_epochs"}
#: perf/draw-speed (Leo's ruling 2026-11-02): the sampler pins only the 3x read declares
SPEED_KEYS = {"thresholds.draw_precision", "thresholds.sampler_abort_after_step"}


def _arm_schedule(arm: str):
    """R19's schedule of `arm`'s own config (its tier's file, or A0's base for a PENDING tier, as
    `_checkpoint_record_json` builds the record): `epoch_schedule` over that config's `data.n_examples`."""
    from scmd.train.loop import epoch_schedule
    from scmd.train.run import RunSpec

    tiers = _config_tiers()
    name = tiers.get(_tier_of(arm), "pilot40m-v6.toml")
    spec = RunSpec.load(REPO / "configs" / name, ["seed=1"])
    return epoch_schedule(spec.n_examples, spec.micro_batch * spec.accum_steps)


def _a0_schedule():
    """R19's schedule of A0's base config (`configs/pilot40m-v6.toml`): `epoch_schedule` over its OWN
    `data.n_examples` at its micro x accum, so a re-pin of the view moves every step read here with
    the config instead of leaving a literal behind (WP-P7)."""
    from scmd.train.loop import epoch_schedule
    from scmd.train.run import RunSpec

    a0 = RunSpec.load(REPO / "configs" / "pilot40m-v6.toml", ["seed=1"])
    return epoch_schedule(a0.n_examples, a0.micro_batch * a0.accum_steps)


@pytest.fixture(scope="module")
def draft():
    return tomllib.loads(DRAFT.read_text(encoding="utf-8"))


@pytest.mark.parametrize("stage", STAGES)
def test_the_draft_says_it_is_a_draft_and_is_shaped_like_a_stage_block(draft, stage):
    text = DRAFT.read_text(encoding="utf-8")
    assert "DRAFT" in text and "UNSIGNED" in text
    assert "DRAFT" in draft[stage]["title"] and "DRAFT" in draft[stage]["do_not_proceed_if"]
    b = draft[stage]
    assert b["module"] == "runs" and set(b["required_tiers"]) >= {"unit", "cpu"}
    assert all(isinstance(k, str) and "." in k for k in b["required_measurements"])
    # the regex the plan-tree guard parses stage headers with would admit it once moved
    assert re.match(r"^S[0-9]+[b-h]?$", stage)
    # every stage-prefixed row is THIS stanza's (`v5e_cli.stage_keys` renames `eval.s43f_` to it)
    low = stage.lower()
    other = [k for k in b["required_measurements"]
             if re.match(r"^(eval|train)\.s[0-9]+[a-z]?_", k) and not k.split(".", 1)[1].startswith(f"{low}_")]
    assert not other, f"[{stage}] requires another stage's rows: {other}"


def _flat(d, pre=""):
    out = {}
    for k, v in d.items():
        if isinstance(v, dict):
            out.update(_flat(v, f"{pre}{k}."))
        else:
            out[f"{pre}{k}"] = v
    return out


def test_the_3x_stanza_is_the_1x_stanza_but_for_the_read(draft):
    """R19: [S50b] (the 3x read) is [S50] (the 1x read) with `title`, `epochs`,
    `checkpoint_epochs` and the row prefix moved, and nothing else — so a threshold, an arm, a pin or
    a clause edited in one cannot silently stay behind in the other. The prefix moves through the
    scorer's OWN rename (`v5e_cli.stage_keys`), which takes `S50b` as it takes `S43g`."""
    from scmd.eval.v5e_cli import stage_keys

    a, b = draft["S50"], draft["S50b"]
    fa, fb = _flat(a), _flat(b)
    moved = sorted(k for k in set(fa) | set(fb) if fa.get(k) != fb.get(k))
    assert set(moved) == READ_KEYS | {"required_measurements"} | SPEED_KEYS, moved
    # perf/draw-speed (Leo's ruling 2026-11-02): the 3x read is drawn bf16 and capped at 256; the
    # 1x read, in flight, declares neither pin
    assert (fb["thresholds.draw_precision"], fb["thresholds.sampler_abort_after_step"]) == ("bf16", 256)
    assert not SPEED_KEYS & set(fa)
    # the required rows: [S50]'s, each renamed exactly as `v5e-score --stage S50b` renames its rows
    as_s43f = [{"key": re.sub(r"^(eval|train)\.s50_", r"\1.s43f_", k)} for k in a["required_measurements"]]
    assert [m["key"] for m in stage_keys(as_s43f, "S50b")] == b["required_measurements"]
    assert [m["key"] for m in stage_keys(as_s43f, "S50")] == a["required_measurements"]
    assert a["do_not_proceed_if"] == b["do_not_proceed_if"]
    assert "1x" in a["title"] and "3x" in b["title"]


def test_the_reads_are_the_configs_epoch_schedule(draft):
    """The stanzas' `epochs` are R19's reads on the view the configs pin: [S50] = E1 (the 1x branch's
    last epoch), [S50b] = E3 (the trunk's), `epoch_schedule(A0's n_examples, micro x accum)` — so the
    v6b re-pin of `n_examples` turns this red until the draft moves with the configs. 16 is the stop
    clause's checkpoint, and both reads list it."""
    from scmd.train.loop import epoch_schedule
    from scmd.train.run import RunSpec

    a0 = RunSpec.load(REPO / "configs" / "pilot40m-v6-none.toml", ["seed=1"])
    s = epoch_schedule(a0.n_examples, a0.micro_batch * a0.accum_steps)
    t1, t3 = draft["S50"]["thresholds"], draft["S50b"]["thresholds"]
    assert (t1["epochs"], t3["epochs"]) == (s.e1, s.e3) == (a0.epochs // 3, a0.epochs)
    assert t1["checkpoint_epochs"] == [16, s.e1] and t3["checkpoint_epochs"] == [16, s.e1, s.e3]
    assert "epochs_fallback" not in t1 and "epochs_fallback" not in t3


@pytest.mark.parametrize("stage", STAGES)
def test_the_thresholds_are_the_decks_and_nothing_else_moved(draft, stage):
    """l1seq primary; 160 draws at e_final; 64 at min-val; min_abs_gain 0.02 + Holm (r4); seeds [1];
    draws >= 33; l1seq's step budget = Ly (R22 / V10-02 A)."""
    from scmd.eval.v5e_score import MIN_ABS_GAIN_DECK, MIN_ABS_GAIN_R3
    from scmd.model.scmd import TIERS

    t = draft[stage]["thresholds"]
    assert t["seeds"] == [1]
    assert t["min_abs_gain"] == MIN_ABS_GAIN_DECK == 0.02 != MIN_ABS_GAIN_R3
    assert t["holm"] is True
    assert t["draws_per_target"] == 160 and t["draws_per_target_minval"] == 64
    assert t["draws_min"] == 33 and t["draws_min_pass128"] == 129
    assert t["sampler_syntax"] == "l1" and t["sampler_max_take_per_step"] == 1 and t["sampler_early_exit"]
    assert t["sampler_steps"] == 512 == TIERS["pilot_v6"].ly, "l1seq's budget is the model's Ly"
    assert t["primary_slice"] == "mathlib"
    assert set(t["populations_sha"]) == {"mathlib", "p2m", "ns_euler", "init", "std"}
    # filled from the committed fixture (WP-L, the encode view): every slice's sha is its entry's
    import json as _json
    from scmd.common.paths import repo_root
    fx = _json.loads((repo_root() / t["population_fixture"]).read_text(encoding="utf-8"))
    assert t["populations_sha"] == {k: e["names_sha256"] for k, e in fx["populations"].items()}
    assert t["control_tier"] in t["arms_by_tier"] and t["arms_by_tier"][t["control_tier"]] == "a0"
    # every arm of the family is a labelled tier; the one labelled arm outside it is a1b, a control
    assert set(t["arms"]) <= set(t["arms_by_tier"].values())
    assert set(t["arms_by_tier"].values()) - set(t["arms"]) == {"a1b"}
    assert t["arms"] == ["a0", "a1", "a2", "a4", "a5", "a6", "a8"]
    assert (t["ar_arms"], t["dv_arms"], t["tree_arms"]) == (["a5"], ["a6"], ["a4"])
    # WP-H: the bridge (r4 ruling (9)) and the deck's control bounds
    from scmd.eval.v5e_score import BRIDGE_TOLERANCE_DECK
    assert t["bridge_tolerance"] == BRIDGE_TOLERANCE_DECK == 0.02
    assert t["bridge_reference"] == "s43f none e100" and t["bridge_arm"] in t["arms"]
    assert t["bridge_slice"] == t["primary_slice"] == "mathlib"
    assert t["gold_accept_frac_min"] == 0.99 and t["corrupt_accepted_max"] == 0
    # WP-S1: the measurement contract is on, report-only, and the decision still reads the whole
    # complement — "8+" is the maintainer's one-line change at signing, NOT taken here
    assert t["measurement_contract"] == "s1/1" and t["decision_stratum"] == "all"
    assert t["cluster_slices"] == ["init", "std", "ns_euler"]


#: The `arms_by_tier` keys whose CONFIG lands with a later work package (2026-10-25): the tier string
#: is the brief's, the file does not exist yet. EMPTY THIS when they land — the test below fails as
#: soon as a listed tier's config exists, naming the entry to remove.
PENDING_TIERS: dict[str, tuple[str, str]] = {
    # WP-P2's `pilot40m-v6-contentnorm` (a2) LANDED with configs/pilot40m-v6-contentnorm.toml, written from R8's
    # measurement (2026-11-06) and is gone
    # WP-P3's `pilot40m-v6-tree` (a4) LANDED with configs/pilot40m-v6-tree.toml (2026-10-25) and is gone
}


def _config_tiers() -> dict[str, str]:
    """`run.tier` -> the config file that sets it, over every `configs/*.toml` (each file's own
    `[run]` table; an included file's tier is that file's)."""
    out: dict[str, str] = {}
    for p in sorted((REPO / "configs").glob("*.toml")):
        tier = (tomllib.loads(p.read_text(encoding="utf-8")).get("run") or {}).get("tier")
        if tier:
            out[str(tier)] = p.name
    return out


@pytest.mark.parametrize("stage", STAGES)
def test_arms_by_tier_keys_are_real_tiers(draft, stage):
    """WP-O (2026-10-24) / WP-P1 (2026-10-25): every key of `arms_by_tier` is the `run.tier` some
    `configs/*.toml` sets — the tier `v5e-draw` writes into a job's manifest and `label_jobs` keys
    it by — or a PENDING tier whose config a later package commits (`PENDING_TIERS`); `control_tier`
    is a real one. The draft's first keys (`pilot40m-v6-a0`, `-a8`) named no config, so A0's real
    jobs (`pilot40m-v6-none`) would have been REFUSED at scoring."""
    t = draft[stage]["thresholds"]
    tiers = _config_tiers()
    abt = {str(k): str(v) for k, v in t["arms_by_tier"].items()}
    assert not any("PLACEHOLDER" in k for k in abt), "every key is a tier string now (WP-P1)"
    missing = sorted(k for k in abt if k not in tiers and k not in PENDING_TIERS)
    assert not missing, f"arms_by_tier keys no configs/*.toml run.tier sets and none pending: {missing}"
    assert t["control_tier"] in tiers and abt[t["control_tier"]] == "a0"
    real = {k: v for k, v in abt.items() if k in tiers}
    assert {real[k]: tiers[k] for k in real} == {
        "a0": "pilot40m-v6-none.toml", "a1": "pilot40m-v6-a1.toml", "a1b": "pilot40m-v6-a1b.toml",
        "a5": "ar40m-v6.toml", "a6": "pilot40m-v6-dv.toml", "a8": "pilot40m-v6-curriculum.toml",
        "a4": "pilot40m-v6-tree.toml",                   # WP-P3 (2026-10-25): A4's config landed
        "a2": "pilot40m-v6-contentnorm.toml"}            # WP-P2 (2026-11-06): A2's, written from R8's record
    assert {abt[k] for k in PENDING_TIERS if k in abt} == {v[0] for v in PENDING_TIERS.values()}
    assert "a4" in t["tree_arms"] and set(t["tree_arms"]) <= set(t["arms"])


def test_the_pending_tier_allowlist_empties_when_the_configs_land():
    """The allowlist is a debt with a named owner, not a standing exception: once a pending tier's
    config exists (WP-P2's A2, WP-P3's A4), its entry must go — this test then names it."""
    tiers = _config_tiers()
    landed = {k: f"{tiers[k]} ({why})" for k, (_arm, why) in PENDING_TIERS.items() if k in tiers}
    assert not landed, f"remove from PENDING_TIERS (tests/unit/test_v6_gates_draft.py): {landed}"


@pytest.mark.parametrize("stage", STAGES)
def test_a_labelled_tier_outside_the_family_is_scored_and_never_decided(draft, stage):
    """a1b (R12, the filler control) is in `arms_by_tier` and NOT in `arms`: `label_jobs` files its
    jobs as `a1b` (no refusal), the scorer emits its pass@32 row, and the decision — the Holm family
    of arm-vs-a0 tests — never reads it (its read is A1 vs A1b and A1b vs A0)."""
    from scmd.eval import v5e_score as S

    t = draft[stage]["thresholds"]
    inv = {v: k for k, v in t["arms_by_tier"].items()}
    jobs = []
    for arm in ("a0", "a1b"):
        j = S.Job("none", 1, t["epochs"], t["epochs"], "h|cuda:0|c", "s" * 64, {})
        j.run_tier = inv[arm]
        jobs.append(j)
    assert S.label_jobs(jobs, t) == "a0" and [j.label for j in jobs] == ["a0", "a1b"]
    assert "a1b" not in t["arms"]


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
                            "clip_norm_rescaled_by_median_ratio": 8.4, "run": "a0",
                            "step": _a0_schedule().branch_source})   # an A0 trunk checkpoint: R19's 1x branch source
    assert row["key"] == "train.a2_clip_ratio_median" and row["measured"] == 8.4 and row["verdict"] == "report"
    assert mod.a2_ratio_row({"median_ratio_d_base_over_d_content": None})["verdict"] == "fail"
    assert t["bridge_ci_decides"] is False
    # R11's views: the text arms', A4's tree view, and (WP-P6) A6's own
    assert set(t["control_views"]) == {"text", "tree", "dv"} and "tt.gold_control" in t["control_views"]["tree"]
    assert "tt.gold_control" in b["required_measurements"]
    clause = b["do_not_proceed_if"]
    assert "A2 DOES NOT LAUNCH" in clause and "`a2_clip_norm_rule`" in clause
    assert "`bridge_ci_decides`" in clause and "(VIEW, slice)" in clause


@pytest.mark.parametrize("stage", STAGES)
def test_every_stop_condition_of_the_draft_names_a_live_instrument(draft, stage):
    test_names: set[str] = set()
    for p in (REPO / "tests").rglob("test_*.py"):
        test_names |= set(re.findall(r"^def (test_\w+)\(", p.read_text(encoding="utf-8"), re.MULTILINE))
    clause = draft[stage]["do_not_proceed_if"]
    named = re.findall(r"`([A-Za-z_][A-Za-z0-9_]*)`", clause)
    keys = set(draft[stage]["thresholds"])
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


@pytest.mark.parametrize("stage", STAGES)
def test_every_required_measurement_of_the_draft_has_a_producer(draft, stage):
    """WR-79's shape, caught before signing: each key, after the stage rename to its [S43f]
    spelling (`v5e_cli.stage_keys` inverted), must clear one of the scanner's three rules."""
    from tools.measure.gate_key_producers import _TEMPLATE, _template_regex

    sources = {p: p.read_text(encoding="utf-8", errors="replace")
               for d in ("scmd", "tools") for p in (REPO / d).rglob("*.py")}
    blob = "\n".join(sources.values())
    templates = [(_template_regex(m.group(1)), m.group(1))
                 for s in sources.values() for m in _TEMPLATE.finditer(s)]
    low = stage.lower()
    missing = []
    for key in draft[stage]["required_measurements"]:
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


def _class_entry(kind: str) -> dict:
    """The manifest `sampler` entry the REAL draw path writes for a5 (`v5e-draw --sampler ar`,
    `v5e_cli.ar_sampler`) and a6 (`--sampler dv`, `v5e_cli.dv_sampler`, at the stanza's steps and
    grammar) — the draft's `ar_arms` / `dv_arms` hold them to these classes."""
    from scmd.eval import v5e_cli as V
    from scmd.eval.v5e_draw import DrawConfig

    dcfg = DrawConfig(n=1, steps=0 if kind == "ar" else 512, temperature=0.7, batch=1, draw_seed=0,
                      load_seed=0, load_epoch=0, syntax="off" if kind == "ar" else "l1")
    return dict((V.ar_sampler if kind == "ar" else V.dv_sampler)(dcfg)[1])


#: perf/draw-speed: what [S50b]'s pins put in an l1seq job's sampler entry, and the signature of a
#: bridge reference re-drawn under them (the V6b specialist's recommended option; Leo's call)
SPEED_3X = {"precision": "bf16", "abort_after_step": 256}
SIG_1X, SIG_3X = "l1seq/steps=512/T=0.7", "l1seq/steps=512/T=0.7/abort_after_step=256/precision=bf16"


def _job_sampler(arm: str, override: dict | None, read: str) -> dict:
    """`_sampler_of`, with the 3x read's l1seq jobs drawn as [S50b] pins them (bf16, capped)."""
    e = _sampler_of(arm, override)
    return {**e, **SPEED_3X} if e is L1SEQ and READ_OF_STAGE.get(read, read) == "3x" else e


def _sampler_of(arm: str, override: dict | None = None) -> dict:
    """Each arm's headline sampler as WP-P5's launcher draws it: a4 tree, a5 AR, a6 DV, the rest
    l1seq — or `override[arm]`."""
    if override and arm in override:
        return override[arm]
    return {"a4": TREE_SEQ}.get(arm) or (_class_entry("ar") if arm == "a5" else
                                         _class_entry("dv") if arm == "a6" else L1SEQ)


#: WP-P6: the text view every arm but a6 is drawn on (the population fixture's), and A6's own
TEXT_VIEW, DV_VIEW = "v" * 64, "d" * 64
#: every labelled arm of the draft (`arms` and a1b, the control outside the family) and the draws of
#: 40 it solves on every target by default: a4 is the winner, every other arm ties a0
SOLVED = {"a0": 1, "a1": 1, "a1b": 1, "a2": 1, "a4": 4, "a5": 1, "a6": 1, "a8": 1}



def _write_job(d, rows, man):
    import json
    d.mkdir(parents=True)
    (d / "draws.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (d / "manifest.json").write_text(json.dumps(man))


def _tier_of(arm: str) -> str:
    """The run tier a job of `arm` records: the draft's own `arms_by_tier`, inverted."""
    t = tomllib.loads(DRAFT.read_text(encoding="utf-8"))[STAGE]["thresholds"]["arms_by_tier"]
    return {v: k for k, v in t.items()}[arm]


#: Which checkpoint of an arm's run a campaign reads: the 1x branch's last ([S50]'s headline), the
#: trunk's last ([S50b]'s), the trunk's epoch-16 (the stop clause's `v5e-ptr`) and the trunk's OWN
#: epoch-E1 checkpoint (a whole epoch, never a headline: its `run_epochs` is E3).
READ_OF_STAGE = {"S50": "1x", "S50b": "3x"}


@functools.lru_cache(maxsize=None)
def _checkpoint_record_json(arm: str, which: str) -> str:
    """The checkpoint record `v5e-draw` keeps for `arm`'s `which` checkpoint, built by the REAL
    `v5e_cli._checkpoint` from the arm's own config and a STEP — never hand-written (WP-M's probe
    `p2_score_endpoints.py`, turned into the test: the draft's old campaign wrote
    `{"epochs_completed": 24, "run_epochs": 24}`, a record no v6 checkpoint could have). The config is
    the arm's tier's file; a PENDING tier (A2, A4: `PENDING_TIERS`) borrows A0's with `run.tier` set,
    which changes nothing the record's epochs read. Only the weights load is stubbed."""
    import argparse
    import json
    from types import SimpleNamespace
    from unittest import mock

    from scmd.eval import smoke
    from scmd.eval import v5e_cli as V
    from scmd.train.loop import epoch_schedule
    from scmd.train.run import RunSpec

    tier = _tier_of(arm)
    cfg = _config_tiers().get(tier)
    sets = ["seed=1"] + ([] if cfg else [f"run.tier={tier}"])
    path = REPO / "configs" / (cfg or "pilot40m-v6-none.toml")
    trunk = RunSpec.load(path, sets)
    s = epoch_schedule(trunk.n_examples, trunk.micro_batch * trunk.accum_steps)
    spec = RunSpec.load(path, sets + s.branch_overrides()) if which == "1x" else trunk
    step = {"1x": s.read_1x, "3x": s.read_3x, "16": s.stop16, "mid": s.read_1x}[which]
    stand_in = {"n_rows": 1, "rows_sha": "0" * 64}
    cr = spec.train_config(tokens_per_example=1000, corpus_id="c",
                           train_rows=stand_in if spec.train_families else None,
                           subsample_rows=stand_in if spec.train_subsample else None).resolved()
    meta = SimpleNamespace(config_resolved=cr, step=step, ema_decay=0.999, ema_n_updates=step,
                           host="h", git_sha="0" * 40)
    with mock.patch.object(smoke, "load_eval_model", lambda *a, **k: (object(), object(), meta)):
        rec = V._checkpoint(None, argparse.Namespace(run=f"r-{arm}", step=step), spec, "cpu")[3]
    return json.dumps(rec)


def _checkpoint_record(arm: str, which: str) -> dict:
    import json
    return json.loads(_checkpoint_record_json(arm, which))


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


def _draft_campaign(tmp_path, *, ref_sampler=None, ref_a1_offset=0,
                    with_controls=True, corrupt_accepts=0, sampler_of=None,
                    tree_control="default", solved=None, rule="on", draws_base=True, ptr=True,
                    reads=(STAGE,), stage=STAGE, tree_corrupt="default", dv_controls="default",
                    slice_key="mathlib", contract=True, decision_stratum=None):
    """A synthetic one-seed v6 campaign on the mathlib slice: every labelled arm (`SOLVED`: the
    family a0/a1/a2/a4/a5/a6/a8 and the control a1b; 40 draws each, a5 and a6 under their own sampler
    classes), an
    ablated a0 job, the slice's gold/corrupt controls, a4's TREE gold control
    (`controls/mathlib/tree_gold/control.json`, R11; None = absent, a dict = that doc), a
    population fixture whose mathlib entry carries `carry_entries`, and a reference
    per_target.jsonl for the bridge. WP-P6: a6 is read INSIDE this campaign — its jobs record A6's
    view (`DV_VIEW`, every other job the text view's), and the slice carries A6's own gold/corrupt
    controls (`controls/mathlib/dv_{gold,corrupt}/`, R11; `dv_controls=None` = absent, or a
    `{kind: (accepted, overrides)}` map). Every job records its arm's REAL tier (`_tier_of`) and the
    checkpoint record the REAL `_checkpoint` builds for the read each stage in `reads` names
    (`READ_OF_STAGE`, or a `which` of `_checkpoint_record` directly: "mid" is the trunk's own
    epoch-E1 checkpoint); the jobs of several reads share one draws/ tree, as a real campaign's
    endpoints do. `stage` is the stanza the returned argv scores.

    WP-S1: `slice_key` is the population the campaign is drawn over (mathlib, or a module-held-out
    slice such as init — the bridge reads mathlib only), and `contract` writes the measurement
    contract's inputs as the queue's jobs would: the slice's strata sidecar (`strata/<slice>.json`, gold
    lengths across the four buckets, alternating twins, four modules), its refreshed floor
    (`floor/<slice>/refresh/floor.json`) and the C1 companion of a0 and a1 (`aux/c1/draws/`, verified
    into `aux/c1/verdicts/`). `decision_stratum` overrides the draft's in the campaign's gates copy.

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
    shas = ", ".join(f'{k} = "{sha if k == slice_key else ""}"' for k in ("mathlib", "p2m", "ns_euler", "init", "std"))
    text, n_sub = re.subn(r'(?m)^populations_sha = \{.*\}$', f'populations_sha = {{ {shas} }}', text)
    assert n_sub == len(STAGES)
    if decision_stratum is not None:
        text, n_sub = re.subn(r'(?m)^decision_stratum = "all"', f'decision_stratum = "{decision_stratum}"', text)
        assert n_sub == len(STAGES)
    text, n_sub = re.subn(r'(?m)^draw_hosts = \[[^\]]*\]', 'draw_hosts = ["h"]', text)
    assert n_sub == len(STAGES)
    gates.write_text(text, encoding="utf-8")
    # the carried mathlib entry: t000..t029 statement-identical, t030..t039 changed
    carry = [{"key": t, "stmt_identical": i < 30, "decl_uid_matched": i < 25} for i, t in enumerate(names)]
    fx = tmp_path / "pops.json"
    fx.write_text(json.dumps({"format": P.FORMAT_V6, "final": True,
                              "populations": {slice_key: {"names": names, "names_sha256": sha,
                                                          "const_ids": list(range(40)), "n": 40,
                                                          "view_id": "v" * 64,
                                                          "carry_entries": carry}}}))
    camp = tmp_path / "c"
    verdicts = []
    solved_of = {**SOLVED, **(solved or {})}
    for arm, solved in solved_of.items():
        for read, abl in [(r, a) for r in reads for a in ((None, "deps_removed") if arm == "a0" else (None,))]:
            ck = _checkpoint_record(arm, READ_OF_STAGE.get(read, read))
            ep = ck["epochs_completed"]
            d = camp / "draws" / arm / "seed1" / (f"epoch{ep}" if abl is None else f"epoch{ep}-deps_removed")
            rows = []
            bdg = (f"{arm}-{abl}-{ep}".ljust(16, "0")[:16]) if rule == "on" else None
            for tname in names:
                for j in range(40):
                    shared = rule == "on" and abl == "deps_removed"
                    txt = f":= {arm} {None if shared else abl} {ep} {tname} {j}"
                    rows.append({"target": tname, "draw": j, "text": txt, "proof_sha": proof_sha(txt),
                                 "decode_error": None,
                                 **({"base": bdg} if bdg is not None and draws_base else {})})
                    ok = j < (0 if abl else solved)
                    v = ("accepted" if ok else "refused_citation" if (shared and j < solved) else "rejected")
                    verdicts.append({"target": tname, "proof_sha": proof_sha(txt), "verdict": v,
                                     **({"base": bdg} if bdg is not None else {})})
            # every job records the VIEW's arm as `none` (X-074's shape); the tier tells them apart,
            # and A6's jobs its own view (WP-P6)
            _write_job(d, rows, {"arm": "none", "seed": 1, "draw_identity": "h|cuda:0|c",
                                 "view_id": DV_VIEW if arm == "a6" else TEXT_VIEW,
                                 "population_sha": sha, "run_tier": _tier_of(arm),
                                 "sampler": _job_sampler(arm, sampler_of, read),
                                 "checkpoint": ck,
                                 # a tree job is scored only through its printed text layer
                                 **({"printed_by": {"tool": "v5e-print-trees (synthetic)"}}
                                    if _sampler_of(arm, sampler_of).get("class") == "TreeSampler" else {}),
                                 **({"ablation": abl} if abl else {})})
    (camp / "verdicts").mkdir()
    (camp / "verdicts" / "all.jsonl").write_text("".join(json.dumps(v) + "\n" for v in verdicts))
    _verdict_meta(camp / "verdicts" / "all.jsonl", rule)
    (camp / "floor" / slice_key).mkdir(parents=True)
    (camp / "floor" / slice_key / "floor.json").write_text(json.dumps(
        {"reachable": names[:4], "battery": [], "n_unverified": 0, "population_sha": sha,
         "population_key": slice_key}))
    if with_controls:
        cdir = camp / "controls" / slice_key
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
            _write_job(cdir / kind, rows, {"gold": kind, "population_sha": sha, "view_id": TEXT_VIEW})
            (cdir / f"{kind}.verdicts.jsonl").write_text("".join(json.dumps(v) + "\n" for v in vs))
            _verdict_meta(cdir / f"{kind}.verdicts.jsonl", rule)
    if dv_controls is not None:
        # WP-P6: A6's view's controls, as `v5e-draw --sampler dv --gold` / `--gold-corrupt 4` on A6's
        # config write them (manifest `gold`, `view_id` A6's), verified under the stanza's rule
        cdir = camp / "controls" / slice_key
        spec = {"gold": (40, {}), "corrupt": (0, {})} if dv_controls == "default" else dv_controls
        for kind, (n_acc, over) in spec.items():
            rows, vs = [], []
            for i, tname in enumerate(names):
                txt = f"dv {kind} {tname}"
                cb = {"base": "e" * 16} if rule == "on" else {}
                rows.append({"target": tname, "draw": 0, "text": txt, "proof_sha": proof_sha(txt),
                             "decode_error": None, **cb})
                vs.append({"target": tname, "proof_sha": proof_sha(txt),
                           "verdict": "accepted" if i < n_acc else "rejected", **cb})
            man = {"gold": "gold" if kind == "gold" else "corrupted_gold x4", "population_sha": sha,
                   "view_id": DV_VIEW, **over}
            _write_job(cdir / f"dv_{kind}", rows, man)
            (cdir / f"dv_{kind}.verdicts.jsonl").write_text("".join(json.dumps(v) + "\n" for v in vs))
            _verdict_meta(cdir / f"dv_{kind}.verdicts.jsonl", rule)
    if tree_control is not None:
        tdir = camp / "controls" / slice_key / "tree_gold"
        tdir.mkdir(parents=True)
        doc = (_tree_control(names, names_sha256=sha, citations=rule, population_key=slice_key)
               if tree_control == "default" else tree_control)
        (tdir / "control.json").write_text(json.dumps(doc))
    if tree_corrupt is not None:
        # WP-P3: R11's other half, the tree view's corrupt control (None = absent, a dict = that doc)
        tdir = camp / "controls" / slice_key / "tree_corrupt"
        tdir.mkdir(parents=True)
        doc = (_tree_corrupt_control(names, names_sha256=sha, citations=rule, population_key=slice_key)
               if tree_corrupt == "default" else tree_corrupt)
        (tdir / "control.json").write_text(json.dumps(doc))
    # the reference (v5e none, as [S43f]'s per_target.jsonl writes it): 40 draws, a1's own
    # solve count + `ref_a1_offset`, its floor t000 only
    ref = tmp_path / "ref_per_target.jsonl"
    ref.write_text("".join(json.dumps({"target": t, "floor": t == "t000",
                                       "none.seed1.e100": [40, solved_of["a1"] + ref_a1_offset],
                                       "lean_core.seed1.e100": [40, 9]}) + "\n" for t in names))
    r9 = tmp_path / "r9.json"
    r9.write_text(json.dumps({a: True for a in solved_of if a != "a1b"}))
    if ptr:
        # the stop clause: one `v5e-ptr` record per arm at its trunk's epoch-16 checkpoint, carrying
        # what `cmd_v5e_ptr` writes — the VIEW's arm (`none` for every flat v6 arm) and the run tier
        (camp / "ptr").mkdir()
        for arm in solved_of:
            ck = _checkpoint_record(arm, "16")
            tree = "tree" in str(ck.get("model_tier") or "")      # a tree arm is read on its tree path
            (camp / "ptr" / f"{arm}.seed1.json").write_text(json.dumps(
                {"arm": "none", "seed": 1, "run_tier": _tier_of(arm), "ratio": 0.8, "pred_share": 0.08,
                 "gold_share": 0.1, "n_rows": 10, "n_real_masked": 100, "model_tree": tree,
                 "arm_path": "tree_frontier_holes" if tree else "mdlm_corruption",
                 "checkpoint": ck}))
    if contract:
        _contract_inputs(camp, names, sha, slice_key, rule=rule, reads=reads)
    argv = ["v5e-score", "--campaign", str(camp), "--gates", str(gates), "--stage", stage,
            "--population", str(fx), "--population-key", slice_key, "--r9", str(r9),
            "--bridge-reference", str(ref), "--bridge-reference-sampler",
            ref_sampler or (SIG_3X if READ_OF_STAGE.get(stage, stage) == "3x" else SIG_1X)]
    return argv, names


#: WP-S1: the strata the synthetic campaign's targets carry — gold length by quarter (one per bucket),
#: D0 twins on even indices, NEAR1 on two of three, four modules (the cluster bootstrap's clusters)
def _strata_doc(names, sha, slice_key):
    from scmd.eval import strata as ST
    gl = lambda i: (5, 10, 20, 30)[i * 4 // len(names)]  # noqa: E731
    tg = {t: {"row": i, "c": 9000 + i, "module": f"M{i % 4}", "gold_len": gl(i), "bucket": ST.bucket_of(gl(i)),
              "nbase": gl(i), "twin": {"D0": i % 2 == 0, "NEAR1": i % 3 != 1},
              "twin_class": {"D0": int(i % 2 == 0), "NEAR1": int(i % 3 != 1)}, "gold_citations": [1, 2]}
          for i, t in enumerate(names)}
    return {"format": ST.FORMAT, "slice": slice_key, "names_sha256": sha, "n_targets": len(names),
            "view_id": TEXT_VIEW, "tokenizer_id": "t" * 64, "vocab_size": 2560, "order": list(names),
            "targets": tg, "buckets": [list(b) for b in ST.BUCKETS], "twin_defs": ST.TWIN_RULE,
            "train_rule": ST.TRAIN_RULE, "n_train": 99}


def _contract_inputs(camp, names, sha, slice_key, *, rule, reads):
    """The measurement contract's inputs as the queue's jobs write them (WP-S1): the strata sidecar, the
    refreshed floor (it reaches t004, beyond the default floor's t000..t003), and the C1 companion of a0
    and a1 at each read — its own texts, verified into aux/c1/verdicts/ (a0 solves 1 of 40, a1 2)."""
    import json

    from scmd.lean.v5e_verify import proof_sha
    (camp / "strata").mkdir(parents=True, exist_ok=True)
    (camp / "strata" / f"{slice_key}.json").write_text(json.dumps(_strata_doc(names, sha, slice_key)))
    rf = camp / "floor" / slice_key / "refresh"
    rf.mkdir(parents=True)
    (rf / "floor.json").write_text(json.dumps({
        "reachable": names[2:5], "battery": ["by grind", "by cat_disch", "by fun_prop", "by lia"],
        "per_tactic": {"by grind": 3}, "population_sha": sha, "population_key": slice_key,
        "n_unverified": 0, "battery_name": "refresh", "report_only": True}))
    for arm, k in (("a0", 1), ("a1", 2)):
        for read in reads:
            ck = _checkpoint_record(arm, READ_OF_STAGE.get(read, read))
            ep = ck["epochs_completed"]
            bdg = "c1base0000000000" if rule == "on" else None
            rows, vs = [], []
            for t in names:
                for j in range(40):
                    txt = f":= c1 {arm} {ep} {t} {j}"
                    rows.append({"target": t, "draw": j, "text": txt, "proof_sha": proof_sha(txt),
                                 "decode_error": None, **({"base": bdg} if bdg else {})})
                    vs.append({"target": t, "proof_sha": proof_sha(txt), "verdict": "accepted" if j < k else "rejected",
                               **({"base": bdg} if bdg else {})})
            _write_job(camp / "aux" / "c1" / "draws" / arm / "seed1" / f"epoch{ep}",
                       rows, {"arm": "none", "seed": 1, "draw_identity": "h|cuda:0|c", "view_id": TEXT_VIEW,
                              "population_sha": sha, "run_tier": _tier_of(arm), "checkpoint": ck,
                              "sampler": {"class": "ConfidenceSampler", "steps": 32, "temperature": 0.7,
                                          "schedule_domain": "eligible"}})
            vd = camp / "aux" / "c1" / "verdicts" / arm / "seed1" / f"epoch{ep}"
            vd.mkdir(parents=True, exist_ok=True)
            (vd / f"{slice_key}.jsonl").write_text("".join(json.dumps(v) + "\n" for v in vs))
            _verdict_meta(vd / f"{slice_key}.jsonl", rule)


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
    assert rows["eval.s50_runs_complete"]["measured"] == len(t["arms"]) == 7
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
    not_here = {"eval.s50_pass128"} | other_slices          # 40 draws < 129; one slice run
    # R11's tree control is tt-score's row and R8's ratio pad_norm_content.py's, never v5e-score's
    not_here |= {"tt.gold_control", "train.a2_clip_ratio_median"}
    # A6's report-only [S9]/[S10] rows are scmd.model.cli's (dv-invariance, s10-gate --dv; WP-P4)
    not_here |= {k for k in required if k.startswith(("model.dv_", "noise.dv_"))}
    assert required - not_here <= set(rows), sorted(required - not_here - set(rows))
    per = [json.loads(l) for l in (tmp_path / "o" / "per_target.jsonl").read_text().splitlines()]
    e = t["epochs"]
    assert set(per[0]) == {"target", "floor", "a0+deps_removed.seed1.e%d" % e,
                           *(f"{a}.seed1.e{e}" for a in SOLVED)}
    # V12-07: every arm's epoch-16 pointer row, keyed by its arms_by_tier label (every record's
    # VIEW arm is `none`), a1b's too (reported; the stop clause names the family's)
    for a in SOLVED:
        assert rows[f"eval.s50_pointer_emission_ratio_epoch16.{a}.seed1"]["verdict"] == "pass", a
    assert "eval.s50_pointer_emission_ratio_epoch16.none.seed1" not in rows
    # a1b (outside the family): scored, never decided; a5 / a6 decided under their own sampler class
    assert "eval.pass32_v5e_complement.a1b.seed1" in rows
    assert not any(k.endswith(".a1b") for k in rows if "_single_" in k)
    assert rows["eval.s50_single_p_holm.a4"]["source"].count("family of 6 ") == 1
    assert rows["eval.s50_sampler"]["verdict"] == "pass"
    assert "ar_arms are held to the ArSampler" in rows["eval.s50_sampler"]["source"]
    assert "dv_arms are held to the DvSampler" in rows["eval.s50_sampler"]["source"]
    assert rc == 0                                        # every validity row passes on this campaign


def test_both_reads_score_complete_from_records_the_real_checkpoint_logic_builds(draft, tmp_path):
    """WP-M V12-01, end to end (its probe `p2_score_endpoints.py` as a test): ONE campaign holding every
    arm's 1x read (its cooldown branch's last checkpoint) and 3x read (its trunk's last), each job's
    checkpoint record built by the REAL `_checkpoint` from the arm's config and a step. `--stage S50`
    finds every arm's 1x headline and `--stage S50b` every 3x one — `runs_complete` passes under both,
    and the two reads are two per-target columns, never a collision. Under r4's step reads the same
    campaign read `runs_complete` 0 of 4."""
    import json

    t1, t3 = draft["S50"]["thresholds"], draft["S50b"]["thresholds"]
    for arm in SOLVED:
        # each arm's OWN R19 schedule: A6 trains on its own view (534,139 rows since its 2026-11-08 pin), so its
        # 1x/3x steps are not A0's — the reads are matched by EPOCH (30, 90), never by step
        s = _arm_schedule(arm)
        r1, r3 = _checkpoint_record(arm, "1x"), _checkpoint_record(arm, "3x")
        assert (r1["step"], r1["epochs_completed"], r1["run_epochs"]) == (s.read_1x, t1["epochs"], t1["epochs"]), arm
        assert (r3["step"], r3["epochs_completed"], r3["run_epochs"]) == (s.read_3x, t3["epochs"], t3["epochs"]), arm
        assert r1["run_tier"] == r3["run_tier"] == _tier_of(arm)
    for stage in STAGES:
        d = tmp_path / stage
        argv, names = _draft_campaign(d, reads=STAGES, stage=stage)
        rc, rows = _score(argv, d / "o")
        low = stage.lower()
        rc_row = rows[f"eval.{low}_runs_complete"]
        assert rc_row["verdict"] == "pass" and rc_row["measured"] == len(draft[stage]["thresholds"]["arms"]), stage
        assert rows[f"eval.{low}_draw_host"]["verdict"] == "pass", stage
        assert rows[f"eval.{low}_single_verdict.a4"]["measured"] == "better", stage
        assert rc == 0, (stage, sorted(k for k, r in rows.items() if r["verdict"] == "fail"))
        per = json.loads((d / "o" / "per_target.jsonl").read_text().splitlines()[0])
        assert {f"a0.seed1.e{t1['epochs']}", f"a0.seed1.e{t3['epochs']}"} <= set(per), stage


def test_a_mid_trunk_epoch_is_no_headline_and_a_read_is_not_the_other_stanzas(draft, tmp_path):
    """The trunk's OWN epoch-E1 checkpoint is a whole epoch with `run_epochs` E3, so it is neither
    [S50]'s headline (the 1x read is the cooldown branch's) nor [S50b]'s; and each stanza reads only
    its own read — [S50b] over a 1x-only campaign, [S50] over a 3x-only one, are runs_complete 0."""
    cases = {("mid", "S50"): "mid", ("mid", "S50b"): "mid", ("1x", "S50b"): "S50", ("3x", "S50"): "S50b"}
    for (tag, stage), read in cases.items():
        d = tmp_path / f"{tag}-{stage}"
        argv, _ = _draft_campaign(d, reads=(read,), stage=stage)
        rc, rows = _score(argv, d / "o")
        row = rows[f"eval.{stage.lower()}_runs_complete"]
        assert row["measured"] == 0 and row["verdict"] == "fail" and rc == 1, (tag, stage)
    mid = _checkpoint_record("a0", "mid")
    assert mid["epochs_completed"] == draft["S50"]["thresholds"]["epochs"] != mid["run_epochs"]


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


def test_a_tree_near_miss_that_failed_to_print_counts_as_not_accepted_and_nothing_else_does(tmp_path):
    """The maintainer's ruling of 2026-11-05, (A): on A4's mathlib control 12 of 3,552 near misses failed
    to PRINT (printer v2) and 0 of the 3,540 that reached Lean were accepted. A print failure counts as
    NOT ACCEPTED (as on an arm's own draw) and is stated beside the row; X3-g01's strict refusal stays for
    every other unanswered near miss (render errors, unverified), and an inconsistent count refuses."""
    win = {"a8": 4}
    names = [f"t{i:03d}" for i in range(40)]
    cases = {"printed_fail_only": (_tree_corrupt_control(names, unanswered=3, tree_print_failed=3), "pass"),
             "printed_fail_and_unverified": (_tree_corrupt_control(names, unanswered=4, tree_print_failed=3,
                                                                    unverified=1), "fail"),
             "inconsistent": (_tree_corrupt_control(names, unanswered=1, tree_print_failed=3), "fail"),
             "printed_fail_but_accepted": (_tree_corrupt_control(names, unanswered=3, tree_print_failed=3,
                                                                  accepted=1), "fail")}
    for why, (doc, want) in cases.items():
        d = tmp_path / why
        argv, _ = _draft_campaign(d, tree_corrupt=doc, solved=win)
        rc, rows = _score(argv, d / "o")
        tr = rows["eval.s50_tree_corrupt_accepted.mathlib"]
        assert tr["verdict"] == want, (why, tr["source"])
        assert "3 failed to print and count as not accepted" in tr["source"] or why == "inconsistent", why
        v4 = rows["eval.s50_single_verdict.a4"]
        assert ("tree_corrupt.mathlib" in v4["source"]) == (want == "fail"), why


def test_a6_is_read_against_a0_inside_the_campaign_only_through_its_own_views_controls(tmp_path):
    """WP-P6: a6 sits in the main campaign beside a0 (WP-P5 had put it in its own, where nothing could
    pair it) and is decided by the single-run rule against a0 — but only on a slice whose A6 gold AND
    corrupt controls (`controls/<slice>/dv_{gold,corrupt}/`, A6's view) pass. Absent, failing, of
    another population, or the text view's controls in their place, and a6 alone is UNREAD; the text
    and tree arms are read as before. a6 and a8 are made winners so each has a verdict to keep."""
    win = {"a6": 4, "a8": 4}
    argv, names = _draft_campaign(tmp_path / "ok", solved=win)
    rc, rows = _score(argv, tmp_path / "ok" / "o")
    g, c = rows["eval.s50_dv_gold_accept_frac.mathlib"], rows["eval.s50_dv_corrupt_accepted.mathlib"]
    assert (g["measured"], g["verdict"], c["measured"], c["verdict"]) == (1.0, "pass", 0, "pass")
    assert rows["eval.s50_single_verdict.a6"]["measured"] == "better" and rc == 0
    assert rows["eval.s50_paired_gain.a6.seed1"]["measured"] > 0
    cases = {"absent": (None, "dv_gold.mathlib"),
             "gold_below": ({"gold": (38, {}), "corrupt": (0, {})}, "dv_gold.mathlib"),
             "near_miss_accepted": ({"gold": (40, {}), "corrupt": (1, {})}, "dv_corrupt.mathlib"),
             "another_population": ({"gold": (40, {"population_sha": "e" * 64}), "corrupt": (0, {})},
                                    "dv_gold.mathlib"),
             "the_text_views": ({"gold": (40, {"view_id": TEXT_VIEW}), "corrupt": (0, {"view_id": TEXT_VIEW})},
                                "dv_gold.mathlib"),
             "gold_in_the_corrupt_place": ({"gold": (40, {}), "corrupt": (0, {"gold": "gold"})},
                                           "dv_corrupt.mathlib")}
    for why, (dvc, reason) in cases.items():
        d = tmp_path / why
        argv, _ = _draft_campaign(d, solved=win, dv_controls=dvc)
        rc, rows = _score(argv, d / "o")
        v6 = rows["eval.s50_single_verdict.a6"]
        assert v6["measured"] == "undecided" and reason in v6["source"], (why, v6["source"])
        assert rows["eval.s50_single_verdict.a8"]["measured"] == "better", why
        assert rows["eval.s50_single_verdict.a4"]["measured"] == "better", why
        assert rows["eval.s50_gold_accept_frac.mathlib"]["verdict"] == "pass", why
        assert rc == 1, why


def test_a_draw_or_verdict_file_that_disagrees_with_its_sha256_sidecar_leaves_every_arm_unread(tmp_path):
    """#23: a write-time `<file>.sha256` sidecar beside a draw or verdict file is checked; a match is
    recorded as verified in measurements.json, a mismatch (the file changed after its writer hashed
    it) fails validity and every arm is UNREAD."""
    import hashlib

    argv, _ = _draft_campaign(tmp_path / "a")
    camp = tmp_path / "a" / "c"
    vf = camp / "verdicts" / "all.jsonl"
    ep = tomllib.loads(DRAFT.read_text(encoding="utf-8"))[STAGE]["thresholds"]["epochs"]
    df = camp / "draws" / "a4" / "seed1" / f"epoch{ep}" / "draws.jsonl"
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
    assert ar["verdict"] == "pass" and ar["measured"]["by_rule"] == {"on": 5} and rc == 0
    # WP-P6: A6's controls (`controls/<slice>/dv_*`) are read under the same accept rule
    assert {f["role"] for f in ar["measured"]["files"].values()} == {
        "verdicts", "control:gold", "control:corrupt", "control:dv_gold", "control:dv_corrupt"}
    # ... so an A6 control verified under the old rule refuses the campaign, as any verdict file does
    d = tmp_path / "dv_off"
    argv, _ = _draft_campaign(d)
    _verdict_meta(d / "c" / "controls" / "mathlib" / "dv_gold.verdicts.jsonl", "off")
    with pytest.raises(SystemExit, match="verify_citations"):
        main([*argv, "--out", str(d / "o")])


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


# ══ WP-S1: the measurement contract's rows, emitted by v5e-score from the draft ═══════════════════
#: The contract's required keys, slice by slice ([S50]'s spelling)
CONTRACT_PER_SLICE = ("m1_pass32", "m1_nongold", "m4_diag", "m6_floor_refreshed", "m6_pass32_refreshed")


def _contract_keys(draft, stage, slice_key):
    """The draft's required contract keys a score over `slice_key` must emit: the slice's per-slice keys,
    the slice-free ones, and the slice's cluster key on a cluster slice."""
    low = stage.lower()
    t = draft[stage]["thresholds"]
    keys = {f"eval.{low}_{k}.{slice_key}" for k in CONTRACT_PER_SLICE}
    keys |= {f"eval.{low}_m1_gain_8plus.{a}" for a in t["arms"] if a != "a0"}
    keys |= {f"eval.{low}_m2_second_sampler", f"eval.{low}_m3_distinct_init"}
    if slice_key in t["cluster_slices"]:
        keys.add(f"eval.{low}_cluster_gain.{slice_key}")
    return keys


@pytest.mark.parametrize("stage", STAGES)
def test_the_contract_keys_are_required_in_both_stanzas(draft, stage):
    req = set(draft[stage]["required_measurements"])
    low = stage.lower()
    for sl in ("mathlib", "p2m", "ns_euler", "init", "std"):
        assert _contract_keys(draft, stage, sl) <= req, sl
    assert not any("_m3_runlevel" in k for k in req), "the run-level row is not required (one seed)"


@pytest.mark.parametrize("slice_key", ["mathlib", "init"])
def test_every_contract_key_is_emitted_on_mathlib_and_on_a_module_held_out_slice(draft, tmp_path, slice_key):
    """The producer guard's template rule admits any dotted key (`f"eval.{x}.{y}"`), so each contract key
    is held to its OWN emission: v5e-score over the draft, on the primary slice and on init (module-held-out:
    its cluster row), emits every required contract key, each passing, with its definitions stated."""
    argv, names = _draft_campaign(tmp_path, slice_key=slice_key)
    rc, rows = _score(argv, tmp_path / "o")
    want = _contract_keys(draft, STAGE, slice_key)
    missing = sorted(want - set(rows))
    assert not missing, missing
    bad = {k: rows[k]["measured"] for k in want if rows[k]["verdict"] != "pass"}
    assert not bad, bad
    m1 = rows[f"eval.s50_m1_pass32.{slice_key}"]["measured"]["seed1"]
    assert "NEAR1" in str(m1["definition"]["twin_defs"]) and m1["cells"]["8+"]["n_targets"] == 30
    assert rows[f"eval.s50_m4_diag.{slice_key}"]["measured"]["seed1"]["a4"]["canvas"] == "n/a: no canvas"
    m2 = rows["eval.s50_m2_second_sampler"]["measured"]
    assert set(m2["by_arm"]) == {"a0.seed1", "a1.seed1"} and m2["by_arm"]["a1.seed1"]["gain_vs_a0"]["mean"] > 0
    assert rows["eval.s50_m6_floor_refreshed.%s" % slice_key]["measured"]["only_refreshed"] == 1
    g8 = rows["eval.s50_m1_gain_8plus.a4"]["measured"]
    assert g8["family_size"] == 6 and g8["mean"] > 0
    if slice_key == "init":
        cg = rows["eval.s50_cluster_gain.init"]["measured"]
        assert cg["a4"]["n_clusters"] == 4 and cg["a4"]["n_targets"] == 36
        assert "eval.s50_bridge_pass" not in rows                  # the bridge reads mathlib only
    assert rc == 0, sorted(k for k, r in rows.items() if r["verdict"] == "fail")


def test_switching_the_decision_stratum_to_8plus_moves_only_the_decision_rows(tmp_path):
    """Header (15): the maintainer's one-line change at signing. Every row of the draft's read is the
    same under "all" and "8+" but the paired-gain and single-run rows, which then read the complement's
    8+-token targets."""
    import json as _json
    out = {}
    for ds in ("all", "8+"):
        argv, _ = _draft_campaign(tmp_path / ds.replace("+", "p"), decision_stratum=ds)
        rc, rows = _score(argv, tmp_path / ds.replace("+", "p") / "o")
        root = str(tmp_path / ds.replace("+", "p"))
        out[ds] = {k: _json.loads(_json.dumps((r["measured"], r["source"], r["verdict"])).replace(root, "<root>"))
                   for k, r in rows.items() if k != "eval.s50_input_sha256"}
    a, b = out["all"], out["8+"]
    assert set(a) == set(b)
    moved = sorted(k for k in a if a[k] != b[k])
    decision = ("_paired_gain.", "_single_gain.", "_single_ci95.", "_single_p.", "_single_p_holm.",
                "_single_verdict.")
    assert moved and all(any(d in k for d in decision) for k in moved), moved
    assert "30 8+-token complement targets" in b["eval.s50_single_gain.a4"][1]
    assert b["eval.s50_single_verdict.a4"][0] == a["eval.s50_single_verdict.a4"][0] == "better"


def test_a_known_refused_target_is_scored_as_a6_failures_and_stated_beside_the_slice(tmp_path, monkeypatch):
    """The maintainer's ruling of 2026-11-09 (A) (`scmd.eval.known_refusals`), end to end: a6's job does not
    draw one population key (its view cannot hold it), the job says so, the committed-record stand-in backs the
    stamp, and the scorer counts that target as a6's MISS — its paired gain falls by exactly that target, never
    re-normalised — and states the key in `eval.s50_known_refusals.a6.seed1`, report-only."""
    import json

    from scmd.eval import known_refusals as KR
    win = {"a6": 4, "a8": 4}
    argv0, names = _draft_campaign(tmp_path / "base", solved=win)
    rc0, rows0 = _score(argv0, tmp_path / "base" / "o")
    g0 = rows0["eval.s50_paired_gain.a6.seed1"]["measured"]
    d = tmp_path / "kr"
    argv, _ = _draft_campaign(d, solved=win)
    job = next((d / "c" / "draws" / "a6").rglob("manifest.json")).parent
    man = json.loads((job / "manifest.json").read_text())
    recs = [json.loads(x) for x in (job / "draws.jsonl").read_text().splitlines() if x.strip()]
    # a target the headline READS (not ambient-floor-closed) that a6 solves, from the unmodified run's per-target file
    per0 = [json.loads(x) for x in (tmp_path / "base" / "o" / "per_target.jsonl").read_text().splitlines() if x.strip()]
    solved_by_a6 = next(o["target"] for o in per0 if not o["floor"] and o["a6.seed1.e30"][1] > 0)
    (job / "draws.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs if r["target"] != solved_by_a6))
    side = job / "draws.jsonl.sha256"
    if side.exists():
        import hashlib
        side.write_text(hashlib.sha256((job / "draws.jsonl").read_bytes()).hexdigest() + "  draws.jsonl\n")
    rec = {"format": KR.FORMAT, "view_id": man["view_id"], "ruling": {"answer": "(A): score them as FAILURES"},
           "slices": {"mathlib": [{"key": solved_by_a6, "refusal": "tokenizer:undeclared_word"}]}}
    (tmp_path / "rec.json").write_text(json.dumps(rec))
    monkeypatch.setattr(KR, "REPO", tmp_path)
    monkeypatch.setattr(KR, "RECORDS", ("rec.json",))
    _keys, prov = KR.for_view(man["view_id"], "mathlib")
    man["known_refusals"] = prov
    n_per = sum(1 for r in recs if r["target"] == solved_by_a6)       # a real manifest records draw.n
    man.setdefault("draw", {})["n"] = man.get("draw", {}).get("n") or n_per
    (job / "manifest.json").write_text(json.dumps(man))
    rc, rows = _score(argv, d / "o")
    kr = rows["eval.s50_known_refusals.a6.seed1"]
    assert kr["measured"] == [solved_by_a6] and "FAILURES" in kr["source"] and "none accepted" in kr["source"]
    g = rows["eval.s50_paired_gain.a6.seed1"]["measured"]
    assert g < g0, "the refused target counts as a6's miss: its gain falls"
    assert "eval.s50_known_refusals.a0.seed1" not in rows, "only the arm whose view cannot hold it"
