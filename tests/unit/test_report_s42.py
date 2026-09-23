"""`[S42]`'s emitter reads producers' artifacts and re-keys them; absent producers drop rows."""
from __future__ import annotations

import json

from scmd.report.s42 import _by_key, s42_measurements

GATE = {"resolver_vs_imports_agree_frac_min": 0.844, "resolver_vs_flt_imports_subset_frac_min": 0.844,
        "sufficiency": 1.0, "leakage_max": 0, "k64_coverage_min": 0.996,
        "k_coverage_min_at_arm_k": 0.996, "near_dup_report_only": True,
        "cross_revision_dup_frac_report_only": True}


def _res(strong: float, weak: float) -> dict:
    return {"extract.resolver_vs_imports_agree_frac": {"measured": strong, "source": "t"},
            "extract.resolver_vs_flt_imports_subset_frac": {"measured": weak, "source": "t"}}


def test_every_required_key_is_emitted_when_every_producer_is_present():
    detail = {"host": "h", "arm_k": 32,
              "resolver": _res(0.9987, 0.9999),
              "cross_revision": {"extract.cross_revision_dup_frac": {"measured": 0.91, "source": "x"}},
              "shard": {"shard.sufficiency_frac": {"measured": 1.0}, "shard.leakage_count": {"measured": 0},
                        "shard.near_dup_frac": {"measured": 0.0031}},
              "k_coverage": {"32": 0.97, "64": 0.9961}}
    rows = {r["key"]: r for r in s42_measurements(detail, GATE)}
    required = ["extract.resolver_vs_imports_agree_frac", "extract.resolver_vs_flt_imports_subset_frac",
                "extract.cross_revision_dup_frac", "extract.near_dup", "extract.k64_coverage",
                "extract.sufficiency", "extract.leakage"]
    assert all(k in rows for k in required), sorted(set(required) - set(rows))
    assert rows["extract.k64_coverage"]["verdict"] == "pass"
    assert rows["extract.k_coverage_at_arm_k"]["verdict"] == "fail", "0.97 at K=32 is below 0.996"
    assert rows["extract.k_coverage_at_arm_k"]["measured"]["k"] == 32
    assert rows["extract.near_dup"]["verdict"] == "pass" and "report-only" in rows["extract.near_dup"]["target"]
    assert rows["extract.cross_revision_dup_frac"]["verdict"] == "pass"


def test_a_control_form_below_the_bar_fails_and_an_absent_producer_drops_its_rows():
    rows = {r["key"]: r for r in s42_measurements({"host": "h", "resolver": _res(0.80, 0.99)}, GATE)}
    assert rows["extract.resolver_vs_imports_agree_frac"]["verdict"] == "fail"
    assert rows["extract.resolver_vs_flt_imports_subset_frac"]["verdict"] == "pass"
    assert "extract.sufficiency" not in rows and "extract.k64_coverage" not in rows, \
        "no shard, no deps: the rows DROP so the stage renders INCOMPLETE naming the key"


def test_sufficiency_below_one_and_any_leakage_fail():
    detail = {"host": "h", "shard": {"shard.sufficiency_frac": {"measured": 0.9999},
                                     "shard.leakage_count": {"measured": 1}}}
    rows = {r["key"]: r for r in s42_measurements(detail, GATE)}
    assert rows["extract.sufficiency"]["verdict"] == "fail"
    assert rows["extract.leakage"]["verdict"] == "fail"


def test_by_key_accepts_both_producer_shapes(tmp_path):
    a = tmp_path / "a.json"; b = tmp_path / "b.json"
    a.write_text(json.dumps({"measurements": [{"key": "k1", "measured": 1}]}))
    b.write_text(json.dumps([{"key": "k2", "measured": 2}]))
    assert _by_key(a)["k1"]["measured"] == 1 and _by_key(b)["k2"]["measured"] == 2
    assert _by_key(None) == {}
