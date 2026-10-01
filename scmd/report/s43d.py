"""`[S43d]`'s rows — corpus_v5d: the tokenizer-agnostic database, and the first view of it.

Every row is READ from a producer's artifact and re-keyed with its provenance; nothing is computed
from prose. A missing input DROPS its rows, so the stage renders INCOMPLETE naming the key, never
green on a default. The producers, all on node1:

  the database audit  `tools/corpus/v5d_db_audit.py <release> <json>`: the vendored scmd-bench
                      reader's `verify()` re-run, the text rows' refusals, LeanDLLM's own comment
                      lexer over every render and proof, every occurrence's provenance, and the
                      release's own accounting (`ELAB.json`, `SOURCES.json`)
  the view audit      `python -m scmd.data.view.audit <shard> <database> <tokenizer> <json>`: the
                      built view re-derived from the database by paths the builder does not use
  the gold oracle     `python -m scmd.data.view.cli oracle --view <shard> …`: the pinned 1,000 decoded
                      from the view and checked by Lean through scmd-bench's `scmdb rowcheck`

The row populations are the theorems the source writes in an elaborated module (`ok` + `refused`
text rows): the definition the pre-registration's probe used (scmd-bench `probes/refusal_rates.py`).
`db_strip_fail_frac` is an UPPER bound (the audit's docstring says why), and its row says so.
"""
from __future__ import annotations

from typing import Any, Mapping

S43D_DIR = "s43d_v1"

#: The database rows `[S43d]` declares, each emitted only from the audit.
DB_KEYS: tuple[str, ...] = (
    "v5d.database_id", "v5d.db_verify_ok", "v5d.db_render_fail_frac", "v5d.db_elab_failed_frac",
    "v5d.db_elab_mismatch", "v5d.db_strip_fail_frac", "v5d.db_row_check_refused_frac",
    "v5d.db_ilean_agreement_frac", "v5d.db_env_type_agreement_frac", "v5d.db_comment_chars",
    "v5d.db_text_provenance_occurrences", "v5d.db_noncanonical_locals")


def _row(key: str, measured: Any, target: Any, tol: Any, source: str,
         ok: bool | None = None) -> dict[str, Any]:
    """The row shape every stage pass produces. `ok=None` is a report-only row, never a silent pass."""
    return {"key": key, "measured": measured, "target": target, "tol": tol, "source": source,
            "verdict": "pass" if (ok is None or ok) else "fail"}


def _frac(n: int, d: int) -> float | None:
    return round(n / d, 6) if d else None


def database_rows(db: Mapping[str, Any], gate: Mapping[str, Any], src: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    pinned = gate.get("database_id")
    rows.append(_row("v5d.database_id", db["database_id"],
                     f"== {pinned}" if pinned else "report-only: an identity (no release is pinned yet)",
                     "exact", src, ok=(db["database_id"] == pinned) if pinned else None))
    v = db.get("verify")
    if v is not None:
        rows.append(_row("v5d.db_verify_ok", {"ok": v["ok"], "failed": v["failed"]},
                         f"== {str(gate['db_verify_ok']).lower()} (every scmdb/4 check, re-run here by "
                         "the vendored reader)", "exact", f"{src}; reader sha256 {db['reader_sha256'][:16]}",
                         ok=bool(v["ok"]) == bool(gate["db_verify_ok"])))
    r = db["rows"]
    w = int(r["written"])
    for key, n, bound in (("v5d.db_render_fail_frac", r["render_fail"], "db_render_fail_frac_max"),
                          ("v5d.db_row_check_refused_frac", r["row_check_refused"],
                           "db_row_check_refused_frac_max")):
        f = _frac(int(n), w)
        rows.append(_row(key, f, f"<= {gate[bound]}", "exact",
                         f"{src}; {n} of the {w} theorems the source writes (ok + refused)",
                         ok=f is not None and f <= float(gate[bound])))
    st = db["strip_fail_upper"]
    f = _frac(int(st["n"]), w)
    rows.append(_row("v5d.db_strip_fail_frac", f, f"<= {gate['db_strip_fail_frac_max']}", "exact",
                     f"{src}; UPPER BOUND: refused rows whose raw (blanked, un-renamed) row also failed "
                     f"and whose proof span held a comment, {st['n']} of {w}",
                     ok=f is not None and f <= float(gate["db_strip_fail_frac_max"])))
    el = db.get("elab")
    if el:
        tot = el["totals"]
        f = _frac(len(el["failed"]), int(el["n_selected"]))
        rows.append(_row("v5d.db_elab_failed_frac", f, f"<= {gate['db_elab_failed_frac_max']}", "exact",
                         f"{src}; ELAB.json: {len(el['failed'])} of {el['n_selected']} selected modules",
                         ok=f is not None and f <= float(gate["db_elab_failed_frac_max"])))
        mism = int(tot["n_consts"]) - int(tot["n_type_equal"])
        rows.append(_row("v5d.db_elab_mismatch", mism, f"<= {gate['db_elab_mismatch_max']}", "exact",
                         f"{src}; ELAB.json: n_consts {tot['n_consts']} - n_type_equal {tot['n_type_equal']}",
                         ok=mism <= int(gate["db_elab_mismatch_max"])))
        f = _frac(int(tot["n_type_equal"]), int(tot["n_consts"]))
        rows.append(_row("v5d.db_env_type_agreement_frac", f,
                         f"== {gate['db_env_type_agreement_frac']}", "exact",
                         f"{src}; ELAB.json: every re-elaborated constant's type against its olean",
                         ok=f is not None and f >= float(gate["db_env_type_agreement_frac"])))
        so = db.get("sources")
        if so:
            f = _frac(int(so["n_modules"]), int(el["n_elaborated"]))
            rows.append(_row("v5d.db_ilean_agreement_frac", f,
                             f"== {gate['db_ilean_agreement_frac']}", "exact",
                             f"{src}; SOURCES.json: the stage seals only modules whose original "
                             f"occurrences equal their .ilean, {so['n_modules']} of {el['n_elaborated']}",
                             ok=f is not None and f >= float(gate["db_ilean_agreement_frac"])))
    c = db["comments"]
    n_chars = int(c["render_chars"]) + int(c["proof_chars"])
    rows.append(_row("v5d.db_comment_chars", n_chars, f"<= {gate['db_comment_chars_max']}", "exact",
                     f"{src}; scmd.data.compliance.comment_spans over {c['n_renders']} renders and "
                     f"every served proof", ok=n_chars <= int(gate["db_comment_chars_max"])))
    n_text = int(db["occurrences"]["not_from_info_trees"])
    rows.append(_row("v5d.db_text_provenance_occurrences", n_text,
                     f"<= {gate['db_text_provenance_occurrences_max']}", "exact",
                     f"{src}; occurrences by provenance {db['occurrences']['by_prov']}",
                     ok=n_text <= int(gate["db_text_provenance_occurrences_max"])))
    nc = int(db["noncanonical_locals"])
    rows.append(_row("v5d.db_noncanonical_locals", nc, f"<= {gate['db_noncanonical_locals_max']}",
                     "exact", f"{src}; accepted renders' locals and every proof's renames",
                     ok=nc <= int(gate["db_noncanonical_locals_max"])))
    # report-only companions: what the fractions are fractions of
    rows.append(_row("v5d.db_rows_by_status", r["by_status"],
                     "report-only: every text row by status", "—", src))
    rows.append(_row("v5d.db_refused_by_check", r["refused_by_check"],
                     "report-only: every refused row by its row check's status", "—", src))
    return rows


#: The view rows `scmd.data.view.audit` produces, with the surface probes and the split rows it
#: carries. The gold oracle's row is `oracle_rows`'s.
VIEW_KEYS: tuple[str, ...] = (
    "v5d.view_id", "v5d.accounting_identity", "v5d.depth1_in_base_frac",
    "v5d.pointer_without_reference", "v5d.reference_token_violations", "v5d.view_comment_rows",
    "v5d.unk_rows", "v5d.unassemblable_rows", "v5d.gold_slot_universe_equal_frac",
    "v5d.tokenizer_fit_certified", "v5d.role_composition", "v5d.surface_probe_auc_max",
    "v5d.train_exact_alpha_dups", "v5d.train_structural_dups", "v5d.collapsed_concepts_per_row",
    "v5d.machine_generated_proof_token_frac", "v5d.theorem_shim_share",
    "v5d.cross_split_exact_twins", "v5d.frozen_eval_population_leak",
    "v5d.novel_premises_lexicographic_p")


def view_rows(va: Mapping[str, Any], gate: Mapping[str, Any], src: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    rows.append(_row("v5d.view_id", va["view_id"], "report-only: an identity", "exact", src))
    ident = va["accounting_identity"]
    rows.append(_row("v5d.accounting_identity", ident,
                     "database rows == view rows + every refusal (Article 7)", "exact", src,
                     ok=bool(ident["holds"])))
    f = va["depth1_in_base_frac"]
    rows.append(_row("v5d.depth1_in_base_frac", f, f"== {gate['depth1_in_base_frac']}", "exact",
                     f"{src}; recomputed from the database's spans by scmd.data.view.audit",
                     ok=f is not None and f >= float(gate["depth1_in_base_frac"])))
    for key, val, bound in (
            ("v5d.pointer_without_reference", va["pointer_without_reference"], "pointer_without_reference_max"),
            ("v5d.reference_token_violations", va["reference_token_violations"], "reference_token_violations_max"),
            ("v5d.view_comment_rows", va["view_comment_rows"], "view_comment_rows_max"),
            ("v5d.unk_rows", va["unk_rows"], "unk_rows_max"),
            ("v5d.unassemblable_rows", va["unassemblable_rows"], "unassemblable_rows_max")):
        rows.append(_row(key, int(val), f"<= {gate[bound]}", "exact", src, ok=int(val) <= int(gate[bound])))
    f = va["gold_slot_universe_equal_frac"]
    rows.append(_row("v5d.gold_slot_universe_equal_frac", f, f"== {gate['gold_slot_universe_equal_frac']}",
                     "exact", src, ok=f is not None and f >= float(gate["gold_slot_universe_equal_frac"])))
    tk = va.get("tokenizer")
    if tk is not None:
        ok = tk.get("fit_violation") is None
        rows.append(_row("v5d.tokenizer_fit_certified", ok,
                         f"== {str(gate['tokenizer_fit_certified']).lower()} (Article 13(a)2)", "exact",
                         f"{src}; tokenizer {tk.get('key')!r}: {tk.get('fit_violation') or 'certified'}",
                         ok=ok == bool(gate["tokenizer_fit_certified"])))
    sp = va.get("surface_probes")
    if sp is not None:
        m = sp.get("max_separation")
        rows.append(_row("v5d.surface_probe_auc_max", m, f"<= {gate['surface_probe_auc_max']}", "exact",
                         f"{src}; max over the four pre-registered probes of max(AUC, 1-AUC), gold vs "
                         f"distractor slots, epoch {sp.get('epoch')}, seed {sp.get('seed')}, "
                         f"{sp.get('n_rows')} rows: " + ", ".join(f"{k} {v.get('auc')}" for k, v in
                                                                   (sp.get("probes") or {}).items()),
                         ok=m is not None and m <= float(gate["surface_probe_auc_max"])))
    if "train_exact_alpha_dups" in va:
        n = int(va["train_exact_alpha_dups"])
        rows.append(_row("v5d.train_exact_alpha_dups", n, f"<= {gate['train_exact_alpha_dups_max']}",
                         "exact", f"{src}; over the WHOLE view (a superset of training) until a split exists",
                         ok=n <= int(gate["train_exact_alpha_dups_max"])))
    # literal keys, never an f-string template: `tools/measure/gate_key_producers.py` reads a
    # template as producing every key it matches, so one built from this stage's namespace prefix
    # and a loop variable would bless every [S43d] key, the unproduced ones included
    for row_key, key, what in (
            ("v5d.train_structural_dups", "train_structural_dups",
             "rows repeating an earlier row's statement, over the whole view"),
            ("v5d.collapsed_concepts_per_row", "collapsed_concepts_per_row",
             "gold slots whose tokens equal another gold slot's in the same row"),
            ("v5d.machine_generated_proof_token_frac", "machine_generated_proof_token_frac",
             "proof tokens in rows from the FLT package (AI-produced per its README); an upper bound"),
            ("v5d.theorem_shim_share", "theorem_shim_share",
             "database rows from Theorems.* (statement-only shims)")):
        if key in va:
            rows.append(_row(row_key, va[key], f"report-only: {what}", "—", src))
    sp = va.get("splits")
    if sp is not None:
        for key, val, bound in (("v5d.cross_split_exact_twins", sp["cross_split_exact_twins"],
                                 "cross_split_exact_twins_max"),
                                ("v5d.frozen_eval_population_leak", sp["frozen_eval_population_leak"],
                                 "frozen_eval_population_leak_max")):
            rows.append(_row(key, int(val), f"<= {gate[bound]}", "exact",
                             f"{src}; splits seed {sp.get('seed')}, {sp.get('frac')}", ok=int(val) <= int(gate[bound])))
        p = sp.get("novel_premises_lexicographic_p")
        rows.append(_row("v5d.novel_premises_lexicographic_p", p,
                         f">= {gate['novel_premises_lexicographic_p_min']} (held-out premise names are "
                         "not a lexicographic slice)", "exact", src,
                         ok=p is not None and p >= float(gate["novel_premises_lexicographic_p_min"])))
    if "role_composition" in va:
        rows.append(_row("v5d.role_composition", va["role_composition"],
                         "report-only: gold slots by database role", "—", src))
    return rows


def oracle_rows(oc: Mapping[str, Any], gate: Mapping[str, Any], src: str) -> list[dict[str, Any]]:
    """`v5d.gold_render_oracle_frac` (`scmd.data.view.oracle`). The fraction is over the pinned pairs
    that are view rows; every other pair is named in the row by why it is not one, never replaced."""
    f = oc.get("gold_render_oracle_frac")
    lean = oc.get("lean") or {}
    where = (f"scmd-bench {str(lean.get('scmd_bench_commit', '?'))[:12]}, spec {lean.get('spec', '?')}; "
             f"{oc.get('n_ok')}/{oc.get('n_checked')} checked pairs pass; pinned {oc.get('n_pinned')}: "
             + ", ".join(f"{k} {v}" for k, v in sorted((oc.get("by_status") or {}).items()))
             + (f"; failures {oc['failures']}" if oc.get("failures") else ""))
    return [_row("v5d.gold_render_oracle_frac", f, f"== {gate['gold_render_oracle_frac']} (decoded target "
                 "and proof accepted by Lean as the row, every reference token resolving to its "
                 "constant, nothing denoted outside BASE)", "exact", f"{src}; {where}",
                 ok=f is not None and f >= float(gate["gold_render_oracle_frac"]))]


def s43d_measurements(detail: Mapping[str, Any], gate: Mapping[str, Any]) -> list[dict[str, Any]]:
    src = str(detail.get("source", "s43d-gate"))
    rows: list[dict[str, Any]] = []
    if detail.get("db_audit"):
        rows += database_rows(detail["db_audit"], gate, f"{src}; {detail.get('db_audit_path', '')}")
    if detail.get("view_audit"):
        rows += view_rows(detail["view_audit"], gate, f"{src}; {detail.get('view_audit_path', '')}")
    if detail.get("oracle"):
        rows += oracle_rows(detail["oracle"], gate, f"{src}; {detail.get('oracle_path', '')}")
    return rows
