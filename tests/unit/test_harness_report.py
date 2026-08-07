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
import re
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
                           prev_runs=kw.get("prev_runs", []),
                           superseded=kw.get("superseded"))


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


MEASURE_ATT = {"measure": {"host": "testbox",
                           "artifact_sha256": {"/data/scmd/corpus/deps_v3/deps.jsonl": "cd" * 32}}}


def test_measure_tier_must_record_artifact_hashes_at_schema_2():
    """WR-30: the corpus-scale figures were recorded only as an authored `[host]` marker inside a
    source string. From REPORT_SCHEMA 2, a `measure` run must hash the $data_root artifacts it
    read — the `cpu` tier's fixture pattern applied to data — and an empty map is refused too."""
    r = _build(_raw(tiers_executed=["unit", "measure"]), {"required_tiers": ["unit", "measure"]})
    assert r["report_schema"] >= 2
    assert r["status"] == sb.INCOMPLETE
    assert any("artifact sha256" in x for x in r["status_reasons"])
    empty = {"measure": {"host": "testbox", "artifact_sha256": {}}}
    r2 = _build(_raw(tiers_executed=["unit", "measure"], attestation=empty),
                {"required_tiers": ["unit", "measure"]})
    assert r2["status"] == sb.INCOMPLETE
    ok = _build(_raw(tiers_executed=["unit", "measure"], attestation=MEASURE_ATT),
                {"required_tiers": ["unit", "measure"]})
    assert ok["status"] == sb.GREEN
    assert "1 $data_root artifact(s) hashed on testbox" in sb.render_md(ok)


def test_schema_1_reports_predate_the_measure_attestation_contract():
    """S4, S5 and S6 executed `measure` before the contract existed. Enforcing today's requirement
    against their committed reports would flip green evidence to INCOMPLETE under `verify` — the
    cascade the embedded-gate rule exists to prevent — so the check is gated on the report's own
    schema version, which the evidence_id covers."""
    r = _build(_raw(tiers_executed=["unit", "measure"]), {"required_tiers": ["unit", "measure"]})
    r["report_schema"] = 1
    status, reasons = sb.compute_status(r, {"required_tiers": ["unit", "measure"]})
    assert status == sb.GREEN and reasons == []


def test_note_artifact_hashes_the_bytes_and_caches_by_path(tmp_path):
    import conftest as _c
    from scmd.common.ids import sha256_file
    s = _c._Session()
    p = tmp_path / "SUMMARY.json"
    p.write_text('{"n": 1}', encoding="utf-8")
    s.note_artifact(p)
    s.note_artifact(p)
    assert s.artifact_shas == {str(p): sha256_file(p)}


# ══ an inherited pre-contract run is historical evidence, not a violation ═════════════════════════
# The S5 re-emission shape, WR-31's blocker: the committed S5 report is schema 1 — one hyperlolipop
# run whose `measure` executed before WR-30's contract existed, so it carries no `measure`
# attestation at all. A re-emission from node1 keeps that run (newest per host) and stamps the
# report REPORT_SCHEMA (2); without the `historical` marker the inherited run is held to a
# requirement younger than the run itself, and the stage is PERMANENTLY INCOMPLETE from any other
# host — the exact category the schema gate's own comment says it exempts. The marker is attached
# at carry-forward time from the previous report's committed schema, never to the current
# emission's run, so "this emission failed to attest" still blocks green.

PREV_S5_RUN = {
    "host": "hyperlolipop", "python": "3.13.7", "platform": "linux",
    "tiers_declared": ["unit", "cpu", "lean", "measure"],
    "tiers_executed": ["unit", "cpu", "lean", "measure"],
    "attestation": {"host": {"hostname": "hyperlolipop"}, **CPU_ATT, **LEAN_ATT},  # no `measure`
    "pytest_argv": ["-q"], "duration_s": 1467.0, "started_at": "2026-07-31T19:25:12Z",
}
S5_GATE = {"required_tiers": ["unit", "cpu", "lean", "measure"]}


def _reemit_from_node1(attestation, prev_report_schema=1):
    node1 = _raw(tiers_executed=["unit", "measure"], attestation=attestation)
    node1["attestation"]["host"]["hostname"] = "node1"
    return sb.build_report(stage="S5", module="M4", plan_item="t", raw=node1, gate=S5_GATE,
                           measurements=[], gaps=[], prev_runs=[dict(PREV_S5_RUN)],
                           prev_report_schema=prev_report_schema)


def test_an_inherited_pre_schema2_run_is_marked_historical_and_does_not_block_green():
    r = _reemit_from_node1(MEASURE_ATT)
    assert r["report_schema"] >= 2
    inherited = next(run for run in r["provenance"]["runs"] if run["host"] == "hyperlolipop")
    assert inherited["historical"]["inherited_from_report_schema"] == 1
    assert r["status"] == sb.GREEN and r["status_reasons"] == []


def test_a_current_run_missing_measure_attestation_still_blocks_beside_a_historical_one():
    """The exemption must not leak. The marker is attached only to carried-forward runs, so the
    emission's own unattested `measure` run blocks green exactly as it did before the marker
    existed — an inherited historical run standing next to it changes nothing."""
    r = _reemit_from_node1(None)  # node1 ran `measure` and recorded no artifact hashes
    current = next(run for run in r["provenance"]["runs"] if run["host"] == "node1")
    assert "historical" not in current
    assert r["status"] == sb.INCOMPLETE
    assert any("artifact sha256" in x for x in r["status_reasons"])


def test_a_contemporary_inherited_run_gets_no_marker_and_no_exemption():
    """Inheriting from a schema-2 report marks nothing: those runs faced the contract when their
    own report was emitted, so an unattested one among them is a real violation, not history."""
    r = _reemit_from_node1(MEASURE_ATT, prev_report_schema=2)
    inherited = next(run for run in r["provenance"]["runs"] if run["host"] == "hyperlolipop")
    assert "historical" not in inherited
    assert r["status"] == sb.INCOMPLETE
    assert any("artifact sha256" in x for x in r["status_reasons"])


def test_the_historical_marker_is_visible_in_the_emitted_json_and_rendered_md():
    """An auditor reading either artifact must see WHICH runs are exempt — the marker is a field
    in the report json (covered by evidence_id, so a hand-added one fails `verify`) and a line in
    the .md; a report without one renders no trace of it, so committed reports are byte-stable."""
    r = _reemit_from_node1(MEASURE_ATT)
    emitted = json.loads(json.dumps(r))  # the report exactly as cmd_emit serialises it
    inherited = next(run for run in emitted["provenance"]["runs"]
                     if run["host"] == "hyperlolipop")
    assert inherited["historical"]["inherited_from_report_schema"] == 1
    assert "WR-30" in inherited["historical"]["reason"]
    md = sb.render_md(r)
    assert "**historical run** (inherited from a schema-1 report)" in md
    plain = _build(_raw(tiers_executed=["unit"]), {"required_tiers": ["unit"]})
    assert "historical" not in sb.render_md(plain)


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


def test_every_s17_row_that_is_not_gated_says_so_in_its_own_name(gates):
    """The gated set of `[S17.thresholds]` is pinned, so a report-only row cannot become a bar.

    `[S17]` has accumulated eleven contract and report-only rows since 2026-08-05 — three payload
    integrity contracts, two stratification contracts, the sampler and R10 disclosures, the gate's
    own power companions, and the three ambient-floor rows added 2026-08-07 — and until now **not
    one of them was asserted anywhere**: `grep` for their names across `tests/`, `scmd/` and
    `tools/` returned only comments. That is the same shape as WR-74 one register along, and it
    matters most here, on the one block that decides the project.

    THE CHECK IS THE EXACT GATED LIST, not the report-only ones, and the asymmetry is the point.
    Adding a report-only row is cheap and should stay cheap; PROMOTING one to a bar, or slipping a
    new bar in beside them, has to edit this list in the same commit — which is what makes it a
    pre-registration change rather than a line in a config. Copied from
    `tests/unit/test_measure_slot_closure.py`, which does the same for `[S7c]`.
    """
    t = gates["S17"]["thresholds"]
    gated = sorted(k for k in t if not k.endswith("_report_only"))
    assert gated == [
        "denoise_steps", "deps_removed_abs_pp_max", "deps_removed_ratio_max", "gate_mde_pp_alpha",
        "gate_mde_pp_power", "mcnemar_p_max", "n_samples", "n_theorems_min",
        "novel_premises_gap_pp_min", "opaque_rel_drop_max", "pass1_gap_pp_min",
        "pass1_payload_append_once", "pass1_payload_per_target_counts",
        "pass1_payload_records_seed", "pass1_stratify_by_gold_count",
        "pass1_stratify_by_no_deps_record", "repair_rounds_headline", "shuffle_identical_frac_min",
    ], gated
    # Every BOOLEAN `*_report_only` row is a declaration that something WILL be reported, so `false`
    # is not a milder `true` — it is the row silently retracted. Two of the ten are numeric instead:
    # they are report-only ANCHORS (a corpus fraction the report must reproduce), and a value there
    # is the whole content of the row rather than a switch.
    report_only = {k: v for k, v in t.items() if k.endswith("_report_only")}
    assert len(report_only) == 10
    flags = {k: v for k, v in report_only.items() if isinstance(v, bool)}
    anchors = {k: v for k, v in report_only.items() if not isinstance(v, bool)}
    assert all(v is True for v in flags.values()), flags
    assert anchors == {"pass1_zero_gold_frac_report_only": 0.3150,
                       "pass1_no_deps_record_corpus_frac_report_only": 0.0722}, anchors
    # The three ambient-floor rows, pre-registered 2026-08-07 before either R4 arm's paired number
    # exists. GAP-M7-007 and `doc/pass1-audit.md` carry what they are read against.
    assert {"pass1_ambient_baseline_report_only", "pass1_ambient_complement_report_only",
            "pass1_model_minus_ambient_report_only"} <= set(report_only)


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
    # Re-pointed at the `_p4` rows when `[S16]`/`[S18]` were re-pinned at `Lp = 80` (WR-53), and at
    # the `_adopted` rows on 2026-08-04 when `[perf].compile_model` and `[perf].flex_cross_attention`
    # were defaulted ON. Both earlier sets are still in `MEASURED` — the `Lp = 32` rows assert §5.4's
    # committed table and the `_p4` rows the unoptimised path at `Lp = 80`, and neither was edited.
    # What this pair checks is unchanged: a gate pin and the measurement it came from cannot drift
    # apart, so it follows the pin to whichever set the pin now comes from.
    assert gates["S16"]["thresholds"]["epochs_per_day"] == \
        pytest.approx(measured("model.pilot_epochs_per_day_split"))
    # And the superseded sets are still THERE, un-edited. A re-pin that quietly deleted the figure it
    # superseded would leave the old published headline with no provenance at all.
    assert measured("model.pilot_epochs_per_day_adopted") == 63.57
    assert measured("model.pilot_epochs_per_day_p4") == 42.0
    assert measured("model.pilot_epochs_per_day") == 111.8
    # And the fourth set is the third divided by the split's own ratio — asserted rather than
    # restated, so a typo in either row is a red test instead of a plausible number.
    assert measured("model.pilot_epochs_per_day_split") == pytest.approx(
        measured("model.pilot_epochs_per_day_adopted") * 192_836 / 168_807, abs=0.01)
    assert measured("model.main_epochs_per_day_split") == pytest.approx(
        measured("model.main_epochs_per_day_adopted") * 192_836 / 168_807, abs=0.01)
    assert gates["S18"]["thresholds"]["epochs_per_day"] == \
        pytest.approx(measured("model.main_epochs_per_day_split"))
    # The VRAM caps are the same measurements plus the project's standing +10% rule, which is what
    # makes them pins rather than measurements. Asserting the rule keeps the arithmetic honest: a
    # cap edited without its measurement, or a measurement re-taken without its cap, goes red here.
    # `[S16]`'s cap follows the split the RUN uses, not the split the pin was first taken at:
    # `configs/pilot40m.toml` launches micro-16 (§8.1's 16 x 4, GAP-M5-006) and the micro-16 figure
    # became an `[m]` on 2026-08-04, which discharged the instruction that block had been carrying
    # since it was written — "the commit that runs them is the commit that tightens this row"
    # (WORK_REVIEW WR-66). `[S18]` stays on its tier's own measurement because main ships micro-8,
    # which is exactly what its row was measured at.
    assert gates["S16"]["thresholds"]["peak_vram_gb_max"] == \
        pytest.approx(measured("model.pilot_micro16_peak_vram_gb_adopted") * 1.10, rel=1e-4)
    # The micro-32 cap it superseded is still derivable from its own un-edited measurement, which is
    # what makes the move a re-pin rather than a loss of provenance.
    assert measured("model.pilot_peak_vram_gb_adopted") * 1.10 == pytest.approx(22.318, rel=1e-4)
    assert gates["S18"]["thresholds"]["peak_vram_gb_max"] == \
        pytest.approx(measured("model.main_peak_vram_gb_adopted") * 1.10, rel=1e-4)
    # `epochs_per_day` is [d], and this is the derivation, spelled out rather than trusted. It is the
    # step that turns a faster kernel into a calendar, and getting it wrong is how a run is
    # authorised against a schedule it cannot keep. `n_examples` is corpus_v2's; the micro-batch is
    # each tier's OWN config split, which is the thing the ladder stopped agreeing with once
    # `compile` freed 1.66 GB.
    # **THE DENOMINATOR IS THE TRAINABLE COUNT, NOT THE SHARD'S**, since GAP-RUNS-004 landed the
    # three-way train-side hold-out on 2026-08-05: an epoch is 168,807 rows and both pins moved by
    # the ratio and by nothing else. Keeping 192,836 here would have made this check pass for a
    # schedule the runs no longer keep — which is the failure the whole derivation exists to catch,
    # arriving from the one direction nobody was watching.
    n_shard, n = 192836, 168807
    for pin, ms_key, micro in (("S16", "model.pilot_step_ms_adopted", 32),
                               ("S18", "model.main_step_ms_adopted", 8)):
        derived = 86400 * micro / (measured(ms_key) / 1000 * n)
        assert gates[pin]["thresholds"]["epochs_per_day"] == pytest.approx(derived, rel=2e-4), (
            f"{pin}.epochs_per_day does not re-derive from {ms_key} at micro-{micro} over the "
            f"{n} trainable rows")
        # And the WHOLE-SHARD figure still re-derives from the same ms/step, which is what says the
        # move was arithmetic on the denominator rather than a new claim about throughput.
        assert 86400 * micro / (measured(ms_key) / 1000 * n_shard) == pytest.approx(
            measured(ms_key.replace("step_ms", "epochs_per_day")), rel=2e-4)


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


# ══ a re-emitted report says so, in the report ════════════════════════════════════════════════════
# WR-32: S5's retrain re-emitted the S4 report, and a reader following the S4 stage commit's
# trailer found an evidence_id and a test count that resolve to nothing, with the explanation two
# commits away. The `superseded` field is OPTIONAL and rendered only when present, so every
# committed report without it re-renders byte-identically.

def test_superseded_note_renders_only_when_present():
    plain = _build(_raw(tiers_executed=["unit"]), {"required_tiers": ["unit"]})
    assert "Superseded" not in sb.render_md(plain)
    noted = _build(_raw(tiers_executed=["unit"]), {"required_tiers": ["unit"]},
                   superseded={"commit": "2bfe6c5", "reason": "artifacts retrained at S5"})
    md = sb.render_md(noted)
    assert "**Superseded by re-emission at `2bfe6c5`** — artifacts retrained at S5" in md
    assert noted["status"] == plain["status"], "the note is provenance, not evidence"
    assert noted["evidence_id"] != plain["evidence_id"], "the hash must cover the note"


def test_supersede_subcommand_rewrites_in_place_and_verify_accepts(tmp_path, monkeypatch):
    monkeypatch.setattr(sb, "REPORTS", tmp_path)
    r = _build(_raw(tiers_executed=["unit"]), {"required_tiers": ["unit"]})
    p = _write(tmp_path, r)
    sb.cmd_index(type("A", (), {})())
    args = type("A", (), {"stage": "S0", "module": "M0", "by": "abc1234",
                          "reason": "retrained downstream"})()
    assert sb.cmd_supersede(args) == 0
    obj = json.loads(p.read_text(encoding="utf-8"))
    assert obj["superseded"] == {"commit": "abc1234", "reason": "retrained downstream"}
    assert obj["evidence_id"] != r["evidence_id"]
    assert obj["status"] == r["status"] and obj["tests"] == r["tests"], \
        "everything evidential is byte-untouched"
    assert "Superseded by re-emission at `abc1234`" in p.with_suffix(".md").read_text("utf-8")
    # The rewrite is the tool's own, so verify accepts it — a hand edit would still fail.
    assert sb.cmd_verify(type("A", (), {"path": str(tmp_path), "staged": False})()) == 0


# ══ emitting a stage must not trip over the very drift it repairs ═════════════════════════════════
# The gap-ledger tripwire (test_reports_gap_prose) compares committed reports against their
# ledgers. The propagation order is ledger-first, so during `emit` the committed report still
# embeds the OLD gaps and the tripwire would fail the exact suite run that produces the synced
# report. `cmd_emit` therefore (a) refuses a --gaps/ledger mismatch BEFORE running the suite or
# writing anything — the report that gets written embeds the ledger, or nothing is written — and
# (b) names the stage in SCMD_EMIT_STAGE so the tripwire stands down for that one stage only.

def _emit_args(**kw):
    base = {"stage": "S0", "module": "M0", "plan_item": "", "tiers": "", "measurements": "",
            "gaps": "", "reuse_raw": True, "superseded_by": "", "superseded_reason": "",
            "pytest_args": []}
    base.update(kw)
    return type("A", (), base)()


def _emit_sandbox(tmp_path, monkeypatch):
    monkeypatch.setattr(sb, "REPORTS", tmp_path)
    monkeypatch.setattr(sb, "RAW", tmp_path / "_raw")
    (tmp_path / "_raw").mkdir()
    (tmp_path / "_raw" / "s.json").write_text(
        json.dumps(_raw(tiers_executed=["unit"])), encoding="utf-8")
    (tmp_path / "gaps").mkdir()


def test_emit_refuses_a_gaps_ledger_mismatch_before_writing_anything(tmp_path, monkeypatch):
    _emit_sandbox(tmp_path, monkeypatch)
    (tmp_path / "gaps" / "S0.json").write_text('[{"id": "GAP-X-001", "state": "open"}]', "utf-8")
    with pytest.raises(SystemExit) as ei:
        sb.cmd_emit(_emit_args())  # no --gaps at all, against a non-empty ledger
    assert "ledger" in str(ei.value)
    assert not (tmp_path / "S0-M0-harness.json").exists(), "nothing may be written on refusal"


def test_emit_embeds_the_ledger_it_was_pointed_at(tmp_path, monkeypatch):
    _emit_sandbox(tmp_path, monkeypatch)
    led = [{"id": "GAP-X-001", "state": "open", "severity": "minor", "summary": "s"}]
    (tmp_path / "gaps" / "S0.json").write_text(json.dumps(led), encoding="utf-8")
    sb.cmd_emit(_emit_args(gaps=str(tmp_path / "gaps" / "S0.json")))
    obj = json.loads((tmp_path / "S0-M0-harness.json").read_text(encoding="utf-8"))
    assert obj["gaps"] == led


def test_emit_names_the_stage_for_the_suites_own_tripwires(tmp_path, monkeypatch):
    """The pytest run `emit` launches must know which stage is being emitted, or the gap-ledger
    tripwire fails the ledger-then-emit order it exists to enforce (see test_reports_gap_prose)."""
    seen: dict = {}

    def fake_run(cmd, cwd=None, env=None, **kw):
        seen["env"] = env
        return type("P", (), {"returncode": 0})()

    monkeypatch.setattr(sb.subprocess, "run", fake_run)
    _emit_sandbox(tmp_path, monkeypatch)
    sb.cmd_emit(_emit_args(reuse_raw=False, tiers="unit"))
    assert seen["env"]["SCMD_EMIT_STAGE"] == "S0"
    assert seen["env"]["SCMD_TIERS"] == "unit"


# ══ deviations are surfaced on the scoreboard, not remembered ═════════════════════════════════════
# WR-26: a stage that substituted a plan criterion disclosed it in a gates.toml DEVIATION block and
# nowhere a SCOREBOARD.md reader looks. The index now counts those blocks per stage, generated on
# every regeneration from the file's raw text — the blocks are comments, invisible to tomllib.

def test_gate_deviations_counts_blocks_per_stage_from_the_raw_text(monkeypatch, tmp_path):
    g = tmp_path / "gates.toml"
    g.write_text("# preamble DEVIATION mention counts to no stage\n"
                 "[S1]\nx = 1\n# DEVIATION, recorded rather than left implicit\n"
                 "[S1.thresholds]\ny = 2\n# DEVIATION: the fixture was never built\n"
                 "[S2]\nz = 3\n", encoding="utf-8")
    monkeypatch.setattr(sb, "GATES", g)
    # [S1.thresholds] attributes to S1: the regex stops at the first non-alphanumeric character.
    assert sb._gate_deviations() == {"S1": 2}


def test_a_deviation_quoted_inside_a_justification_does_not_count(monkeypatch, tmp_path):
    """WR-59. The first version counted every LINE containing the word.

    `[S9]`'s single block quotes `plan/P4-model/gates.md` ordering the re-pin "as a DEVIATION block
    that `SCOREBOARD.md` counts" — so the counter counted the instruction to count, and the S9 row
    rendered `dev = 2` for one disclosure. A count inflatable by prose is also deflatable by prose,
    and the `dev` column's whole value (WR-26) is that it can be trusted without opening the file.
    A block header opens its comment line; a quotation never does.
    """
    g = tmp_path / "gates.toml"
    g.write_text("[S9]\nx = 1\n"
                 "# DEVIATION — the four throughput pins, re-taken at Lp = 80.\n"
                 "# `plan/P4-model/gates.md`: these keys must be re-pinned as a DEVIATION block\n"
                 "# that `SCOREBOARD.md` counts, old and new values both visible.\n"
                 "y = 2\n", encoding="utf-8")
    monkeypatch.setattr(sb, "GATES", g)
    assert sb._gate_deviations() == {"S9": 1}


def test_the_committed_gates_file_discloses_one_block_per_re_pinned_stage():
    """Pinned against the real file, so the next stage that quotes the word cannot move the column.

    Eight disclosures. S3's substituted exactness fixture (WR-05) is one. Six are TWO re-pins of the
    same four throughput/VRAM rows, each disclosed in the three stages it reaches. The eighth is
    `[S16]`'s third block, added 2026-08-04: `peak_vram_gb_max` tightened 22.318 -> 11.533 once the
    micro-16 measurement existed, which DISCHARGES the instruction that block had carried in writing
    since before the number was taken — *"the commit that runs them is the commit that tightens this
    row"* (WORK_REVIEW WR-66). It is the only one of the eight that is not a re-pin against a code
    change, and it is disclosed in the same shape precisely because a tightening chosen after seeing
    a measurement is the move this project refuses unless it was ordered first.

    The six re-pins:

      * `Lp = 32 -> 80` at P4 — `[S9]`, then `[S16]` and `[S18]`, which P4's instruction covered and
        which WR-53 found unvisited;
      * the adopted stack on 2026-08-04 — `[perf].compile_model` and `[perf].flex_cross_attention`
        defaulted ON, worth 1.516x at the pilot and 1.370x at main, which moves the same six rows
        again.

    THE COUNT GOING 4 -> 7 -> 8 -> 10 IS THE MECHANISM WORKING, NOT A NUMBER TO CHASE. `dev` is WR-26's remedy:
    it stops a scoreboard reader seeing a green row without seeing that a criterion was substituted
    or moved to produce it. A second re-pin of a row that was already re-pinned is exactly what a
    reader most needs told, and the first re-pin stays visible beside it rather than being
    overwritten — which is also why `schemas.MEASURED` now carries three sets of the same four
    quantities and edits none of them.
    """
    assert sb._gate_deviations() == {"S3": 1, "S9": 2, "S16": 4, "S18": 3}


def test_every_stage_with_a_deviation_block_appears_in_the_pre_registration_table():
    """WR-73's durable half. The table says "every gate that has moved, in one place" — check it.

    A `DEVIATION` block and a table row are the same fact recorded twice, in two places, by hand,
    and the second one has now been forgotten TWICE: WR-19 found the table listing 3 of 6, WR-68
    added rows 11-13 for the blocks, and WR-73 found row 14 missing one day later. A transcription
    that has failed at that interval will fail again, so it gets a check.

    PER STAGE, NOT PER BLOCK, and the asymmetry is deliberate. Rows 11-14 are compressed by
    block-and-cause — row 13 alone covers three blocks across two stages, because one DEVIATION
    moves a SET of rows for one reason and splitting it would lose the reason. A 1:1 count would
    forbid exactly the compression that makes the table readable. What is genuinely checkable, and
    what actually failed, is a stage disclosing a move that the table never mentions.

    Not a substitute for reading the table: it cannot tell whether the row DESCRIBES the block. It
    can only tell that the stage is not missing, which is the failure that has occurred.
    """
    text = sb.GATES.read_text(encoding="utf-8")
    table = text.split("PRE-REGISTRATION CHANGES", 1)[1].split("[S0]", 1)[0]
    # Column 2 of every data row: `# | 14| S16   | …` and its continuation `# |   | S18   | …`.
    named = set(re.findall(r"^# \|[^|]*\| *(S\w+) *\|", table, re.MULTILINE))
    missing = set(sb._gate_deviations()) - named
    assert not missing, (
        f"stages disclosing a DEVIATION but absent from the PRE-REGISTRATION CHANGES table: "
        f"{sorted(missing)}. Add a row — the block and the table are the same fact recorded twice, "
        "and the table is the one a reader of SCOREBOARD.md reaches.")


def test_the_pre_registration_table_does_not_transcribe_the_deviation_counts():
    """The other half of WR-73: the narration quoted `{S3: 1, S9: 2, S16: 3, S18: 2}` and went stale.

    A hardcoded count of a generated quantity, inside the table whose subject is transcribed numbers
    going stale. The repair is to point at `_gate_deviations()` rather than quote it, and this test
    is what stops the quote coming back — including in a form updated to today's true values, which
    would be correct on the day it was written and wrong on the next one.
    """
    text = sb.GATES.read_text(encoding="utf-8")
    table = text.split("PRE-REGISTRATION CHANGES", 1)[1].split("[S0]", 1)[0]
    assert not re.search(r"\{\s*S\d+\w*\s*:\s*\d+", table), (
        "the PRE-REGISTRATION CHANGES narration transcribes per-stage DEVIATION counts again. "
        "Point at `tools/scoreboard.py:_gate_deviations()`; it cannot drift.")


def test_gate_deviations_is_silent_on_a_missing_or_unreadable_file(monkeypatch, tmp_path):
    """The index feeds `verify` on every reports-touching commit; a broken gates.toml must degrade
    to 'no marks', not to an exception that blocks unrelated commits."""
    monkeypatch.setattr(sb, "GATES", tmp_path / "absent.toml")
    assert sb._gate_deviations() == {}


def test_index_marks_a_deviating_stage_and_dashes_the_rest(monkeypatch, tmp_path):
    g = tmp_path / "gates.toml"
    g.write_text("[S0]\n# DEVIATION\n", encoding="utf-8")
    monkeypatch.setattr(sb, "GATES", g)
    r = _build(_raw(tiers_executed=["unit"]), {"required_tiers": ["unit"]})
    md = sb.render_index([r])
    assert "| S0 | M0 harness | green | 1 |" in md
    assert "`DEVIATION` blocks" in md, "the column must explain itself in the header"
    g.write_text("[S0]\n", encoding="utf-8")
    assert "| S0 | M0 harness | green | — |" in sb.render_index([r])


# ══ trailers are generated, and checked against the report they stand beside ══════════════════════
# WR-16, WR-22 and WR-43 are one defect class: everything around a stage commit's `Tests:` line is
# generated, but the line itself was retyped from memory — 689 claimed against a report saying 758
# at S8. `render_trailer` removes the retyping; `_trailer_problems` is the commit-msg hook's check
# that the message of a commit CARRYING a report states that report's totals.

def test_render_trailer_prints_the_reports_own_totals_and_sessions():
    r = _build(_raw(tiers_executed=["unit"]), {"required_tiers": ["unit"]})
    block = sb.render_trailer(r, "reports/S0-M0-harness.md")
    assert "3 passed · 0 failed · 0 xfailed · 0 xpassed" in block
    # The session id is the raw-log filename conftest writes; the counts beside it are the durable
    # record, because reports/_raw/ is gitignored.
    assert "session 2026-08-01T100000Z-testbox" in block
    assert f"Report:     reports/S0-M0-harness.md   evidence_id {r['evidence_id']}" in block
    assert "required by gates.toml: unit" in block


def test_trailer_check_catches_the_S8_shape():
    """The recorded WR-43 instance: a trailer claiming 689 against a staged report saying 758."""
    msg = ("S8(M2): the per-epoch assembler\n\nbody prose\n\n"
           "Plan item:  S8\n"
           "Tests:      689 passed · 0 failed · 0 xfailed · 0 xpassed\n"
           "            tiers executed: unit, cpu, measure    required by gates.toml: unit, cpu\n"
           "Host:       hyperlolipop\n"
           "Report:     reports/S8-M2-dataset.md   evidence_id 870256ee42f78157\n")
    problems = sb._trailer_problems(msg, {"passed": 758, "failed": 0}, "reports/S8-M2-dataset.json")
    assert len(problems) == 1 and "758 passed" in problems[0]


def test_trailer_check_accepts_a_message_that_states_the_reports_totals():
    """A maintenance commit may lead with its own session's counts, as long as the staged report's
    totals are stated somewhere — the check is on presence, not on the line's leading number."""
    msg = ("S4(M4): supersede pointer\n\n"
           "Tests:      812 passed · 0 failed  (unit,cpu — this session; the S4 report's own "
           "totals are unchanged: 561 passed · 0 failed)\n"
           "Report:     reports/S4-M4-tokenizer.md   evidence_id abc\n")
    assert sb._trailer_problems(msg, {"passed": 561, "failed": 0},
                                "reports/S4-M4-tokenizer.json") == []


def test_trailer_check_requires_a_red_reports_failure_count_to_be_stated():
    msg = ("S7(M2): red stage\n\nTests:      746 passed · 0 failed\n"
           "Report:     reports/S7-M2-dataset.md\n")
    problems = sb._trailer_problems(msg, {"passed": 746, "failed": 2},
                                    "reports/S7-M2-dataset.json")
    assert len(problems) == 1 and "2 failed" in problems[0]


def test_trailer_check_is_silent_without_a_tests_line():
    """Merge/revert-shaped messages carry no Tests: line and must never be judged."""
    assert sb._trailer_problems("Revert \"S8(M2): x\"\n\nmechanical revert\n",
                                {"passed": 758, "failed": 0}, "reports/x.json") == []


def test_strip_commit_comments_drops_the_appended_diff():
    """`git commit -v` appends the diff; a count inside it must not satisfy the check."""
    msg = "S8(M2): x\n\nTests: 1 passed\n# comment\ndiff --git a/x b/x\n758 passed\n"
    stripped = sb._strip_commit_comments(msg)
    assert "758 passed" not in stripped and "# comment" not in stripped


# ── [S15]'s cross-report identity clause ─────────────────────────────────────────────────────────
def _oracle_rep(stage, key, value, sha, with_clause=False, runs=None):
    thresholds = {"oracle_agrees_with_tok_repl_canonical": True} if with_clause else {}
    if runs is None:
        runs = [{"attestation": {"cpu": {"fixture_sha256": {sb.GOLD_FIXTURE_REL: sha}}}}]
    return {"stage": stage, "gate": {"thresholds": thresholds},
            "measurements": [{"key": key, "measured": value}],
            "provenance": {"runs": runs}}


def test_the_oracle_identity_fails_when_the_two_rows_disagree_over_one_fixture():
    """`tok.repl_clean_canonical_frac` and `eval.gold_oracle_pass1` are ONE quantity — same
    fixture, same `dep_occurrences` configuration, same verifier. The number that stopped P8 sat
    as a PASSING report-only row for two days because the rows were maintained independently;
    this is the identity asserted instead ([S15]'s `oracle_agrees_with_tok_repl_canonical`)."""
    s5 = _oracle_rep("S5", "tok.repl_clean_canonical_frac", 0.985, "aa")
    s15 = _oracle_rep("S15", "eval.gold_oracle_pass1", 1.0, "aa", with_clause=True)
    probs = sb.cross_report_problems({"S5": s5, "S15": s15})
    assert len(probs) == 1 and "one quantity" in probs[0]


def test_the_oracle_identity_passes_when_the_rows_agree():
    s5 = _oracle_rep("S5", "tok.repl_clean_canonical_frac", 1.0, "aa")
    s15 = _oracle_rep("S15", "eval.gold_oracle_pass1", 1.0, "aa", with_clause=True)
    assert sb.cross_report_problems({"S5": s5, "S15": s15}) == []


def test_the_oracle_identity_is_not_comparable_across_two_fixture_generations():
    """A re-generated fixture changes both attestations; until BOTH stages re-emit against the
    same bytes the identity is real but not checkable from the reports alone — and failing here
    would punish exactly the commit that regenerates honestly."""
    s5 = _oracle_rep("S5", "tok.repl_clean_canonical_frac", 0.985, "aa")
    s15 = _oracle_rep("S15", "eval.gold_oracle_pass1", 1.0, "bb", with_clause=True)
    assert sb.cross_report_problems({"S5": s5, "S15": s15}) == []


def test_the_oracle_identity_is_judged_by_the_embedded_gate_not_todays():
    """A report predating the clause is judged by the gate it attests against — the same
    philosophy as `compute_status`, and the reason adding the clause to gates.toml did not
    retroactively fail the committed pair."""
    s5 = _oracle_rep("S5", "tok.repl_clean_canonical_frac", 0.985, "aa")
    s15 = _oracle_rep("S15", "eval.gold_oracle_pass1", 1.0, "aa", with_clause=False)
    assert sb.cross_report_problems({"S5": s5, "S15": s15}) == []


def test_the_oracle_identity_reads_the_latest_run_only():
    """Run history legitimately attests older fixture bytes; the report's current evidence is its
    newest run, and an old run's sha must neither enable nor suppress the check."""
    old = {"attestation": {"cpu": {"fixture_sha256": {sb.GOLD_FIXTURE_REL: "aa"}}}}
    new = {"attestation": {"cpu": {"fixture_sha256": {sb.GOLD_FIXTURE_REL: "bb"}}}}
    s5 = _oracle_rep("S5", "tok.repl_clean_canonical_frac", 0.99, "ignored", runs=[old, new])
    s15 = _oracle_rep("S15", "eval.gold_oracle_pass1", 1.0, "bb", with_clause=True)
    probs = sb.cross_report_problems({"S5": s5, "S15": s15})
    assert len(probs) == 1, "the NEW sha matches, so the disagreement must be visible"


# ── the corpus-input attestation, across reports ─────────────────────────────────────────────────
def _art_rep(stage, artifacts, tier="measure"):
    """A report attesting `path -> sha` for `$data_root` artifacts on one run."""
    return {"stage": stage, "gate": {"thresholds": {}}, "measurements": [],
            "provenance": {"runs": [{"attestation": {tier: {"artifact_sha256": dict(artifacts)}}}]}}


DEPS = "/data/scmd/corpus/deps_v3/deps.jsonl"


def test_two_reports_attesting_one_input_artifact_with_different_bytes_fail():
    """The silent swap. `deps.jsonl` decides every example's gold set, and a rebuild in place
    leaves both reports byte-identical — `evidence_id` still verifies, `status` still recomputes,
    the `.md` still re-renders — so `verify` printed `ok` for every stage over a corpus that no
    longer existed."""
    a = _art_rep("S5", {DEPS: "f6902cf1" + "0" * 56})
    b = _art_rep("S8b", {DEPS: "a41c9e02" + "0" * 56})
    probs, warns = sb.cross_report_artifact_problems({"S5": a, "S8b": b})
    assert warns == [] and len(probs) == 1
    assert DEPS in probs[0] and "S5" in probs[0] and "S8b" in probs[0]


def test_two_corpora_under_versioned_directories_are_two_paths_and_never_conflict():
    """corpus_v1 and corpus_v2 are attested at DIFFERENT paths because the artifact directories are
    versioned. The check enforces the promise a versioned name makes; it does not punish a rebuild
    that keeps that promise — which is what makes it safe to leave on."""
    a = _art_rep("S6", {"/data/scmd/shards/corpus_v1/manifest.json": "aa" * 32})
    b = _art_rep("S8b", {"/data/scmd/shards/corpus_v2/manifest.json": "bb" * 32})
    assert sb.cross_report_artifact_problems({"S6": a, "S8b": b}) == ([], [])


def test_a_regenerated_measurement_output_warns_rather_than_failing():
    """`SUMMARY.json` and `measurements.json` embed `detail["wall_s"]`, so re-running a pass changes
    their bytes with no input change. Obsolete is not tampered — `_gate_drift`'s distinction — and
    failing here would make every honest re-run a FAIL, which is how a check gets disabled."""
    p = "/data/scmd/tok/roundtrip_v1/SUMMARY.json"
    a, b = _art_rep("S5", {p: "aa" * 32}), _art_rep("S7", {p: "bb" * 32})
    probs, warns = sb.cross_report_artifact_problems({"S5": a, "S7": b})
    assert probs == [] and len(warns) == 1 and "wall_s" in warns[0]


def test_a_report_that_never_read_the_artifact_neither_enables_nor_suppresses_the_check():
    """Only paths attested by two or more reports are compared, so re-emitting one stage can never
    break a stage that did not touch the file."""
    a = _art_rep("S5", {DEPS: "aa" * 32})
    b = _art_rep("S14", {})
    assert sb.cross_report_artifact_problems({"S5": a, "S14": b}) == ([], [])


def test_a_run_carrying_no_artifact_map_is_not_judged_by_this_contract():
    """Schema-1 reports (S6, S8) and runs inherited from before WR-30 carry no `artifact_sha256` at
    all. A missing map contributes no keys, so no branch is needed and no report predating the
    contract can be failed by it."""
    a = {"stage": "S6", "gate": {"thresholds": {}}, "measurements": [],
         "provenance": {"runs": [{"attestation": {"cpu": {"fixture_sha256": {"x": "aa"}}}}]}}
    b = _art_rep("S8b", {DEPS: "bb" * 32})
    assert sb.cross_report_artifact_problems({"S6": a, "S8b": b}) == ([], [])


def test_a_report_whose_two_runs_disagree_about_one_input_is_a_problem_by_itself():
    """`build_report` keeps one run row per HOST, so the list is the current emission plus other
    hosts' current evidence — never a re-emission history. Two of them disagreeing means this
    report's own figures came from two corpora."""
    rep = {"stage": "S5", "gate": {"thresholds": {}}, "measurements": [],
           "provenance": {"runs": [
               {"attestation": {"measure": {"artifact_sha256": {DEPS: "aa" * 32}}}},
               {"attestation": {"measure": {"artifact_sha256": {DEPS: "bb" * 32}}}}]}}
    probs, _ = sb.cross_report_artifact_problems({"S5": rep})
    assert len(probs) == 1 and DEPS in probs[0]


def test_the_committed_reports_pass_the_input_artifact_check():
    """A cross-report check that has never been run against the committed set is a check whose
    first execution is in someone else's pre-commit hook."""
    objs = [json.loads(p.read_text(encoding="utf-8"))
            for p in sorted(sb.REPORTS.glob("*.json")) if p.name != "scoreboard.json"]
    probs, _ = sb.cross_report_artifact_problems({o.get("stage"): o for o in objs})
    assert probs == []
