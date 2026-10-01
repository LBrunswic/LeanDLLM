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


VIEW = {"view_id": "v" * 64, "database_id": "a" * 64, "n_rows": 10,
        "accounting_identity": {"database_rows": 12, "view_rows": 10, "refusals": 2, "holds": True},
        "depth1_in_base_frac": 1.0, "pointer_without_reference": 0, "reference_without_pointer": 0,
        "pointer_mismatch_rows": 0, "reference_token_violations": 0, "view_comment_rows": 0,
        "unk_rows": 0, "unassemblable_rows": 0, "gold_slot_universe_equal_frac": 1.0,
        "role_composition": {"premise": 7, "definition": 3},
        "tokenizer": {"key": "t", "fit_violation": None},
        "surface_probes": {"max_separation": 0.52, "epoch": 99, "seed": 0, "n_rows": 20000,
                           "probes": {"slot_len": {"auc": 0.48}}},
        "train_exact_alpha_dups": 0, "train_structural_dups": 3,
        "collapsed_concepts_per_row": {"mean": 0.1, "rows_with_any": 1, "n_rows": 10},
        "machine_generated_proof_token_frac": 0.9, "theorem_shim_share": 0.3,
        "splits": {"cross_split_exact_twins": 0, "frozen_eval_population_leak": 0,
                   "novel_premises_lexicographic_p": 0.4, "seed": 1, "frac": {"file": 0.05}}}


def view_rows_for(va):
    from scmd.report.s43d import VIEW_KEYS  # noqa: F401
    gate = thresholds(load_gates(), "S43d")
    return {r["key"]: r for r in s43d_measurements({"view_audit": va, "source": "t"}, gate)}


def test_every_view_key_the_audit_produces_is_declared_and_passes_on_a_clean_view():
    from scmd.report.s43d import VIEW_KEYS
    required = set(load_gates()["S43d"]["required_measurements"])
    assert set(VIEW_KEYS) <= required
    rows = view_rows_for(VIEW)
    assert set(VIEW_KEYS) <= set(rows)
    assert all(r["verdict"] == "pass" for r in rows.values()), rows


def test_each_view_bound_fails_on_its_own_measurement():
    cases = [
        (lambda a: a["accounting_identity"].update(holds=False), "v5d.accounting_identity"),
        (lambda a: a.update(depth1_in_base_frac=0.999), "v5d.depth1_in_base_frac"),
        (lambda a: a.update(pointer_without_reference=1), "v5d.pointer_without_reference"),
        (lambda a: a.update(reference_token_violations=1), "v5d.reference_token_violations"),
        (lambda a: a.update(view_comment_rows=1), "v5d.view_comment_rows"),
        (lambda a: a.update(unk_rows=1), "v5d.unk_rows"),
        (lambda a: a.update(unassemblable_rows=1), "v5d.unassemblable_rows"),
        (lambda a: a.update(gold_slot_universe_equal_frac=0.5), "v5d.gold_slot_universe_equal_frac"),
        (lambda a: a["tokenizer"].update(fit_violation="no fit_text"), "v5d.tokenizer_fit_certified"),
        (lambda a: a["surface_probes"].update(max_separation=0.56), "v5d.surface_probe_auc_max"),
        (lambda a: a.update(train_exact_alpha_dups=1), "v5d.train_exact_alpha_dups"),
        (lambda a: a["splits"].update(cross_split_exact_twins=1), "v5d.cross_split_exact_twins"),
        (lambda a: a["splits"].update(frozen_eval_population_leak=1), "v5d.frozen_eval_population_leak"),
        (lambda a: a["splits"].update(novel_premises_lexicographic_p=0.001), "v5d.novel_premises_lexicographic_p"),
    ]
    for mutate, key in cases:
        a = copy.deepcopy(VIEW)
        mutate(a)
        rows = view_rows_for(a)
        assert rows[key]["verdict"] == "fail", key
        assert all(r["verdict"] == "pass" for k, r in rows.items() if k != key), key


ORACLE = {"format": "scmd-view-oracle/1", "n_pinned": 1000, "n_checked": 820, "n_ok": 820,
          "gold_render_oracle_frac": 1.0,
          "by_status": {"checked": 820, "not_in_view": 125, "row_status:not_written": 55},
          "failures": {}, "lean": {"scmd_bench_commit": "f" * 40, "spec": "/x/corpora/v5d.toml"}}


def test_the_gold_oracle_row_reads_the_oracle_and_names_every_unchecked_pair():
    gate = thresholds(load_gates(), "S43d")
    rows = s43d_measurements({"source": "t", "oracle": ORACLE, "oracle_path": "o.json"}, gate)
    (r,) = [x for x in rows if x["key"] == "v5d.gold_render_oracle_frac"]
    assert r["verdict"] == "pass" and r["measured"] == 1.0
    assert "not_in_view 125" in r["source"] and "ffffffffffff" in r["source"]
    bad = {**ORACLE, "n_ok": 819, "gold_render_oracle_frac": 0.99878, "failures": {"rejected:elab_error": 1}}
    (r,) = [x for x in s43d_measurements({"oracle": bad}, gate) if x["key"] == "v5d.gold_render_oracle_frac"]
    assert r["verdict"] == "fail" and "rejected:elab_error" in r["source"]
    none = {**ORACLE, "n_checked": 0, "n_ok": 0, "gold_render_oracle_frac": None}
    (r,) = [x for x in s43d_measurements({"oracle": none}, gate) if x["key"] == "v5d.gold_render_oracle_frac"]
    assert r["verdict"] == "fail"                     # nothing checked is not a pass
    assert not [x for x in s43d_measurements({}, gate) if x["key"] == "v5d.gold_render_oracle_frac"]
