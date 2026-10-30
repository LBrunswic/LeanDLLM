"""X-094 WP-X4: the LeanHammer arms' jobs (`tools/x094/hammer_jobs.py`). No Lean, no /data: a synthetic prompt
root in tmp_path, the checkout's profiles stood in by a tmp file.

  * the candidate is the arm's text exactly, with each Hammer TAG's own option keys (amendment 3), and the
    reply through `to_job`'s extraction gives back exactly that text (a statement holding its own `:=`);
  * `build` writes one job per (arm, pin, population), n = 1, H-BASE with its slots and BASE digest, the gold
    control beside each, the derived profile (limit = budget + 60 s, messages captured), and the exact
    verify command (patched checkout, the profile in the environment, NVMe TMPDIR, CPUs 16-31, a capped scope,
    the condition's citation rule);
  * H-BASE's `env` scope: the names that exist where the target is checked (its module's closure, the
    extras', core, its own module ABOVE it), the dropped ones recorded per target, `all` the literal list;
  * refusals: v6b init/std (core: Hammer imports them itself), the paper budget off the headline set;
  * "Try this": the scripts a captured message holds, re-checked as ordinary candidates (a `sorry` script is
    an extraction failure that never reaches Lean);
  * `run_bounded` kills its whole process tree at the bound and exits 75.
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _load(name: str, file: str):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / "x094" / file)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


C = _load("x094_contract", "contract.py")
E = _load("x094_export", "export.py")
HJ = _load("x094_hammer_jobs", "hammer_jobs.py")

BASE = [{"real": "Nat.add_zero", "render": "(x₀ : ℕ) : x₀ + 0 = x₀", "c": 11, "tier": "gold", "handle": 17},
        {"real": "_root_.zero_add", "render": "(x₀ : ℕ) : 0 + x₀ = x₀", "c": 12, "tier": "distractor", "handle": 3}]
PINS_DOC = {"v5e": {"pin": "v5e", "core": [], "load": [20261004, 0], "view_id": "v5", "database_id": "d5",
                    "release": "/r5", "core_sha256": "x"},
            "v6b": {"pin": "v6b", "core": [5, None, 6], "load": [20261004, 0], "view_id": "v6", "database_id": "d6",
                    "release": "/r6", "core_sha256": "y"}}


def _rec(cond, pin, pop, target="Foo.bar", c=7, statement="(x₀ : ℕ) : x₀ + 0 = x₀"):
    return E.make_record(pop=pop, pin=pin, cond=cond, target=target, c=c, module="Mathlib.X", family="mathlib",
                         imports=["Mathlib.X"], preamble="namespace Foo", name=target.rsplit(".", 1)[-1],
                         statement=statement, base=BASE, gold_proof=":= Nat.add_zero x₀", strata={})


def _write_sets(pr, cond, recs, sets, pops=False):
    """Set files as export writes them (`unique_by_prompt`: one record per prompt, `occurrences` listed) and,
    with `pops`, each population's own file (one record per target)."""
    uniq = E.unique_by_prompt(recs).values()
    for name in sets:
        (pr / "sets" / f"{name}-{cond}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in uniq))
    if pops:
        for pop in sorted({r["pop"] for r in recs}):
            (pr / pop).mkdir(exist_ok=True)
            (pr / pop / f"{cond}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs if r["pop"] == pop))


@pytest.fixture
def root(tmp_path, monkeypatch):
    """A prompt root with a `pilot` set (one target per pin, OPEN and BASE) and stand-in checkout profiles."""
    pr = tmp_path / "prompts"
    (pr / "pins").mkdir(parents=True)
    (pr / "sets").mkdir()
    for pin, d in PINS_DOC.items():
        (pr / "pins" / f"{pin}.json").write_text(json.dumps(d))
    for cond in ("OPEN", "BASE"):
        recs = [_rec(cond, "v5e", "v5e_test1000"), _rec(cond, "v6b", "v6b_mathlib", target="Foo.baz", c=8,
                                                        statement="(x₀ : ℕ) (x₁ : ℕ := 0) : x₀ + x₁ = x₁ + x₀")]
        _write_sets(pr, cond, recs, ["pilot"])
        # the headline set also holds one statement identical at both pins: ONE OPEN prompt, two occurrences
        shared = [_rec(cond, pin, pop, target="Foo.same", c=9, statement="(x₀ : ℕ) : 0 + x₀ = x₀")
                  for pin, pop in (("v5e", "v5e_test1000"), ("v6b", "v6b_mathlib"))]
        _write_sets(pr, cond, recs + shared, ["headline"], pops=True)
    ck = tmp_path / "ck"
    pins = {}
    for pin, p in HJ.PINS.items():
        prof = ck / pin / p["profile"]
        prof.parent.mkdir(parents=True)
        prof.write_text(json.dumps({"format": "scmdb-oracle-profile/1", "extra_imports": ["Hammer"],
                                    "extra_workspace": f"/sib/{pin}", "request_limit_s": 120,
                                    "options": {"premiseSelection.apiBaseUrl": "http://127.0.0.1:1"}}))
        pins[pin] = {**p, "scmd_bench": str(ck / pin)}
    monkeypatch.setattr(HJ, "PINS", pins)
    return pr, tmp_path / "jobs"


# ══ the candidate ══════════════════════════════════════════════════════════════════════════════
def test_the_candidate_is_the_arm_s_text_with_each_tag_s_own_keys():
    o5, o6 = _rec("OPEN", "v5e", "v5e_test1000"), _rec("OPEN", "v6b", "v6b_mathlib")
    b5, b6 = _rec("BASE", "v5e", "v5e_test1000"), _rec("BASE", "v6b", "v6b_mathlib")
    assert HJ.candidate("H-OPEN", o5, "primary") == HJ.candidate("H-OPEN", o6, "primary") == ":= by hammer"
    assert HJ.candidate("H-BASE", b6, "primary") == (
        ":= by hammer [Nat.add_zero, _root_.zero_add] {aesopPremises := 0, duperPremisesShort := 0, "
        "duperPremisesLong := 0, grindPremises := 0, smtPremises := 0}")
    assert HJ.candidate("H-BASE", b5, "primary") == (
        ":= by hammer [Nat.add_zero, _root_.zero_add] {aesopPremises := 0, duperPremises := 0, "
        "grindPremises := 0, smtPremises := 0}")
    assert HJ.candidate("H-OPEN", o6, "paper") == (
        ":= by hammer {wallclockTimeout := 300, solverShortTimeout := 10, solverLongTimeout := 10}")
    assert HJ.candidate("H-OPEN", o5, "paper") == ":= by hammer {wallclockTimeout := 300, solverTimeout := 10}"
    assert "duperPremises := 0, grindPremises := 0, smtPremises := 0, wallclockTimeout := 300, solverTimeout := 10" \
        in HJ.candidate("H-BASE", b5, "paper")


@pytest.mark.parametrize("statement", ["(x₀ : ℕ) : x₀ + 0 = x₀", "(x₀ : ℕ) (x₁ : ℕ := 0) : x₀ + x₁ = x₁ + x₀",
                                       "{x₀ : ℕ} :\n  let x₁ := x₀; x₁ = x₀"])
def test_the_reply_extracts_to_exactly_the_candidate(statement):
    for arm, cond in HJ.ARMS.items():
        r = _rec(cond, "v6b", "v6b_mathlib", statement=statement)
        text = HJ.candidate(arm, r, "primary")
        g = HJ.generation("H", r, text)
        assert C.extract_proof(g["reply"], r["name"], r["statement"]).text == text


# ══ build ══════════════════════════════════════════════════════════════════════════════════════
def test_build_writes_jobs_gold_controls_profiles_and_commands(root):
    pr, out = root
    doc = HJ.build(set_name="pilot", pins=["v5e", "v6b"], budget="primary", arms=["H-OPEN", "H-BASE"],
                   prompts=pr, out=out, jobs=2, base_scope="all")
    jobs = {j["id"]: j for j in doc["jobs"]}
    assert sorted(jobs) == ["H-BASE-v5e_test1000-BASE", "H-BASE-v6b_mathlib-BASE",
                            "H-OPEN-v5e_test1000-OPEN", "H-OPEN-v6b_mathlib-OPEN"]
    for j in jobs.values():
        draws = [json.loads(x) for x in Path(j["job"], "draws.jsonl").read_text().splitlines()]
        assert len(draws) == j["n_targets"] == 1 and draws[0]["draw"] == 0          # n = 1
        assert draws[0]["text"].startswith(":= by hammer")
        gold = [json.loads(x) for x in Path(j["gold"]["job"], "draws.jsonl").read_text().splitlines()]
        assert gold[0]["text"] == ":= Nat.add_zero x₀" and gold[0]["target"] == draws[0]["target"]
        argv = j["argv"]
        assert argv[:4] == ["systemd-run", "--user", "--scope", "--quiet"] and "MemoryMax=16G" in argv
        assert argv[argv.index("taskset") + 2] == "16-31"
        assert f"SCMDB_ORACLE_PROFILE={j['profile']}" in argv and f"TMPDIR={HJ.TMPDIR}" in argv
        assert argv[argv.index("--scmd-bench") + 1] == HJ.PINS[j["pin"]]["scmd_bench"]
        assert argv[argv.index("--citations") + 1] == ("off" if j["cond"] == "OPEN" else "on")
        assert argv[argv.index("--draws") + 1] == j["job"] and j["gold"]["argv"][j["gold"]["argv"].index("--draws")
                                                                                    + 1] == j["gold"]["job"]
        prof = json.loads(Path(j["profile"]).read_text())
        assert prof["request_limit_s"] == 65 and prof["capture_messages"] is True and prof["rerun_limited"] is True
        assert (j["server"] is not None) == (j["arm"] == "H-OPEN")
    b = json.loads(Path(jobs["H-BASE-v6b_mathlib-BASE"]["job"], "draws.jsonl").read_text())
    assert b["slot_consts"] == [11, 12] and b["base"] and b["load"] == [20261004, 0]
    man = json.loads(Path(jobs["H-BASE-v6b_mathlib-BASE"]["job"], "manifest.json").read_text())
    assert man["core"] == [5, None, 6] and man["x094"]["citations"] == "on" and man["x094"]["budget"] == "primary"
    assert json.loads((out / "commands-pilot-primary.json").read_text())["jobs"] == doc["jobs"]
    assert jobs["H-BASE-v6b_mathlib-BASE"]["base_scope"] == {"rule": "all"} and man["x094"]["hammer"]["base_scope"] == "all"


# ══ H-BASE's scope ═════════════════════════════════════════════════════════════════════════════
def _scope(tmp_path, pin, records, modules, names=(), more=None):
    """A Scope over a synthetic frozen workspace (Mathlib.X imports Mathlib.Y and Mathlib.W) and release
    (`modules`: constant id -> (module, range); `more`: id -> extra fields such as `name` / `is_reserved`;
    `names`: the `names.jsonl` rows, id = line + 1)."""
    ws = tmp_path / "ws"
    (ws / ".lake" / "build" / "ir" / "Mathlib").mkdir(parents=True, exist_ok=True)
    (ws / "lake-manifest.json").write_text(json.dumps({"packages": []}))
    (ws / ".lake" / "build" / "ir" / "Mathlib" / "X.setup.json").write_text(
        json.dumps({"importArts": {"Mathlib.Y": [], "Mathlib.W": []}}))
    rel = tmp_path / "rel"
    rel.mkdir(exist_ok=True)
    n = max(modules) + 1
    (rel / "constants.jsonl").write_text("".join(
        json.dumps({"id": i, "is_reserved": False, "module": modules.get(i, ("Mathlib.Unused", [0, 0, 0, 0]))[0],
                    "name": 1000 + i, "range": modules.get(i, ("", [0, 0, 0, 0]))[1], **(more or {}).get(i, {})})
        + "\n" for i in range(n)))
    (rel / "names.jsonl").write_text("".join(json.dumps(x) + "\n" for x in names))
    return HJ.Scope(pin, records, workspace=str(ws), release=str(rel), extra_closure={"Hammer", "Duper.Core"})


def test_the_env_scope_keeps_exactly_the_names_in_the_target_s_environment(tmp_path):
    base = [{"name": n, "c": c, "tier": t} for n, c, t in
            [("y_lemma", 11, "gold"), ("core_lemma", 12, "distractor"), ("duper_lemma", 13, "distractor"),
             ("above_lemma", 14, "context"), ("below_lemma", 15, "distractor"), ("far_lemma", 16, "distractor"),
             ("same_line_lemma", 17, "distractor")]]
    rec = {**_rec("BASE", "v6b", "v6b_mathlib", c=7), "base": base}
    sc = _scope(tmp_path, "v6b", [rec], {7: ("Mathlib.X", [40, 0, 44, 8]), 11: ("Mathlib.Y", [3, 0, 3, 9]),
                                         12: ("Init.Core", [1, 0, 1, 2]), 13: ("Duper.Core", [5, 0, 5, 1]),
                                         14: ("Mathlib.X", [12, 0, 15, 3]), 15: ("Mathlib.X", [50, 0, 51, 0]),
                                         16: ("Mathlib.Far", [1, 0, 2, 0]), 17: ("Mathlib.X", [40, 0, 40, 9])})
    assert [sc.why(rec, b) for b in base] == ["closure", "core", "extra", "above", "below", "outside", "below"]
    names, info = sc.given(rec)
    assert names == ["y_lemma", "core_lemma", "duper_lemma", "above_lemma"]          # BASE order kept
    assert info["dropped"] == ["below_lemma", "far_lemma", "same_line_lemma"] and info["gold_dropped"] == []
    assert info["n_base"] == 7 and info["n_given"] == 4
    assert HJ.candidate("H-BASE", rec, "primary", names).startswith(
        ":= by hammer [y_lemma, core_lemma, duper_lemma, above_lemma] {aesopPremises := 0")


def test_equation_lemmas_and_auxiliaries_are_judged_by_their_parent(tmp_path):
    """A reserved name (`eq_def`, `eq_N`: realized on demand, recorded rangeless in whichever module first
    asked) is in the environment when its definition is; so is a rangeless auxiliary (`_proof_N`, `_auto_N`)
    of the target's own module, whose parent is the declaration it was made for. The target's OWN auxiliary
    is not there before the target."""
    names = [[0, "s", "Y"], [1, "s", "eq_def"], [0, "s", "Far"], [3, "s", "eq_1"], [0, "s", "Above"],
             [5, "s", "_proof_1"], [0, "s", "Target"], [7, "s", "_auto_1"]]
    base = [{"name": n, "c": c, "tier": t} for n, c, t in
            [("Y.eq_def", 21, "gold"), ("Far.eq_1", 23, "distractor"), ("Above._proof_1", 24, "context"),
             ("Target._auto_1", 25, "context")]]
    rec = {**_rec("BASE", "v6b", "v6b_mathlib", c=7), "base": base}
    sc = _scope(tmp_path, "v6b", [rec],
                {7: ("Mathlib.X", [40, 0, 44, 8]), 14: ("Mathlib.X", [12, 0, 15, 3]), 20: ("Mathlib.Y", [3, 0, 3, 9]),
                 21: ("Mathlib.X", None), 22: ("Mathlib.Far", [1, 0, 1, 1]), 23: ("Mathlib.X", None),
                 24: ("Mathlib.X", None), 25: ("Mathlib.X", None)},
                names=names, more={20: {"name": 1}, 21: {"name": 2, "is_reserved": True}, 22: {"name": 3},
                                   23: {"name": 4, "is_reserved": True}, 14: {"name": 5}, 24: {"name": 6},
                                   7: {"name": 7}, 25: {"name": 8}})
    assert [sc.why(rec, b) for b in base] == ["reserved", "reserved_out", "aux_above", "below"]
    names_given, info = sc.given(rec)
    assert names_given == ["Y.eq_def", "Above._proof_1"] and info["gold_dropped"] == []


def test_build_under_env_lists_the_scoped_names_and_records_what_it_dropped(root, tmp_path):
    pr, out = root
    recs = [json.loads(x) for x in (pr / "sets" / "pilot-BASE.jsonl").read_text().splitlines()]
    r6 = next(r for r in recs if r["pin"] == "v6b")
    sc = _scope(tmp_path, "v6b", [r6], {8: ("Mathlib.X", [9, 0, 9, 5]), 11: ("Mathlib.Y", None),
                                        12: ("Mathlib.Far", None)})
    doc = HJ.build(set_name="pilot", pins=["v6b"], budget="primary", arms=["H-BASE"], prompts=pr, out=out,
                   scopes={"v6b": sc})
    (j,) = doc["jobs"]
    d = json.loads(Path(j["job"], "draws.jsonl").read_text())
    assert d["text"].startswith(":= by hammer [Nat.add_zero] {")                  # zero_add is out of scope
    assert d["slot_consts"] == [11, 12]                                           # the citation rule: all BASE
    rows = [json.loads(x) for x in Path(j["base_scope"]["file"]).read_text().splitlines()]
    assert rows == [{"target": r6["target"], "prompt_id": r6["prompt_id"], "pop": "v6b_mathlib", "rule": "env",
                     "n_base": 2, "n_given": 1, "why": {"closure": 1, "outside": 1}, "dropped": ["_root_.zero_add"],
                     "gold_dropped": []}]
    assert j["base_scope"]["n_given"] == 1 and j["base_scope"]["n_gold_dropped"] == 0
    assert doc["base_scope"] == "env"
    sc2 = _scope(tmp_path, "v6b", [r6], {8: ("Mathlib.X", None), 11: ("Mathlib.Far", None), 12: ("Mathlib.Far", None)})
    with pytest.raises(HJ.HammerError, match="no BASE name is in the target's environment"):
        HJ.build(set_name="pilot", pins=["v6b"], budget="primary", arms=["H-BASE"], prompts=pr, out=out / "b",
                 scopes={"v6b": sc2})


def test_the_paper_budget_raises_the_limit_and_keeps_to_the_headline_set(root):
    pr, out = root
    doc = HJ.build(set_name="headline", pins=["v6b"], budget="paper", arms=["H-OPEN"], prompts=pr, out=out)
    (j,) = doc["jobs"]
    assert j["label"] == "H-OPEN-paper" and j["request_limit_s"] == 360
    assert json.loads(Path(j["profile"]).read_text())["request_limit_s"] == 360
    with pytest.raises(HJ.HammerError, match="headline set only"):
        HJ.build(set_name="v6b_ns_euler", pins=["v6b"], budget="paper", arms=["H-OPEN"], prompts=pr, out=out)


def test_a_prompt_shared_by_both_pins_is_checked_at_each_pin_with_that_pin_s_text(root):
    """headline OPEN holds 284 statements identical at v5e and v6b as ONE prompt record (under v5e) with two
    occurrences: each pin's arm reads its own record of the target, through the population's file."""
    pr, out = root
    (shared,) = [r for r in (json.loads(x) for x in (pr / "sets" / "headline-OPEN.jsonl").read_text().splitlines())
                 if len(r["occurrences"]) == 2]
    assert shared["pin"] == "v5e" and {o[1] for o in shared["occurrences"]} == {"v5e", "v6b"}
    files: list = []
    recs = HJ.load_records(pr, "headline", ["OPEN"], ["v5e", "v6b"], files)
    assert sorted((r["pin"], r["target"]) for r in recs) == [("v5e", "Foo.bar"), ("v5e", "Foo.same"),
                                                             ("v6b", "Foo.baz"), ("v6b", "Foo.same")]
    assert sorted(files) == sorted(str(pr / x) for x in ("sets/headline-OPEN.jsonl", "v5e_test1000/OPEN.jsonl",
                                                         "v6b_mathlib/OPEN.jsonl"))
    doc = HJ.build(set_name="headline", pins=["v5e", "v6b"], budget="paper", arms=["H-OPEN"], prompts=pr, out=out)
    by_pin = {j["pin"]: j for j in doc["jobs"]}
    for pin, other in (("v5e", "Foo.bar"), ("v6b", "Foo.baz")):
        draws = {d["target"]: d for d in (json.loads(x) for x in Path(by_pin[pin]["job"], "draws.jsonl").read_text()
                                          .splitlines())}
        assert sorted(draws) == sorted([other, "Foo.same"]) and by_pin[pin]["n_targets"] == 2
        want = HJ.PAPER[HJ.PINS[pin]["tag"]]
        assert all(d["text"] == f":= by hammer {{{want}}}" for d in draws.values())
    with pytest.raises(HJ.HammerError, match="no record in their population"):
        (pr / "v6b_mathlib" / "OPEN.jsonl").write_text("")
        HJ.load_records(pr, "headline", ["OPEN"], ["v6b"])


def test_core_slices_are_refused(root):
    pr, out = root
    (pr / "v6b_init").mkdir()
    (pr / "v6b_init" / "OPEN.jsonl").write_text(json.dumps(_rec("OPEN", "v6b", "v6b_init")) + "\n")
    with pytest.raises(HJ.HammerError, match="imports_itself"):
        HJ.build(set_name="v6b_init", pins=["v6b"], budget="primary", arms=["H-OPEN"], prompts=pr, out=out)


def test_a_reply_that_would_not_extract_to_the_candidate_refuses():
    r = _rec("OPEN", "v6b", "v6b_mathlib")
    with pytest.raises(HJ.HammerError, match="extracts to"):
        HJ.generation("H", {**r, "name": "other_name_entirely", "statement": "x := y"}, ":= by hammer\ntheorem z")


# ══ "Try this" ═════════════════════════════════════════════════════════════════════════════════
TRY = ("Try this:\n\n  [apply]     apply Iff.intro\n    · intro a\n      duper [*, const] {preprocessing := full}\n"
       "    · intro a\n      subst a\n      simp_all only")
TRYS = "Try these:\n  [apply] grind only [!const_injective]\n  [apply] grind =>\n    instantiate only [!x]\n    cases #316e"


def test_try_this_scripts_are_read_as_lean_renders_them():
    assert HJ.try_this_scripts(TRY) == ["apply Iff.intro\n· intro a\n  duper [*, const] {preprocessing := full}\n"
                                        "· intro a\n  subst a\n  simp_all only"]
    # continuation lines are dedented to the script's own column: `grind =>` then its block at the same column,
    # which Lean takes as the block (scmd-bench x094_hammer_smoke re-checked every such script: 39/39 v6b,
    # 40/40 v5e `alpha`)
    assert HJ.try_this_scripts(TRYS) == ["grind only [!const_injective]", "grind =>\ninstantiate only [!x]\ncases #316e"]
    assert HJ.try_this_scripts("unsolved goals") == []


def test_trythis_rechecks_every_script_as_an_ordinary_candidate(root):
    pr, out = root
    doc = HJ.build(set_name="pilot", pins=["v6b"], budget="primary", arms=["H-OPEN"], prompts=pr, out=out)
    (j,) = doc["jobs"]
    d = json.loads(Path(j["job"], "draws.jsonl").read_text())
    side = [{"target": d["target"], "proof_sha": d["proof_sha"], "status": "alpha", "verdict": "accepted",
             "messages": [{"severity": "information", "text": TRY}, {"severity": "information", "text": TRYS},
                          {"severity": "information", "text": "Try this:\n  [apply] grind => sorry"},
                          {"severity": "warning", "text": "Try this: not information"}]}]
    Path(j["verdicts"] + ".messages.jsonl").write_text("".join(json.dumps(s) + "\n" for s in side))
    res = HJ.trythis(Path(j["job"]), prompts=pr, profile=Path(j["profile"]))
    assert res["scripts"] == {"ok": 3, "sorry": 1} and res["n_targets"] == 1
    draws = [json.loads(x) for x in Path(res["job"], "draws.jsonl").read_text().splitlines()]
    assert [x["draw"] for x in draws] == [0, 1, 2, 3]
    assert draws[0]["text"].startswith(":= by\n  apply Iff.intro\n  · intro a")
    assert draws[3]["text"] is None and draws[3]["decode_error"] == "extract:sorry"   # never reaches Lean
    assert res["argv"][res["argv"].index("--draws") + 1] == res["job"]
    assert f"SCMDB_ORACLE_PROFILE={j['profile']}" in res["argv"]


# ══ the self-bound ═════════════════════════════════════════════════════════════════════════════
def test_run_bounded_kills_the_whole_tree_and_exits_75(tmp_path):
    pidf = tmp_path / "grandchild.pid"
    code = ("import subprocess, os, time\n"
            "c = subprocess.Popen(['sleep', '600'], start_new_session=True)\n"
            f"open({str(pidf)!r}, 'w').write(str(c.pid))\n"
            "time.sleep(600)\n")
    t0 = time.time()
    rc = HJ.run_bounded([sys.executable, "-c", code], max_wall_s=2, grace_s=2, poll_s=0.2)
    assert rc == 75 and time.time() - t0 < 30
    pid = int(pidf.read_text())
    try:
        state = Path(f"/proc/{pid}/stat").read_text().split()[2]
    except OSError:
        state = "gone"
    assert state in ("gone", "Z")
    assert HJ.run_bounded([sys.executable, "-c", "raise SystemExit(3)"], max_wall_s=30, poll_s=0.1) == 3
