"""`[S43c]`'s rows — the corpus_v5c freeze. Every gated row is perturbed and seen to go red, and a
missing input drops its rows so the stage renders INCOMPLETE rather than green."""
from __future__ import annotations

import sys
import tomllib
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from scmd.report.s43c import COMPANIONS, s43c_measurements  # noqa: E402


@pytest.fixture
def stanza() -> dict:
    with (REPO / "config" / "gates.toml").open("rb") as fh:
        return tomllib.load(fh)["S43c"]


@pytest.fixture
def gate(stanza) -> dict:
    return stanza["thresholds"]


def _shard_row(key, measured, verdict="pass", target="—"):
    return {"key": key, "measured": measured, "verdict": verdict, "target": target, "tol": "—"}


def _detail(**over) -> dict:
    """Every GATED row passes; a test perturbs exactly one thing."""
    d = {
        "n_examples": 650_000, "corpus_id": "c" * 64,
        "drop_counters": ["n_over_kmax", "n_no_deps_record"],
        "build": {"n_blocks": 703_970, "n_emitted": 650_000, "n_dropped": 53_970,
                  "n_over_kmax": 3, "n_no_deps_record": 53_967, "n_unk_rows": 0,
                  "resolved_not_in_deps_by_class": {"ambient": 40, "label": 30},
                  "target_ref_unslotted_by_class": {"self": 2},
                  "unpointed_gold_frac": 0.002, "n_gold_slots": 1000,
                  "n_unpointed_gold_slots_proof_only": 400},
        "shard": {"shard.sufficiency_frac": _shard_row("shard.sufficiency_frac", 1.0),
                  "shard.leakage_count": _shard_row("shard.leakage_count", 0),
                  "shard.near_dup_frac": _shard_row("shard.near_dup_frac", 0.27, "fail",
                                                    "<= 0.005")},
        "max_base_k": 180, "n_target_pointers": 9_000_000, "target_pointer_rows": 610_000,
        "audit": {"rows": 650_000, "rows_outside": 2_600, "rows_flt_boundary": 130,
                  "rows:private": 10},
        "compliance": {"red_articles": ["4"], "n_tests": 16},
        "frozen_eval_leak": 0,
    }
    d.update(over)
    return d


def _by_key(rows):
    return {r["key"]: r for r in rows}


def test_every_required_measurement_is_emitted_and_passes_on_a_clean_payload(stanza, gate):
    rows = _by_key(s43c_measurements(_detail(), gate))
    missing = set(stanza["required_measurements"]) - set(rows)
    assert not missing, missing
    assert all(rows[k]["verdict"] == "pass" for k in stanza["required_measurements"])


@pytest.mark.parametrize("key,over", [
    ("v5c.accounting_identity", {"build": {**_detail()["build"], "n_dropped": 53_969}}),
    ("v5c.unk_rows", {"build": {**_detail()["build"], "n_unk_rows": 1}}),
    ("v5c.resolved_not_in_deps_other",
     {"build": {**_detail()["build"], "resolved_not_in_deps_by_class": {"other": 1}}}),
    ("v5c.target_ref_unslotted_other",
     {"build": {**_detail()["build"], "target_ref_unslotted_by_class": {"other": 2}}}),
    ("v5c.max_base_k", {"max_base_k": 209}),
    ("v5c.target_pointers", {"n_target_pointers": 0}),
    ("v5c.rows_outside_base_flt_frac", {"audit": {"rows": 1000, "rows_outside": 9,
                                                  "rows_flt_boundary": 6, "rows:private": 0}}),
    ("v5c.rows_outside_base_private_frac", {"audit": {"rows": 1000, "rows_outside": 9,
                                                      "rows_flt_boundary": 0, "rows:private": 6}}),
    ("v5c.compliance_red_articles", {"compliance": {"red_articles": [], "n_tests": 0}}),
    ("v5c.frozen_eval_population_leak", {"frozen_eval_leak": 1}),
])
def test_every_gated_row_can_go_red(gate, key, over):
    rows = _by_key(s43c_measurements(_detail(**over), gate))
    assert rows[key]["verdict"] == "fail"


def test_sufficiency_and_leakage_are_re_keyed_and_can_fail(gate):
    bad = {"shard.sufficiency_frac": _shard_row("shard.sufficiency_frac", 0.999),
           "shard.leakage_count": _shard_row("shard.leakage_count", 3)}
    rows = _by_key(s43c_measurements(_detail(shard=bad), gate))
    assert rows["v5c.sufficiency_frac"]["verdict"] == "fail"
    assert rows["v5c.leakage_count"]["verdict"] == "fail"


def test_a_companion_travels_with_its_own_gates_verdict_and_none_of_its_own(gate):
    rows = _by_key(s43c_measurements(_detail(), gate))
    r = rows["shard.near_dup_frac"]
    assert "shard.near_dup_frac" in COMPANIONS
    assert r["verdict"] == "pass" and "report-only" in r["target"] and "judged it fail" in r["target"]


def test_a_missing_input_drops_its_rows_rather_than_passing_them(gate):
    d = _detail()
    for k in ("audit", "compliance", "frozen_eval_leak", "max_base_k"):
        d.pop(k)
    keys = set(_by_key(s43c_measurements(d, gate)))
    assert not keys & {"v5c.rows_outside_base_flt_frac", "v5c.compliance_red_articles",
                       "v5c.frozen_eval_population_leak", "v5c.max_base_k"}


def test_compliance_is_a_record_while_the_suites_lexer_is_repaired(gate):
    """The maintainer's decision of 2026-09-28: red Articles are recorded, not judged, and say which."""
    assert gate["compliance_report_only"] is True
    r = _by_key(s43c_measurements(_detail(compliance={"red_articles": ["1", "4"], "n_tests": 16}),
                                  gate))["v5c.compliance_red_articles"]
    assert r["verdict"] == "pass" and "report-only" in r["target"] and "['1']" in r["target"]
    # ...and without the report-only switch the same record is a failure
    judged = _by_key(s43c_measurements(_detail(compliance={"red_articles": ["1", "4"], "n_tests": 16}),
                                       {**gate, "compliance_report_only": False}))
    assert judged["v5c.compliance_red_articles"]["verdict"] == "fail"
