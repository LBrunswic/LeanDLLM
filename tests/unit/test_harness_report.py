"""The report generator cannot be lied to. This is S0's acceptance criterion.

Every commit in this repo links a module report. The whole scheme is worth nothing if a report can
be written, or edited, by hand — so these tests attack it: hand-edit a field, forge an attestation,
claim a tier that did not run, and assert each attempt is caught.

`status` is the field under attack. It must be COMPUTED from the raw session log and
`config/gates.toml`, never read from the file, and `green` must be unreachable unless every declared
capability actually executed. "Green on the laptop" must never be readable as "green".
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent.parent


def _load_scoreboard():
    """Import `tools/scoreboard.py` by path — `tools/` is deliberately not a package."""
    spec = importlib.util.spec_from_file_location("_scoreboard", REPO / "tools" / "scoreboard.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules["_scoreboard"] = mod
    spec.loader.exec_module(mod)
    return mod


sb = _load_scoreboard()


def _raw(*, tiers_executed, failed=0, xpassed=0, not_run=(), attestation=None):
    results = []
    for i in range(3):
        results.append({"nodeid": f"tests/unit/test_x.py::t{i}", "tier": "unit", "when": "call",
                        "outcome": "passed", "duration_s": 0.01, "xfail": False,
                        "gap_id": None, "longrepr": None})
    for i in range(failed):
        results.append({"nodeid": f"tests/unit/test_y.py::f{i}", "tier": "unit", "when": "call",
                        "outcome": "failed", "duration_s": 0.01, "xfail": False,
                        "gap_id": None, "longrepr": "assert 1 == 2"})
    for i in range(xpassed):
        results.append({"nodeid": f"tests/unit/test_z.py::x{i}", "tier": "unit", "when": "call",
                        "outcome": "passed", "duration_s": 0.01, "xfail": True,
                        "gap_id": "GAP-TOK-001", "longrepr": None})
    att = {"host": {"hostname": "testbox", "python": "3.13.7", "platform": "linux",
                    "tiers_declared": list(tiers_executed)}}
    if attestation:
        att.update(attestation)
    return {
        "report_schema": 1, "started_at": "2026-08-01T10:00:00Z", "duration_s": 1.0,
        "exitstatus": 1 if failed else 0, "git_sha": "a" * 40, "git_dirty": False,
        "pytest_argv": ["-q"], "tiers_declared": list(tiers_executed),
        "tiers_executed": list(tiers_executed), "attestation": att,
        "tier_seconds": {"unit": 1.0}, "budget_violations": [],
        "results": results, "not_run": list(not_run),
    }


def _build(raw, gate, **kw):
    return sb.build_report(stage="S0", module="M0", plan_item="test", raw=raw, gate=gate,
                           measurements=kw.get("measurements", []), gaps=kw.get("gaps", []),
                           prev_runs=kw.get("prev_runs", []))


LEAN_ATT = {"lean": {"repl_rev": "0cc6026", "repl_commit_expected": "0cc6026",
                     "mathlib_rev": "fabf563a", "import_wall_s": 13.78,
                     "canary_goal": "x : ℝ ⊢ 0 ≤ |x|"}}
CPU_ATT = {"cpu": {"fixture_sha256": {"tests/fixtures/schemas_golden.json": "ab" * 32}}}


# ══ status is computed ═══════════════════════════════════════════════════════════════════════════
def test_green_when_required_tiers_executed_and_nothing_failed():
    r = _build(_raw(tiers_executed=["unit"]), {"required_tiers": ["unit"]})
    assert r["status"] == sb.GREEN and r["status_reasons"] == []


def test_incomplete_when_a_required_tier_did_not_run():
    """The central honesty control. A laptop run cannot attest node1's tiers."""
    r = _build(_raw(tiers_executed=["unit"]), {"required_tiers": ["unit", "lean"]})
    assert r["status"] == sb.INCOMPLETE
    assert any("required tier" in x and "lean" in x for x in r["status_reasons"])


def test_red_when_a_test_failed():
    r = _build(_raw(tiers_executed=["unit"], failed=2), {"required_tiers": ["unit"]})
    assert r["status"] == sb.RED
    assert any("2 test(s) failed" in x for x in r["status_reasons"])


def test_red_takes_precedence_over_incomplete():
    """A failure plus a missing tier is RED. Reporting INCOMPLETE would understate it."""
    r = _build(_raw(tiers_executed=["unit"], failed=1), {"required_tiers": ["unit", "gpu"]})
    assert r["status"] == sb.RED


def test_xpass_is_red_because_a_fixed_gap_must_be_recorded():
    """xfail_strict means fixing a gap turns the suite red, which forces the report update.

    A gap you fixed but forgot to record is as bad as one you hid — the next reader still believes
    the gap is open.
    """
    r = _build(_raw(tiers_executed=["unit"], xpassed=1), {"required_tiers": ["unit"]})
    assert r["status"] == sb.RED
    assert any("XPASS" in x for x in r["status_reasons"])


def test_all_expands_to_every_tier():
    r = _build(_raw(tiers_executed=["unit", "cpu"]), {"required_tiers": ["all"]})
    assert r["status"] == sb.INCOMPLETE
    reasons = " ".join(r["status_reasons"])
    for tier in ("lean", "gpu", "gpu24", "measure"):
        assert tier in reasons


def test_missing_dep_in_a_required_tier_is_reported():
    nr = [{"nodeid": "tests/integration/test_lean.py::t", "tier": "lean",
           "reason_code": "missing-dep", "fault_domain": "infra"}]
    r = _build(_raw(tiers_executed=["unit", "lean"], not_run=nr, attestation=LEAN_ATT),
               {"required_tiers": ["unit", "lean"]})
    assert r["status"] == sb.INCOMPLETE
    assert any("missing dependency" in x for x in r["status_reasons"])


def test_tier_not_selected_is_recorded_but_does_not_block_a_non_required_tier():
    nr = [{"nodeid": "t::gpu", "tier": "gpu", "reason_code": "tier-not-selected",
           "fault_domain": "policy"}]
    r = _build(_raw(tiers_executed=["unit"], not_run=nr), {"required_tiers": ["unit"]})
    assert r["status"] == sb.GREEN
    assert r["tests"]["totals"]["not_run"] == 1, "it must still be visible in the report"


def test_failed_measurement_makes_the_stage_incomplete():
    m = [{"key": "tok.chars_per_token", "measured": 3.9, "target": 4.81, "tol": 0.005,
          "source": "§4", "verdict": "fail"}]
    r = _build(_raw(tiers_executed=["unit"]), {"required_tiers": ["unit"]}, measurements=m)
    assert r["status"] != sb.GREEN


# ══ attestation cannot be forged ══════════════════════════════════════════════════════════════════
def test_lean_tier_without_an_attestation_is_not_green():
    r = _build(_raw(tiers_executed=["unit", "lean"]), {"required_tiers": ["unit", "lean"]})
    assert r["status"] == sb.INCOMPLETE
    assert any("no attestation" in x for x in r["status_reasons"])


@pytest.mark.parametrize("wall", [0.0, 0.4, 900.0])
def test_implausible_import_time_is_rejected(wall):
    """The band rules out "no session at all", and nothing narrower.

    An earlier version demanded 5-90 s on the strength of a single 13.78 s cold-cache measurement,
    and it rejected the first real S1 report: warm, `import Mathlib` takes 1.94-2.66 s because the
    ~5.8 GB of oleans are mmapped and already resident. 200 s is likewise plausible on a cold cache
    under load, so the ceiling moved to 300.

    Wall time was never the strong evidence. `canary_goal` is — a real elaborator's rendering of a
    real goal, which cannot be typed in. That is asserted separately.
    """
    att = {"lean": {**LEAN_ATT["lean"], "import_wall_s": wall}}
    r = _build(_raw(tiers_executed=["unit", "lean"], attestation=att),
               {"required_tiers": ["unit", "lean"]})
    assert r["status"] == sb.INCOMPLETE
    assert any("import_wall_s" in x for x in r["status_reasons"])


def test_empty_canary_goal_is_rejected():
    """You cannot produce an elaborator goal string without an elaborator."""
    att = {"lean": {**LEAN_ATT["lean"], "canary_goal": "  "}}
    r = _build(_raw(tiers_executed=["unit", "lean"], attestation=att),
               {"required_tiers": ["unit", "lean"]})
    assert any("canary_goal" in x for x in r["status_reasons"])


def test_wrong_repl_revision_is_rejected():
    """`master` does not compile at v4.31.0, so a different revision is not the tested substrate."""
    att = {"lean": {**LEAN_ATT["lean"], "repl_rev": "deadbee"}}
    r = _build(_raw(tiers_executed=["unit", "lean"], attestation=att),
               {"required_tiers": ["unit", "lean"]})
    assert any("REPL revision" in x for x in r["status_reasons"])


def test_gpu24_on_a_small_card_is_rejected():
    """The laptop's 16 GB part cannot carry a throughput or peak-VRAM claim."""
    att = {"gpu": {"device_name": "NVIDIA GeForce RTX 4090 Laptop GPU", "vram_gb": 16.4,
                   "matmul_tflops_4096_bf16": 90.0}}
    r = _build(_raw(tiers_executed=["unit", "gpu24"], attestation=att),
               {"required_tiers": ["unit", "gpu24"]})
    assert r["status"] == sb.INCOMPLETE
    assert any("gpu24" in x and "GB card" in x for x in r["status_reasons"])


def test_cpu_tier_must_record_fixture_hashes():
    """A hand-edited fixture changes the attestation, so "tweaked until it passed" becomes visible."""
    r = _build(_raw(tiers_executed=["unit", "cpu"]), {"required_tiers": ["unit", "cpu"]})
    assert any("fixture sha256" in x for x in r["status_reasons"])
    ok = _build(_raw(tiers_executed=["unit", "cpu"], attestation=CPU_ATT),
                {"required_tiers": ["unit", "cpu"]})
    assert ok["status"] == sb.GREEN


# ══ verify catches tampering ══════════════════════════════════════════════════════════════════════
def _write(tmp_path, report):
    p = tmp_path / f"{report['stage']}-{report['module']}-{report['module_name']}.json"
    p.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    p.with_suffix(".md").write_text(sb.render_md(report), encoding="utf-8")
    return p


def test_verify_accepts_a_freshly_generated_report(tmp_path, monkeypatch):
    monkeypatch.setattr(sb, "REPORTS", tmp_path)
    r = _build(_raw(tiers_executed=["unit"]), {"required_tiers": ["unit"]})
    _write(tmp_path, r)
    sb.cmd_index(type("A", (), {})())
    assert sb.cmd_verify(type("A", (), {"path": str(tmp_path), "staged": False})()) == 0


def test_verify_rejects_an_edited_status(tmp_path, monkeypatch, capsys):
    """THE test. Flipping INCOMPLETE to green by hand must fail."""
    monkeypatch.setattr(sb, "REPORTS", tmp_path)
    r = _build(_raw(tiers_executed=["unit"]), {"required_tiers": ["unit", "lean"]})
    assert r["status"] == sb.INCOMPLETE
    p = _write(tmp_path, r)
    obj = json.loads(p.read_text(encoding="utf-8"))
    obj["status"] = sb.GREEN
    obj["status_reasons"] = []
    p.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    assert sb.cmd_verify(type("A", (), {"path": str(tmp_path), "staged": False})()) == 1
    out = capsys.readouterr().out
    assert "FAIL" in out
    # The evidence_id check fires first, which is the strongest signal: the bytes changed at all.
    assert "evidence_id" in out or "status is computed" in out


def test_verify_rejects_an_edited_test_count(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(sb, "REPORTS", tmp_path)
    r = _build(_raw(tiers_executed=["unit"], failed=1), {"required_tiers": ["unit"]})
    p = _write(tmp_path, r)
    obj = json.loads(p.read_text(encoding="utf-8"))
    obj["tests"]["totals"]["failed"] = 0
    p.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    assert sb.cmd_verify(type("A", (), {"path": str(tmp_path), "staged": False})()) == 1
    assert "FAIL" in capsys.readouterr().out


def test_verify_rejects_an_edited_markdown(tmp_path, monkeypatch, capsys):
    """The .md is a rendering, not a document. Editing it is editing the evidence."""
    monkeypatch.setattr(sb, "REPORTS", tmp_path)
    r = _build(_raw(tiers_executed=["unit"]), {"required_tiers": ["unit", "lean"]})
    p = _write(tmp_path, r)
    md = p.with_suffix(".md")
    md.write_text(md.read_text(encoding="utf-8").replace("INCOMPLETE", "green"), encoding="utf-8")
    assert sb.cmd_verify(type("A", (), {"path": str(tmp_path), "staged": False})()) == 1
    assert "does not match a re-render" in capsys.readouterr().out


def test_verify_rejects_a_recomputed_evidence_id_mismatch(tmp_path, monkeypatch):
    monkeypatch.setattr(sb, "REPORTS", tmp_path)
    r = _build(_raw(tiers_executed=["unit"]), {"required_tiers": ["unit"]})
    r["evidence_id"] = "0" * 16
    p = _write(tmp_path, r)
    assert p.exists()
    assert sb.cmd_verify(type("A", (), {"path": str(tmp_path), "staged": False})()) == 1


def test_verify_recomputes_from_the_embedded_gate_not_todays_gates_toml(tmp_path, monkeypatch,
                                                                       capsys):
    """A tightened gate must not make old reports look forged.

    The embedded gate is covered by `evidence_id`, so recomputing against it still catches a
    hand-edited status. Recomputing against the *current* `gates.toml` instead would fail every
    previously-committed report the moment a threshold legitimately moves — routing "the gate
    changed" and "the status was forged" through one channel, which makes both unreadable.
    """
    monkeypatch.setattr(sb, "REPORTS", tmp_path)
    # S0's real gate requires only `unit`; this report was generated against a stricter one.
    r = _build(_raw(tiers_executed=["unit"]), {"required_tiers": ["unit", "lean"], "title": "T"})
    assert r["status"] == sb.INCOMPLETE
    _write(tmp_path, r)
    sb.cmd_index(type("A", (), {})())
    assert sb.cmd_verify(type("A", (), {"path": str(tmp_path), "staged": False})()) == 0
    out = capsys.readouterr().out
    assert "ok " in out and "INCOMPLETE" in out
    # ...and the drift is surfaced as a distinct warning, because an obsolete report needs a re-run.
    assert "stale gate" in out and "required_tiers" in out


def test_gate_drift_is_detected_and_described():
    r = _build(_raw(tiers_executed=["unit"]),
               {"required_tiers": ["unit", "lean"], "thresholds": {"foo": 1.0}})
    drift = sb._gate_drift(r)
    assert "required_tiers" in drift
    assert "foo" in drift


def test_no_gate_drift_when_the_report_matches_gates_toml(gates):
    r = _build(_raw(tiers_executed=["unit"]), gates["S0"])
    assert sb._gate_drift(r) == ""


def test_verify_detects_a_stale_scoreboard(tmp_path, monkeypatch, capsys):
    """Otherwise the index silently drifts from the reports it indexes."""
    monkeypatch.setattr(sb, "REPORTS", tmp_path)
    r = _build(_raw(tiers_executed=["unit"]), {"required_tiers": ["unit"]})
    _write(tmp_path, r)
    (tmp_path / "SCOREBOARD.md").write_text("# SCOREBOARD\n\nstale\n", encoding="utf-8")
    assert sb.cmd_verify(type("A", (), {"path": str(tmp_path), "staged": False})()) == 1
    assert "stale" in capsys.readouterr().out


def test_verify_tolerates_an_empty_reports_directory(tmp_path):
    """S0 commits before any stage report exists; pre-commit must not block on that."""
    assert sb.cmd_verify(type("A", (), {"path": str(tmp_path), "staged": True})()) == 0


# ══ rendering is deterministic ════════════════════════════════════════════════════════════════════
def test_render_is_byte_stable():
    """Committed reports must not churn, or `git log -p` stops being a usable audit trail."""
    r = _build(_raw(tiers_executed=["unit"]), {"required_tiers": ["unit"]})
    assert sb.render_md(r) == sb.render_md(r)


def test_render_surfaces_the_status_and_the_gate_text():
    gate = {"required_tiers": ["unit", "lean"], "title": "T",
            "do_not_proceed_if": "a timeout is classified as not-clean"}
    r = _build(_raw(tiers_executed=["unit"]), gate)
    md = sb.render_md(r)
    assert "**Status: INCOMPLETE**" in md
    assert "## Why not green" in md
    assert "a timeout is classified as not-clean" in md
    assert "not-run test is never a pass" not in md or "Not run" in md


def test_render_explains_a_dirty_tree_rather_than_crying_wolf():
    """A stage report is generated before the commit that carries it, so dirty is the normal case.

    Flagging it as a warning on every stage would train the reader to ignore the flag — and the
    place a dirty tree genuinely invalidates a result is a *training* run, where the numbers would
    be attributable to no commit. That refusal lives in `scmd.train`, not here.
    """
    raw = _raw(tiers_executed=["unit"])
    raw["git_dirty"] = True
    md = sb.render_md(_build(raw, {"required_tiers": ["unit"]}))
    assert "Tree was dirty at generation time" in md
    assert "Expected for a stage report" in md
    assert "training* run refuses a dirty" in md
    # `git_head` names the parent, and the report must say so rather than imply it is self-describing.
    assert "parent of the commit carrying this report" in md
    clean = _build(_raw(tiers_executed=["unit"]), {"required_tiers": ["unit"]})
    assert "Tree was dirty" not in sb.render_md(clean)


def test_multi_host_attestation_keeps_both_runs():
    """A stage may legitimately be attested by the laptop (unit/cpu/lean) plus node1 (gpu24)."""
    laptop = _build(_raw(tiers_executed=["unit", "cpu"], attestation=CPU_ATT),
                    {"required_tiers": ["unit", "cpu", "gpu24"]})
    node1_raw = _raw(tiers_executed=["unit", "gpu24"],
                     attestation={"gpu": {"device_name": "NVIDIA GeForce RTX 4090",
                                          "vram_gb": 24.5,
                                          "matmul_tflops_4096_bf16": 151.0}})
    node1_raw["attestation"]["host"]["hostname"] = "node1"
    merged = sb.build_report(stage="S0", module="M0", plan_item="t", raw=node1_raw,
                             gate={"required_tiers": ["unit", "cpu", "gpu24"]},
                             measurements=[], gaps=[],
                             prev_runs=laptop["provenance"]["runs"])
    hosts = {r["host"] for r in merged["provenance"]["runs"]}
    assert hosts == {"testbox", "node1"}
    # cpu executed on the laptop, gpu24 on node1 — together they satisfy the gate.
    assert merged["status"] == sb.GREEN


def test_re_running_on_the_same_host_replaces_rather_than_duplicates():
    first = _build(_raw(tiers_executed=["unit"]), {"required_tiers": ["unit"]})
    second = sb.build_report(stage="S0", module="M0", plan_item="t",
                             raw=_raw(tiers_executed=["unit", "cpu"], attestation=CPU_ATT),
                             gate={"required_tiers": ["unit"]}, measurements=[], gaps=[],
                             prev_runs=first["provenance"]["runs"])
    assert len(second["provenance"]["runs"]) == 1
    assert second["provenance"]["runs"][0]["tiers_executed"] == ["unit", "cpu"]


# ══ gates.toml is well-formed ═════════════════════════════════════════════════════════════════════
def test_every_gate_declares_required_tiers_and_a_stop_condition(gates):
    """A stage with no `do_not_proceed_if` has no gate — it has a wish."""
    stages = [k for k in gates if k != "schema_version"]
    assert stages, "config/gates.toml declares no stages"
    known = {"unit", "cpu", "lean", "gpu", "gpu24", "measure", "all"}
    for s in stages:
        g = gates[s]
        assert g.get("required_tiers"), f"{s}: no required_tiers"
        assert set(g["required_tiers"]) <= known, f"{s}: unknown tier in {g['required_tiers']}"
        assert g.get("do_not_proceed_if", "").strip(), f"{s}: no do_not_proceed_if"
        assert g.get("module"), f"{s}: no module"
        assert g["module"] in sb.MODULE_NAMES, f"{s}: unknown module {g['module']!r}"


def test_every_stop_condition_names_a_live_instrument(gates):
    """Every `do_not_proceed_if` must name, in backticks, at least one instrument that exists:
    a key in that stage's own `[thresholds]`, or a test function defined under `tests/`.

    WR-38, and why the convention is worth a test: nothing evaluates `do_not_proceed_if` —
    `tools/scoreboard.py` copies the string into the report and renders it as a blockquote, and
    enforcement is by convention only, a clause binding exactly where someone separately wrote a
    matching threshold key or test. Where the mirroring was done it worked (S8's slot-uniformity
    clause is genuinely backed by `slot_chi2_max`); where it was not, S7's clause was amended to
    "FOUR-sidedly" while the bank ran three-sided, nothing that reads the clause changed, and S8
    computed green past it. This is the cheaper honest option from that finding's `Close by`: a
    clause amended without an instrument now turns the suite red, because the amended text either
    names its new instrument or names nothing resolvable. Full machine evaluation — each clause
    decomposed into named keys that `compute_status` checks, so a tripped clause lands in
    `status_reasons` — remains the stronger future option; this test is the floor, not the
    ceiling.
    """
    import re

    test_names: set[str] = set()
    for p in (REPO / "tests").rglob("test_*.py"):
        test_names |= set(re.findall(r"^def (test_\w+)\(",
                                     p.read_text(encoding="utf-8"), re.MULTILINE))
    assert test_names, "no test functions found under tests/ — the resolver itself is broken"
    stages = [k for k in gates if k != "schema_version"]
    for s in stages:
        clause = gates[s]["do_not_proceed_if"]
        named = re.findall(r"`([A-Za-z_][A-Za-z0-9_]*)`", clause)
        keys = set(gates[s].get("thresholds", {}))
        live = [n for n in named if n in keys or n in test_names]
        assert live, (
            f"{s}: do_not_proceed_if names no live instrument — no backtick-quoted identifier "
            f"resolves to a [{s}.thresholds] key or to a test function under tests/. "
            f"Backticked identifiers found: {named or 'none'}. A clause with no instrument is a "
            f"wish (WR-38)."
        )


def test_the_r4_gate_encodes_all_four_conditions(gates):
    """R4 kills the project, so its rule must be pre-registered in full rather than decided later."""
    t = gates["S17"]["thresholds"]
    # (1) deps-removed collapse — checked FIRST, because if it fails the comparison is meaningless
    assert t["deps_removed_ratio_max"] == 0.20
    assert t["deps_removed_abs_pp_max"] == 5.0
    # (2) paired significance AND a pre-registered effect size
    assert t["mcnemar_p_max"] == 0.01
    assert t["pass1_gap_pp_min"] == 2.0
    # (3) not worse on the sharpest split
    assert t["novel_premises_gap_pp_min"] == 0.0
    # (4) the remaining §9 ablations
    assert t["shuffle_identical_frac_min"] == 0.995
    assert t["opaque_rel_drop_max"] == 0.25
    # §9: n > k, and never an unbiased pass@32 at n = k
    assert t["n_samples"] == 64 and t["n_theorems_min"] >= 1000
    assert "fixed-order AR" in gates["S17"]["do_not_proceed_if"]


def test_gate_thresholds_reference_the_measured_values(gates):
    """A threshold that drifts from the `[m]` figure it encodes is worse than no threshold."""
    from scmd.common.schemas import measured
    assert gates["S2"]["thresholds"]["parsed_blocks_min"] == measured("corpus.parsed_blocks")
    # S2's header floor references the CORRECTED baseline, not the published one. `[m]` figures are
    # never altered, so `corpus.theorem_headers` still holds 183,683 and the correction is a new row:
    # 248 of the baseline's matches are inside Lean's nesting block comments. The threshold and the
    # figure it encodes must still agree, which is what this test is for.
    assert gates["S2"]["thresholds"]["theorem_headers_min"] == \
        measured("corpus.theorem_headers_v1_uncommented")
    assert measured("corpus.theorem_headers") == 183683, "the published [m] figure is never altered"
    # 248 of the baseline's matches are inside comments, measured over all 8,169 files: the
    # same-shaped regex gives 183,730 raw and 183,482 uncommented. The published 183,683 sits between
    # them and its residual +47 against our raw reproduction is unattributed — the original script is
    # not in this repo — so the arithmetic here is between the two figures WE measured.
    assert measured("corpus.theorem_headers_v2") > measured("corpus.theorem_headers_v1_uncommented")
    assert measured("corpus.theorem_headers_v2") - \
        measured("corpus.theorem_headers_v1_uncommented") == 42
    assert gates["S4"]["thresholds"]["legacy_chars_per_token"] == \
        pytest.approx(measured("tok.legacy_chars_per_token"))
    assert gates["S3"]["thresholds"]["k64_coverage_v2_min"] == \
        pytest.approx(measured("deps.k64_coverage_v1"))
    assert gates["S11"]["thresholds"]["steps_per_epoch"] == measured("sched.steps_per_epoch")
    assert gates["S11"]["thresholds"]["total_steps"] == measured("sched.total_steps")
    assert gates["S9"]["thresholds"]["pilot_params_m"] == pytest.approx(47.0)
    assert gates["S16"]["thresholds"]["epochs_per_day"] == \
        pytest.approx(measured("model.pilot_epochs_per_day"))
    assert gates["S18"]["thresholds"]["epochs_per_day"] == \
        pytest.approx(measured("model.main_epochs_per_day"))


def test_a_declared_measurement_that_was_never_taken_blocks_green():
    """Found while emitting S2: every test passed, the corpus-wide extraction had not run, and the
    report went green anyway. A stage that produces none of the numbers gates.toml says it exists to
    produce is INCOMPLETE, not green."""
    gate = {"required_tiers": ["unit"],
            "required_measurements": ["corpus.parsed_blocks_v2", "corpus.declarations_v2"]}
    r = _build(_raw(tiers_executed=["unit"]), gate)
    assert r["status"] == sb.INCOMPLETE
    assert any("not reported" in x and "corpus.parsed_blocks_v2" in x for x in r["status_reasons"])

    supplied = [{"key": "corpus.parsed_blocks_v2", "measured": 182250, "verdict": "pass"},
                {"key": "corpus.declarations_v2", "measured": 221262, "verdict": "pass"}]
    ok = _build(_raw(tiers_executed=["unit"]), gate, measurements=supplied)
    assert ok["status"] == sb.GREEN


def test_every_gate_with_required_measurements_is_satisfiable(gates):
    """A gate demanding a measurement no code produces would make its stage permanently INCOMPLETE."""
    stages = [k for k in gates if k != "schema_version"]
    for s in stages:
        keys = gates[s].get("required_measurements", [])
        assert all(isinstance(k, str) and "." in k for k in keys), \
            f"{s}: measurement keys should be dotted, got {keys}"
