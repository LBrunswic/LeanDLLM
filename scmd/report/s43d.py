"""`[S43d]`'s rows — corpus_v5d: the tokenizer-agnostic database, and the first view of it.

Every row is READ from a producer's artifact and re-keyed with its provenance; nothing is computed
from prose. A missing input DROPS its rows, so the stage renders INCOMPLETE naming the key, never
green on a default. The producers, all on node1:

  the database audit  `tools/corpus/v5d_db_audit.py <release> <json>`: the vendored scmd-bench
                      reader's `verify()` re-run, the text rows' refusals, LeanDLLM's own comment
                      lexer over every render and proof, every occurrence's provenance, and the
                      release's own accounting (`ELAB.json`, `SOURCES.json`)
  the view build      plan D-1/D-3. Not yet written, so the view rows are not emitted.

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


def s43d_measurements(detail: Mapping[str, Any], gate: Mapping[str, Any]) -> list[dict[str, Any]]:
    src = str(detail.get("source", "s43d-gate"))
    rows: list[dict[str, Any]] = []
    if detail.get("db_audit"):
        rows += database_rows(detail["db_audit"], gate, f"{src}; {detail.get('db_audit_path', '')}")
    return rows
