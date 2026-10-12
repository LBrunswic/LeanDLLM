"""The contracts dashboard: the certification record's rules, and the committed page.

WHY THIS EXISTS
───────────────
`tools/contracts_dashboard.py certify` runs the evidence every clause of `spec/SCMDContracts.lean`
cites, and writes `reports/contracts/certification.json`. `render` turns that record into
`doc/module-contracts.html`. A dashboard is only worth reading while three things hold:

  * each level follows its rule, so a clause cannot read "certified" when one of its tests failed
    or one of its citations no longer resolves;
  * a gate threshold is matched to the measurement row it actually governs, and to no other row;
  * the committed page is exactly what the committed record and spec render to, so nobody has
    edited either by hand.

This module checks all three. It is hermetic: no Lean, no pytest subprocess, no network. The
evidence run itself is `make certify-contracts`. `unit` tier.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO / "tools"))

import contracts_dashboard as cd  # noqa: E402
import spec_contracts as sc  # noqa: E402


@pytest.fixture(scope="module")
def spec() -> sc.Spec:
    return sc.parse(sc.SPEC.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def ctx() -> sc.Context:
    return sc.Context()


def _row(kind: str, state: str, tag: str = "enforced", value: str = "x") -> dict:
    return {"tag": tag, "value": value, "kind": kind, "state": state}


def _raw(results: list[dict], not_run: list[dict] | None = None) -> dict:
    return {"results": results, "not_run": not_run or [], "started_at": "2026-09-30T00:00:00Z",
            "git_sha": "0" * 40, "git_dirty": False, "tiers_executed": ["unit", "lean"],
            "exitstatus": 0, "duration_s": 1.0, "_path": "reports/_raw/x.json",
            "_summary": "1 passed"}


def _result(nodeid: str, outcome: str, **kw) -> dict:
    return {"nodeid": nodeid, "tier": kw.pop("tier", "unit"), "when": "call", "outcome": outcome,
            "duration_s": 0.01, "xfail": kw.pop("xfail", False), "gap_id": kw.pop("gap_id", None),
            "longrepr": kw.pop("longrepr", None)}


# ══ the committed page and record ═════════════════════════════════════════════════════════════════
def test_the_committed_dashboard_is_what_the_spec_doc_and_record_render_to():
    assert cd.PAGE.is_file(), "no doc/module-contracts.html: run `make contracts-dashboard`"
    assert cd.PAGE.read_text(encoding="utf-8") == cd.rendered(), (
        "doc/module-contracts.html is stale or was edited by hand: run `make contracts-dashboard`"
        " (and `make certify-contracts` if the evidence should be re-run)")


def test_the_committed_record_agrees_with_its_own_evidence(spec):
    """A level is computed, never written. Re-deriving every level from the record's own evidence
    rows catches a hand-edited record, and so does a level the rules cannot produce."""
    record = cd.load_record()
    if record is None:                           # never certified: the page must say so
        assert "never: run <code>make certify-contracts</code>" in cd.rendered()
        return
    assert record["schema"] == cd.RECORD_SCHEMA
    for key in ("certified_at", "host", "git", "inputs", "tiers", "pytest", "static", "theorems",
                "tests", "clauses"):
        assert key in record, key
    for cid, entry in record["clauses"].items():
        assert entry["level"] in cd.LEVELS, cid
        assert entry["level"] == cd.clause_level(entry["evidence"]), cid
    audit = set(record["theorems"]["audit"].values())
    assert (record["theorems"]["state"] == "proved") == (audit == {"pass"})
    # The record covers the spec it names. A spec edited since is shown as such on the page and
    # needs no test here: the clauses it added read "uncertified" until the next certification.
    if record["inputs"]["spec_sha256"] == cd._sha(sc.SPEC):
        assert set(record["clauses"]) == {d.clause for d in spec.clauses}


# ══ levels ════════════════════════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("rows,level", [
    # A failure outranks everything, an open finding included: it is the more urgent fact.
    ([_row("test", "fail"), _row("finding", "open", "violated", "CF-01")], "failing"),
    ([_row("test", "pass"), _row("citation", "missing", "prose")], "failing"),
    ([_row("order", "fail", "order")], "failing"),
    ([_row("measurement", "fail", "measured")], "failing"),
    # A finding makes a clause violated however much of it passes.
    ([_row("test", "pass"), _row("finding", "open", "violated", "CF-01")], "violated"),
    ([_row("test", "gap")], "violated"),
    ([_row("test", "pass"), _row("gate", "pass", "gate"), _row("code", "exists")], "certified"),
    ([_row("test", "pass"), _row("test", "not-run")], "partial"),
    ([_row("test", "pass"), _row("test", "skipped")], "partial"),
    ([_row("test", "not-run"), _row("code", "exists")], "not-run"),
    # A threshold with no measurement row certifies nothing, and blocks nothing.
    ([_row("gate", "threshold", "gate"), _row("code", "exists")], "unchecked"),
    ([_row("gate", "threshold", "gate"), _row("test", "pass")], "certified"),
    ([_row("prose", "prose", "prose")], "unchecked"),
    ([_row("external", "upstream", "upstream")], "not-in-tree"),
    ([_row("external", "branch", "branch"), _row("reference", "reference", "gap")], "not-in-tree"),
    # In-tree code outranks an external check: the clause is unchecked HERE, not absent.
    ([_row("external", "branch", "branch"), _row("code", "exists")], "unchecked"),
    ([], "unchecked"),
])
def test_each_level_follows_its_rule(rows, level):
    assert cd.clause_level(rows) == level


def test_every_level_has_a_label_an_icon_a_meaning_and_a_style():
    for lv in cd.LEVELS:
        assert cd.LEVEL_LABEL[lv] and cd.LEVEL_ICON[lv] and cd.LEVEL_MEANING[lv], lv
        assert f".lv-{lv}" in cd._CSS, lv
    assert len(set(cd.LEVEL_ICON.values())) == len(cd.LEVELS), "icons must tell levels apart"


# ══ folding the raw evidence log ══════════════════════════════════════════════════════════════════
def test_outcomes_fold_cases_and_never_read_silence_as_a_pass():
    t = "tests/unit/test_x.py::"
    raw = _raw([
        _result(t + "test_two[a]", "passed"), _result(t + "test_two[b]", "passed"),
        _result(t + "test_one_fails[a]", "passed"),
        _result(t + "test_one_fails[b]", "failed", longrepr="E  assert 1 == 2\nE  boom"),
        _result(t + "test_gap", "skipped", xfail=True, gap_id="GAP-M2-001"),
        _result(t + "test_xpass", "passed", xfail=True),
        _result(t + "test_skipped", "skipped"),
    ], not_run=[{"nodeid": t + "test_gpu", "tier": "gpu24", "reason_code": "tier-not-selected",
                 "fault_domain": "policy"}])
    names = ["test_two", "test_one_fails", "test_gap", "test_xpass", "test_skipped", "test_gpu",
             "test_absent"]
    got = cd.fold_outcomes(raw, [t + n for n in names])
    assert got[t + "test_two"] == {"state": "pass", "tier": "unit", "cases": 2}
    assert got[t + "test_one_fails"]["state"] == "fail"
    assert got[t + "test_one_fails"]["reason"] == "E  boom"
    assert got[t + "test_gap"]["state"] == "gap" and got[t + "test_gap"]["gap"] == "GAP-M2-001"
    assert got[t + "test_xpass"]["state"] == "fail", "an XPASS is a failure here, as in a report"
    assert got[t + "test_skipped"]["state"] == "skipped"
    assert got[t + "test_gpu"] == {"state": "not-run", "tier": "gpu24",
                                   "reason": "tier-not-selected"}
    assert got[t + "test_absent"]["state"] == "missing"


def test_a_tag_citation_is_mapped_to_pytests_node_id():
    assert cd._nodeid("tests/unit/t.py::test_a") == "tests/unit/t.py::test_a"
    assert cd._nodeid("tests/unit/t.py::TestK.test_a") == "tests/unit/t.py::TestK::test_a"


# ══ gates and measurements ════════════════════════════════════════════════════════════════════════
def test_threshold_stems():
    assert cd._stems("perm_rel_err_fp64_max") == ({"perm_rel_err_fp64_max", "perm_rel_err_fp64"},
                                                  set())
    exact, loose = cd._stems("accum_rel_l2_max_fp32")
    assert exact == {"accum_rel_l2_max_fp32", "accum_rel_l2_fp32"} and loose == {"accum_rel_l2"}
    assert cd._stems("roundtrip_frac") == ({"roundtrip_frac"}, set())


@pytest.mark.parametrize("gate,key", [
    ("S9.thresholds.perm_rel_err_fp64_max", "model.perm_rel_err_fp64"),
    ("S3.thresholds.gold_oracle_min", "verify.gold_oracle"),
    # the report keys this one with its namespace: `repair.locality_exact`
    ("S10.thresholds.repair_locality_exact", "repair.locality_exact"),
    # the loose stem, admitted because the row's target IS this threshold's value (1e-5)
    ("S11.thresholds.accum_rel_l2_max_fp32", "train.accum_rel_l2"),
    # the same stem, refused: the bf16 bound is 2e-2 and governs no committed row
    ("S11.thresholds.accum_rel_l2_max_bf16", None),
    ("S12.thresholds.grad_norm_is_preclip", None),
])
def test_a_gate_is_matched_to_the_row_it_governs_and_no_other(ctx, gate, key):
    assert sc._resolve(ctx, "gate", gate, None, None) is None, f"{gate} left gates.toml"
    assert cd.gate_measurement(ctx, gate).get("key") == key


def test_a_measured_row_carries_its_verdict_and_its_reports_status(ctx):
    row = cd.measured_row(ctx, "reports/S9-M3-model.json::model.perm_rel_err_fp64")
    assert row["verdict"] == "pass" and row["report"] == "reports/S9-M3-model.json"
    # A green row in a RED report is still a green row; the page shows both.
    assert row["report_status"] == json.loads((REPO / row["report"]).read_text())["status"]
    assert cd.measured_row(ctx, "reports/S9-M3-model.json::model.no_such_key") == {}


# ══ the record ════════════════════════════════════════════════════════════════════════════════════
def test_a_record_built_from_a_raw_log_is_deterministic_and_complete(spec, ctx, tmp_path):
    """Every cited test passes and the Lean audit passes: every clause gets a level, none fails,
    the theorems read proved, and writing the record twice gives the same bytes."""
    nodeids = list(cd.cited_tests(spec)) + list(cd.LEAN_AUDIT.values())
    raw = _raw([_result(n, "passed") for n in nodeids])
    record = cd.build_record(spec, ctx, raw, tiers="unit,cpu,lean", host="testhost")
    assert set(record["clauses"]) == {d.clause for d in spec.clauses}
    assert record["theorems"]["state"] == "proved"
    assert not [c for c, e in record["clauses"].items() if e["level"] == "failing"]
    assert {e["level"] for e in record["clauses"].values()} <= set(cd.LEVELS)
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    cd.write_record(record, a)
    cd.write_record(cd.load_record(a), b)
    assert a.read_bytes() == b.read_bytes()


def test_the_page_is_the_same_from_memory_and_from_the_written_record(spec, ctx, tmp_path):
    """`certify` writes the record with sorted keys; the committed page must be what THAT renders
    to. A render that depended on the in-memory key order shipped a page one render away from
    stale (the Lean audit's order), and this is the test that would have caught it."""
    nodeids = list(cd.cited_tests(spec)) + list(cd.LEAN_AUDIT.values())
    record = cd.build_record(spec, ctx, _raw([_result(n, "passed") for n in nodeids]),
                             tiers="unit,cpu,lean", host="testhost")
    cd.write_record(record, tmp_path / "r.json")
    assert cd.render(spec, ctx, record) == cd.render(spec, ctx, cd.load_record(tmp_path / "r.json"))


def test_one_failing_cited_test_fails_every_clause_that_cites_it(spec, ctx):
    cited = cd.cited_tests(spec)
    victim, clauses = next(iter(cited.items()))
    raw = _raw([_result(n, "failed" if n == victim else "passed", longrepr="E  no")
                for n in list(cited) + list(cd.LEAN_AUDIT.values())])
    record = cd.build_record(spec, ctx, raw, tiers="unit", host="testhost")
    for cid in clauses:
        assert record["clauses"][cid]["level"] == "failing", cid


def test_an_unrun_lean_audit_does_not_read_as_proved(spec, ctx):
    raw = _raw([_result(n, "passed") for n in cd.cited_tests(spec)],
               not_run=[{"nodeid": n, "tier": "lean", "reason_code": "tier-not-selected",
                         "fault_domain": "policy"} for n in cd.LEAN_AUDIT.values()])
    record = cd.build_record(spec, ctx, raw, tiers="unit", host="testhost")
    assert record["theorems"]["state"] == "not-run"


# ══ the page ══════════════════════════════════════════════════════════════════════════════════════
_MINI_SPEC = """namespace SCMD
/-- A statement quoting <script>alert(1)</script> and `code`.
@clause MC.COM.01
@prose doc/module-contracts.md "x" -/
def X : Prop := True
end SCMD
"""


def test_the_page_escapes_what_it_quotes():
    page = cd.render(sc.parse(_MINI_SPEC), sc.Context(doc_text=""), None)
    assert "<script>alert" not in page and "&lt;script&gt;alert(1)" in page
    assert "<code>code</code>" in page


def test_a_clause_added_after_certification_reads_uncertified_and_the_page_says_so(spec, ctx):
    record = {"inputs": {"spec_sha256": "0" * 64, "doc_sha256": cd._sha(sc.DOC)},
              "clauses": {"MC.COM.99": {"level": "certified", "evidence": []}}}
    page = cd.render(spec, ctx, record)
    assert "The spec changed after this certification" in page
    assert "no longer in the spec: MC.COM.99" in page
    assert page.count('data-level="uncertified" data-area=') == len(spec.clauses)


def test_the_page_never_reads_the_clock(spec, ctx):
    record = cd.load_record()
    assert cd.render(spec, ctx, record) == cd.render(spec, ctx, record)
