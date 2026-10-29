"""`[S43e]`'s emitter (`scmd/report/s43e.py`): every row is read from a producer's artifact, a bound
is the signed threshold, an unmeasured key is DROPPED (never a pass on a default), and every required
key can be produced by its literal name."""
from __future__ import annotations

import tomllib
from pathlib import Path

from scmd.report.s43e import s43e_measurements

REPO = Path(__file__).resolve().parents[2]
GATES = tomllib.loads((REPO / "config" / "gates.toml").read_text())
GATE = GATES["S43e"]["thresholds"]
DB = "0b031c70b0ae2a672cf2dfcaa2d08dba827eb858b5475e24741334b4cddaed0a"


def _audit(**over):
    a = {"v5e.database_id": DB, "v5e.db_verify_ok": True, "v5e.db_row_check_kernel": True,
         "v5e.db_after_colon_frac": 1.0, "v5e.db_referenced_definitions_with_equations_frac": 0.999,
         "v5e.db_structures_rederived": True, "v5e.target_identity_frac": 1.0, "v5e.slot_identity_frac": 1.0,
         "v5e.write_set_in_base_frac.none": 1.0, "v5e.write_set_in_base_frac.lean_core": 1.0,
         "v5e.write_set_in_base_frac.top100": 1.0, "v5e.cutoff_proof_independent": True,
         "v5e.spelled_names": 0, "v5e.reference_violations": 0, "v5e.anon_on_shown_constant": 0,
         "v5e.view_comment_rows": 0, "v5e.unk_rows": 0, "v5e.shown_definitions_with_equations_frac": 1.0,
         "v5e.index_overflow_frac": 0.0, "v5e.alpha_dups_within_train": 0, "v5e.cross_split_alpha_twins": 0,
         "v5e.novel_premises_auc_deviation": 0.01, "v5e.family_shares": {}, "v5e.out_of_context_indices": [1],
         "v5e.context_rows_by_role": {}, "v5e.definitional_share": 0.5,
         "v5e.shown_definitions_without_lemmas": 5, "v5e.shown_definitions_unencodable_lemmas": 8,
         "v5e.H": 512}
    a.update(over)
    return a


def _cst2k():
    keys = ["v5e.cst2k_round_trip_frac", "v5e.cst2k_unk", "v5e.cst2k_spelled_constants",
            "v5e.cst2k_span_alignment_frac", "v5e.cst2k_pure_parity", "v5e.cst2k_fit_text_certified", "v5e.V"]
    vals = [1.0, 0, 0, 0.997, True, True, 2560]
    return {"rows": [{"key": k, "measured": v} for k, v in zip(keys, vals)], "tokenizer_id": "x", "stage": "fitted"}


def _all(**over):
    return {"audit": _audit(**over), "probes": {"v5e.surface_probe_auc_folded_max": 0.53,
                                               "v5e.retrieval_hard_tier_tell": 0.6},
            "oracle": {"v5e.gold_oracle_whole_view_frac": 1.0, "accepted": 10, "n_view_rows": 10},
            "cst2k": _cst2k(), "pinned_database_id": DB}


def test_every_required_key_is_emitted_and_passes_on_passing_inputs():
    rows = s43e_measurements(_all(), GATE)
    keys = {r["key"] for r in rows}
    assert set(GATES["S43e"]["required_measurements"]) <= keys
    assert "v5e.shown_definitions_unencodable_lemmas" in GATES["S43e"]["required_measurements"]
    assert all(r["verdict"] == "pass" for r in rows), [r for r in rows if r["verdict"] != "pass"]


def test_each_bound_fails_where_the_signed_threshold_says():
    for key, bad in (("v5e.index_overflow_frac", 0.002), ("v5e.target_identity_frac", 0.99999),
                     ("v5e.db_after_colon_frac", 0.999946), ("v5e.spelled_names", 1),
                     ("v5e.write_set_in_base_frac.top100", 0.9999), ("v5e.cutoff_proof_independent", False),
                     ("v5e.shown_definitions_with_equations_frac", 0.9995)):
        rows = {r["key"]: r for r in s43e_measurements(_all(**{key: bad}), GATE)}
        assert rows[key]["verdict"] == "fail", key
    rows = {r["key"]: r for r in s43e_measurements(_all(**{"v5e.database_id": "other"}), GATE)}
    assert rows["v5e.database_id"]["verdict"] == "fail"
    d = _all()
    d["probes"]["v5e.surface_probe_auc_folded_max"] = 0.6012               # over the amended 0.60
    assert {r["key"]: r for r in s43e_measurements(d, GATE)}["v5e.surface_probe_auc_folded_max"]["verdict"] == "fail"
    d["probes"]["v5e.surface_probe_auc_folded_max"] = 0.5609               # the measurement the amendment followed
    assert {r["key"]: r for r in s43e_measurements(d, GATE)}["v5e.surface_probe_auc_folded_max"]["verdict"] == "pass"


def test_an_unmeasured_key_is_dropped_not_passed():
    rows = {r["key"] for r in s43e_measurements(_all(**{"v5e.definitional_share": None,
                                                         "v5e.index_overflow_frac": None}), GATE)}
    assert "v5e.definitional_share" not in rows and "v5e.index_overflow_frac" not in rows
    d = _all()
    d["oracle"] = {"v5e.gold_oracle_whole_view_frac": None}
    assert "v5e.gold_oracle_whole_view_frac" not in {r["key"] for r in s43e_measurements(d, GATE)}
    assert not s43e_measurements({}, GATE)
