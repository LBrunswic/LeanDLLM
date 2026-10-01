"""`[S43d]`'s emitter: the database rows come from the audit JSON alone, and a missing input drops its
rows (the stage renders INCOMPLETE naming them) rather than passing on a default."""
from __future__ import annotations

import copy

from scmd.report.queries import load_gates, thresholds
from scmd.report.s43d import DB_KEYS, s43d_measurements

AUDIT = {
    "database_id": "a" * 64, "reader_sha256": "b" * 64,
    "verify": {"ok": True, "failed": [], "seconds": 1.0, "checks": {}},
    "rows": {"n": 1300, "written": 1000, "render_fail": 4, "row_check_refused": 9,
             "by_status": {"ok": 987, "refused": 13, "not_written": 300},
             "refused_by_check": {"no_render": 4, "elab_error": 9}},
    "strip_fail_upper": {"n": 0, "rows": [], "refused_with_comment_in_span": 2},
    "elab": {"failed": [], "n_selected": 400, "n_elaborated": 400,
             "totals": {"n_consts": 5000, "n_type_equal": 5000, "n_value_equal": 5000}},
    "sources": {"n_modules": 400},
    "comments": {"render_chars": 0, "proof_chars": 0, "renders_with_comment": 0,
                 "proofs_with_comment": 0, "n_renders": 3000},
    "occurrences": {"by_prov": {"term": 10, "fvar": 5}, "not_from_info_trees": 0},
    "noncanonical_locals": 0,
}


def rows_for(audit):
    gate = thresholds(load_gates(), "S43d")
    return {r["key"]: r for r in s43d_measurements({"db_audit": audit, "source": "t"}, gate)}


def test_every_database_key_is_declared_and_emitted():
    required = set(load_gates()["S43d"]["required_measurements"])
    assert set(DB_KEYS) <= required
    rows = rows_for(AUDIT)
    assert set(DB_KEYS) <= set(rows)
    bad = {k: r for k, r in rows.items() if r["verdict"] != "pass"}
    assert not bad, bad
    assert rows["v5d.db_render_fail_frac"]["measured"] == 0.004
    assert rows["v5d.db_row_check_refused_frac"]["measured"] == 0.009


def test_no_audit_emits_no_database_row():
    gate = thresholds(load_gates(), "S43d")
    assert s43d_measurements({"source": "t"}, gate) == []


def test_each_bound_fails_on_its_own_measurement():
    cases = [
        (lambda a: a["rows"].update(render_fail=6), "v5d.db_render_fail_frac"),       # 0.006 > 0.005
        (lambda a: a["rows"].update(row_check_refused=11), "v5d.db_row_check_refused_frac"),
        (lambda a: a["verify"].update(ok=False, failed=["proof_references_map"]), "v5d.db_verify_ok"),
        (lambda a: a["elab"]["totals"].update(n_type_equal=4999), "v5d.db_elab_mismatch"),
        (lambda a: a["elab"]["totals"].update(n_type_equal=4999), "v5d.db_env_type_agreement_frac"),
        (lambda a: a["elab"].update(failed=["M"]), "v5d.db_elab_failed_frac"),        # 1/400 > 0.001
        (lambda a: a["sources"].update(n_modules=399), "v5d.db_ilean_agreement_frac"),
        (lambda a: a["comments"].update(proof_chars=3), "v5d.db_comment_chars"),
        (lambda a: a["occurrences"].update(not_from_info_trees=1), "v5d.db_text_provenance_occurrences"),
        (lambda a: a.update(noncanonical_locals=1), "v5d.db_noncanonical_locals"),
        (lambda a: a["strip_fail_upper"].update(n=2), "v5d.db_strip_fail_frac"),       # 0.002 > 0.001
    ]
    for mutate, key in cases:
        a = copy.deepcopy(AUDIT)
        mutate(a)
        rows = rows_for(a)
        assert rows[key]["verdict"] == "fail", key
        assert all(r["verdict"] == "pass" for k, r in rows.items() if k != key and
                   not (key == "v5d.db_elab_mismatch" and k == "v5d.db_env_type_agreement_frac") and
                   not (key == "v5d.db_env_type_agreement_frac" and k == "v5d.db_elab_mismatch")), key


def test_the_database_id_is_an_identity_until_a_release_is_pinned():
    r = rows_for(AUDIT)["v5d.database_id"]
    assert "report-only" in r["target"] and r["verdict"] == "pass"
