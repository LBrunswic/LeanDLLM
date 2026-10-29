"""`[S43e]`'s rows — corpus v5e: the Phase B database, its view, and the cst2k tokenizer.

Every row is READ from a producer's artifact and re-keyed with its provenance; nothing is computed
from prose. A missing input DROPS its rows, so the stage renders INCOMPLETE naming the key, never
green on a default. The producers, all on node1:

  the view audit    `python -m scmd.data.view.cli2 audit`: the database keys, identity, Article 14 per
                    arm, names, hygiene, companions, H, the splits' rows (`<view>/audit.json`)
  the probes        `python -m scmd.data.view.cli2 probes`: the surface tells per draw
                    (`<view>/probes.json`)
  the gold oracle   `python -m scmd.data.view.cli2 oracle`: the pinned sample decoded from the view and
                    checked by scmd-bench's rowcheck in KERNEL mode (`<view>/oracle.json`)
  cst2k             `tools/measure/cst2k_release.py measure`: the six certification rows and V
                    (`measurements.json`)

A key the producer could not measure (`None`) is DROPPED, not emitted as a pass: `definitional_share`
needs the database's per-row opaque needs (4C, `OPAQUE.jsonl`), which build 5 does not carry.

Every key below is a literal: `tools/measure/gate_key_producers.py` reads an f-string template as
producing every key it matches.
"""
from __future__ import annotations

from typing import Any, Mapping

S43E_DIR = "s43e_v1"


def _row(key: str, measured: Any, target: Any, tol: Any, source: str,
         ok: bool | None = None) -> dict[str, Any]:
    """The row shape every stage pass produces. `ok=None` is a report-only row, never a silent pass."""
    return {"key": key, "measured": measured, "target": target, "tol": tol, "source": source,
            "verdict": "pass" if (ok is None or ok) else "fail"}


def _ge(key: str, v: Any, bound: Any, src: str, what: str = "") -> dict[str, Any]:
    return _row(key, v, f">= {bound}" + (f" ({what})" if what else ""), "exact", src,
                ok=v is not None and float(v) >= float(bound))


def _le(key: str, v: Any, bound: Any, src: str, what: str = "") -> dict[str, Any]:
    return _row(key, v, f"<= {bound}" + (f" ({what})" if what else ""), "exact", src,
                ok=v is not None and float(v) <= float(bound))


def _eq(key: str, v: Any, want: Any, src: str, what: str = "") -> dict[str, Any]:
    return _row(key, v, f"== {str(want).lower() if isinstance(want, bool) else want}"
                + (f" ({what})" if what else ""), "exact", src, ok=v == want)


def _rpt(key: str, v: Any, what: str, src: str) -> dict[str, Any]:
    return _row(key, v, f"report-only: {what}", "—", src)


def audit_rows(a: Mapping[str, Any], gate: Mapping[str, Any], src: str, *,
               pinned_database_id: str | None) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    db = a.get("v5e.database_id")
    if db is not None:
        rows.append(_row("v5e.database_id", db, f"== {pinned_database_id} (the Phase B release this block pins)",
                         "exact", src, ok=db == pinned_database_id))
    if a.get("v5e.db_verify_ok") is not None:
        rows.append(_eq("v5e.db_verify_ok", a["v5e.db_verify_ok"], bool(gate["db_verify_ok"]),
                        src + "; the release's VALIDATE.json"))
    if a.get("v5e.db_row_check_kernel") is not None:
        rows.append(_eq("v5e.db_row_check_kernel", a["v5e.db_row_check_kernel"], bool(gate["db_row_check_kernel"]),
                        src + "; the release's features"))
    if a.get("v5e.db_after_colon_frac") is not None:
        ac = a.get("db_after_colon_rows") or {}
        rows.append(_ge("v5e.db_after_colon_frac", a["v5e.db_after_colon_frac"], gate["db_after_colon_frac"],
                        f"{src}; over the SERVED (ok) text rows, {ac.get('ok_with_split')} of {ac.get('ok')} "
                        f"(ruled 2026-10-05); over ok and refused rows "
                        f"{a.get('db_after_colon_frac_ok_and_refused')}", "every served row's colon split recorded"))
    if a.get("v5e.db_referenced_definitions_with_equations_frac") is not None:
        d = a.get("db_referenced_definitions") or {}
        rows.append(_ge("v5e.db_referenced_definitions_with_equations_frac",
                        a["v5e.db_referenced_definitions_with_equations_frac"],
                        gate["db_referenced_definitions_with_equations_frac_min"],
                        f"{src}; the reader's population, {d.get('missing')} missing of "
                        f"{(d.get('referenced') or 0) + (d.get('statement_step') or 0)}"))
    if a.get("v5e.db_structures_rederived") is not None:
        rows.append(_eq("v5e.db_structures_rederived", a["v5e.db_structures_rederived"],
                        bool(gate["db_structures_rederived"]), src + "; the release's verify"))
    if a.get("v5e.target_identity_frac") is not None:
        rows.append(_ge("v5e.target_identity_frac", a["v5e.target_identity_frac"], gate["target_identity_frac"],
                        src + "; print: decodes byte for byte to its faithful print; term: parses back to "
                              "dag/alpha.b16"))
    if a.get("v5e.slot_identity_frac") is not None:
        si = a.get("slot_identity") or {}
        rows.append(_ge("v5e.slot_identity_frac", a["v5e.slot_identity_frac"], gate["slot_identity_frac"],
                        f"{src}; {si.get('slots')} slots, {si.get('segments')} segments "
                        f"{si.get('segment_families')}, companions included"))
    n = (a.get("assembled_sample") or {}).get("n_rows")
    for key, arm in (("v5e.write_set_in_base_frac.none", "none"),
                     ("v5e.write_set_in_base_frac.lean_core", "lean_core"),
                     ("v5e.write_set_in_base_frac.top100", "top100")):
        v = a.get(key)
        if v is not None:
            rows.append(_ge(key, v, gate["write_set_in_base_frac"],
                            f"{src}; {n} assembled rows of arm {arm}; with W re-derived from the database "
                            f"{a.get('write_set_in_base_frac_db.' + arm)}"))
    if a.get("v5e.cutoff_proof_independent") is not None:
        rows.append(_eq("v5e.cutoff_proof_independent", a["v5e.cutoff_proof_independent"],
                        bool(gate["cutoff_proof_independent"]),
                        f"{src}; {a.get('cutoff_proof_independent_mismatches')} of {n} differ with the proof "
                        "and W withheld"))
    for key, bound in (("v5e.spelled_names", "spelled_names_max"),
                       ("v5e.reference_violations", "reference_violations_max"),
                       ("v5e.anon_on_shown_constant", "anon_on_shown_constant_max"),
                       ("v5e.view_comment_rows", "view_comment_rows_max"),
                       ("v5e.unk_rows", "unk_rows_max")):
        if a.get(key) is not None:
            rows.append(_le(key, int(a[key]), gate[bound], src))
    if a.get("v5e.shown_definitions_with_equations_frac") is not None:
        sl = a.get("shown_definitions_with_lemmas") or {}
        rows.append(_ge("v5e.shown_definitions_with_equations_frac", a["v5e.shown_definitions_with_equations_frac"],
                        gate["shown_definitions_with_equations_frac"],
                        f"{src}; over the shown definitions whose lemmas are ENCODABLE (ruled 2026-10-05): "
                        f"{sl.get('carrying_equations')} of {sl.get('slots')} shown slots, arm none"))
    if a.get("v5e.index_overflow_frac") is not None:
        rows.append(_le("v5e.index_overflow_frac", a["v5e.index_overflow_frac"], gate["index_overflow_frac_max"],
                        f"{src}; examples with an overflowed constant at the spec's H; by H "
                        f"{a.get('index_overflow_share_by_H')}, within Lt/Lp "
                        f"{a.get('index_overflow_share_by_H_within_lt_lp')}", "D1's rule, which sets H"))
    for key, bound in (("v5e.alpha_dups_within_train", "alpha_dups_within_train_max"),
                       ("v5e.cross_split_alpha_twins", "cross_split_alpha_twins_max"),
                       ("v5e.novel_premises_auc_deviation", "novel_premises_auc_deviation_max")):
        if a.get(key) is not None:
            rows.append(_le(key, a[key], gate[bound], src + "; the view's splits.json audit"))
    # report-only
    for key, what in (("v5e.family_shares", "targets and universe slots by family"),
                      ("v5e.out_of_context_indices", "per example q50/q90/q99/max: distinct constants no row shows"),
                      ("v5e.context_rows_by_role", "context rows by role, arm none"),
                      ("v5e.definitional_share", "D5's bucket (needs the database's per-row needs, 4C)"),
                      ("v5e.shown_definitions_without_lemmas",
                       "distinct shown definitions Lean gives no lemma"),
                      ("v5e.shown_definitions_unencodable_lemmas",
                       "distinct shown definitions whose every lemma cst2k cannot encode"),
                      ("v5e.H", "D1's rule over what assembly injects")):
        if a.get(key) is not None:
            v = a[key]
            if key == "v5e.shown_definitions_without_lemmas":
                d = a.get("shown_definitions_without_lemmas") or {}
                what += (f": {d.get('slots')} shown slots; in D4's population {d.get('constants_in_d4_population')} "
                         f"{d.get('d4_population')}")
            if key == "v5e.shown_definitions_unencodable_lemmas":
                d = a.get("shown_definitions_unencodable_lemmas") or {}
                what += f": {d.get('slots')} shown slots, by reason {d.get('by_reason')}"
            if key == "v5e.definitional_share":
                d = a.get("definitional_share") or {}
                what += (f": rows whose proof needs a body (all-opaque level), {d.get('needs_body_rows')} of "
                         f"{d.get('rows')}; OPAQUE.jsonl sha256 {str(d.get('sha256', ''))[:16]}")
            rows.append(_rpt(key, v, what, src))
    return rows


def probe_rows(p: Mapping[str, Any], gate: Mapping[str, Any], src: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    v = p.get("v5e.surface_probe_auc_folded_max")
    if v is not None:
        d = (p.get("draws") or {})
        default = next(iter(d.values()), {}) if d else {}
        rows.append(_le("v5e.surface_probe_auc_folded_max", v, gate["surface_probe_auc_folded_max"],
                        f"{src}; the largest folded within-example AUC of a single probe, default draw, "
                        f"epoch {p.get('epoch')}, seed {p.get('seed')}, {p.get('n_rows')} rows; combined "
                        f"logistic {p.get('surface_probe_combined_folded')}; by probe "
                        + ", ".join(f"{k} {x.get('folded')}" for k, x in (default.get("probes") or {}).items())))
    h = p.get("v5e.retrieval_hard_tier_tell")
    if h is not None:
        rows.append(_rpt("v5e.retrieval_hard_tier_tell", h, "the retrieval-hard tier's largest folded tell", src))
    return rows


def oracle_rows(o: Mapping[str, Any], gate: Mapping[str, Any], src: str) -> list[dict[str, Any]]:
    f = o.get("v5e.gold_oracle_whole_view_frac")
    if f is None:
        return []
    pins = o.get("pins") or {}
    where = (f"kernel mode, scmd-bench {str(pins.get('scmd_bench_commit', '?'))[:12]}, toolchain "
             f"{pins.get('toolchain')}; {o.get('accepted')} of {o.get('n_view_rows')} pinned view rows "
             f"accepted; pinned {o.get('sample', {}).get('n')} (seed {o.get('sample', {}).get('seed')}): "
             + ", ".join(f"{k} {v}" for k, v in sorted((o.get("outcomes") or {}).items())))
    return [_ge("v5e.gold_oracle_whole_view_frac", f, gate["gold_oracle_whole_view_frac"], f"{src}; {where}",
                "decoded gold proofs accepted, exact or alpha, with the axiom audit")]


def cst2k_rows(m: Mapping[str, Any], gate: Mapping[str, Any], src: str) -> list[dict[str, Any]]:
    by = {r["key"]: r for r in m.get("rows", [])}
    rows: list[dict[str, Any]] = []
    tid = str(m.get("tokenizer_id", ""))[:16]
    s = f"{src}; artifact {tid}, stage {m.get('stage')}"
    if "v5e.cst2k_round_trip_frac" in by:
        r = by["v5e.cst2k_round_trip_frac"]
        rows.append(_ge("v5e.cst2k_round_trip_frac", r["measured"], gate["cst2k_round_trip_frac"],
                        f"{s}; {r.get('n')} texts {r.get('by_stream')}"))
    if "v5e.cst2k_unk" in by:
        rows.append(_le("v5e.cst2k_unk", by["v5e.cst2k_unk"]["measured"], gate["cst2k_unk_max"], s))
    if "v5e.cst2k_spelled_constants" in by:
        r = by["v5e.cst2k_spelled_constants"]
        rows.append(_le("v5e.cst2k_spelled_constants", r["measured"], gate["cst2k_spelled_constants_max"],
                        f"{s}; hits by class {r.get('hits_by_class')}"))
    if "v5e.cst2k_span_alignment_frac" in by:
        r = by["v5e.cst2k_span_alignment_frac"]
        rows.append(_ge("v5e.cst2k_span_alignment_frac", r["measured"], gate["cst2k_span_alignment_frac_min"],
                        f"{s}; {r.get('n_spans')} outermost tactic spans"))
    if "v5e.cst2k_pure_parity" in by:
        rows.append(_eq("v5e.cst2k_pure_parity", by["v5e.cst2k_pure_parity"]["measured"],
                        bool(gate["cst2k_pure_parity"]), s))
    if "v5e.cst2k_fit_text_certified" in by:
        r = by["v5e.cst2k_fit_text_certified"]
        rows.append(_eq("v5e.cst2k_fit_text_certified", r["measured"], bool(gate["cst2k_fit_text_certified"]),
                        f"{s}; {r.get('detail')}"))
    if "v5e.V" in by:
        r = by["v5e.V"]
        rows.append(_rpt("v5e.V", r["measured"], f"cst2k's rule: 2,048, or 2,560 if the base exceeds 1,536 "
                         f"(base {r.get('base')}, {r.get('n_merges')} merges)", s))
    return rows


def s43e_measurements(detail: Mapping[str, Any], gate: Mapping[str, Any]) -> list[dict[str, Any]]:
    src = str(detail.get("source", "s43e-gate"))
    rows: list[dict[str, Any]] = []
    if detail.get("audit"):
        rows += audit_rows(detail["audit"], gate, f"{src}; {detail.get('audit_path', '')}",
                           pinned_database_id=detail.get("pinned_database_id"))
    if detail.get("probes"):
        rows += probe_rows(detail["probes"], gate, f"{src}; {detail.get('probes_path', '')}")
    if detail.get("oracle"):
        rows += oracle_rows(detail["oracle"], gate, f"{src}; {detail.get('oracle_path', '')}")
    if detail.get("cst2k"):
        rows += cst2k_rows(detail["cst2k"], gate, f"{src}; {detail.get('cst2k_path', '')}")
    return rows


__all__ = ["S43E_DIR", "s43e_measurements", "audit_rows", "probe_rows", "oracle_rows", "cst2k_rows"]
