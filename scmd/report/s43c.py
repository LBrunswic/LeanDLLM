"""`[S43c]`'s rows — the corpus_v5c freeze: BASE is what the source writes, every refusal itemised.

Every row is READ from a producer's artifact and re-keyed with its provenance; nothing is computed
from prose. A missing input DROPS its rows, so the stage renders INCOMPLETE naming the key, never
green on a default. The producers, all on node1:

  the shard build     `<shard>/SUMMARY.json` (the build's counters) and `measurements.json`
                      (its `[S21]` rows); `manifest.json` (target pointers, `deps_by_module`)
  the shard arrays    `premise_len.off` (BASE size per row), `target.u16` (target pointers)
  the lexer audit     `tools/corpus/cited_outside_base.py --deps ... --records ...` JSON
  the compliance run  `tools/corpus/v5c_compliance.py` JSON: the constitution suite on the bundle
  the splits          `<shard>/splits.json` against `tests/fixtures/eval_populations.json`

`[S21]`'s rows the build judges on its own (`near_dup_frac`, `cross_library_dup_frac`) travel as
REPORT-ONLY companions with their `[S21]` verdict in the target string, exactly as `[S43]` carries
them (`scmd/report/s43.py`): the verdict stays with the gate that pre-registered it.
"""
from __future__ import annotations

from typing import Any, Mapping

S43C_DIR = "s43c_v1"

#: `[S21]` rows the build measured that the freeze carries unjudged, with their own verdict.
COMPANIONS: tuple[str, ...] = ("shard.near_dup_frac", "shard.cross_library_dup_frac",
                               "shard.novel_premise_violations", "shard.emitted_sorry_count")

#: corpus_v5b's size, for the report-only comparison row (`/data/scmd/shards/corpus_v5b`).
V5B_N_EXAMPLES = 698_736


def _row(key: str, measured: Any, target: Any, tol: Any, source: str,
         ok: bool | None = None) -> dict[str, Any]:
    """The row shape every stage pass produces. `ok=None` is a report-only row, never a silent pass."""
    return {"key": key, "measured": measured, "target": target, "tol": tol, "source": source,
            "verdict": "pass" if (ok is None or ok) else "fail"}


def s43c_measurements(detail: Mapping[str, Any], gate: Mapping[str, Any]) -> list[dict[str, Any]]:
    src = str(detail.get("source", "s43c-gate"))
    rows: list[dict[str, Any]] = []
    b: Mapping[str, Any] = detail.get("build") or {}

    if "n_examples" in detail:
        n = int(detail["n_examples"])
        rows.append(_row("shard.n_examples", n, "report-only: nothing pins the size (P10)", "—", src))
        rows.append(_row("v5c.rows_vs_v5b", round(n / V5B_N_EXAMPLES, 6),
                         f"report-only: v5c rows over corpus_v5b's {V5B_N_EXAMPLES:,}", "—", src))
    if detail.get("corpus_id"):
        rows.append(_row("shard.corpus_id", str(detail["corpus_id"]), "report-only: an identity",
                         "—", src))
    if b:
        n_blocks, n_emitted, n_dropped = (int(b.get("n_blocks", -1)), int(b.get("n_emitted", -1)),
                                          int(b.get("n_dropped", -1)))
        rows.append(_row("v5c.accounting_identity",
                         {"n_blocks": n_blocks, "n_emitted": n_emitted, "n_dropped": n_dropped},
                         "n_blocks == n_emitted + n_dropped (every refusal itemised, Article 7)",
                         "exact", src, ok=n_blocks == n_emitted + n_dropped and n_blocks > 0))
        refusals = {k: int(v) for k, v in sorted(b.items())
                    if k.startswith("n_") and isinstance(v, int) and v and k in
                    set(detail.get("drop_counters") or ())}
        rows.append(_row("v5c.refusals", refusals, "report-only: the itemised refusal counters",
                         "—", src))
        rows.append(_row("v5c.unk_rows", int(b.get("n_unk_rows", 0)),
                         f"<= {gate['unk_rows_max']}", "exact", src,
                         ok=int(b.get("n_unk_rows", 0)) <= int(gate["unk_rows_max"])))
        other = int((b.get("resolved_not_in_deps_by_class") or {}).get("other", 0))
        if "resolved_not_in_deps_by_class" in b:
            rows.append(_row("v5c.resolved_not_in_deps_other", other,
                             f"<= {gate['resolved_not_in_deps_other_max']}", "exact", src,
                             ok=other <= int(gate["resolved_not_in_deps_other_max"])))
            rows.append(_row("v5c.resolved_not_in_deps_by_class",
                             dict(sorted((b.get("resolved_not_in_deps_by_class") or {}).items())),
                             "report-only: the by-design classes (ambient, self, label)", "—", src))
        if "target_ref_unslotted_by_class" in b:
            t_other = int((b.get("target_ref_unslotted_by_class") or {}).get("other", 0))
            rows.append(_row("v5c.target_ref_unslotted_other", t_other,
                             f"<= {gate['target_ref_unslotted_other_max']}", "exact", src,
                             ok=t_other <= int(gate["target_ref_unslotted_other_max"])))
        if "unpointed_gold_frac" in b:
            rows.append(_row("v5c.unpointed_gold_frac", b["unpointed_gold_frac"],
                             "report-only: gold slots no proof OR target pointer names", "—", src))
        if int(b.get("n_gold_slots", 0)) and "n_unpointed_gold_slots_proof_only" in b:
            rows.append(_row("v5c.unpointed_gold_frac_proof_only",
                             round(int(b["n_unpointed_gold_slots_proof_only"])
                                   / int(b["n_gold_slots"]), 6),
                             "report-only: the pre-v5c definition (proof pointers alone)", "—", src))

    shard = detail.get("shard") or {}
    if "shard.sufficiency_frac" in shard:
        v = shard["shard.sufficiency_frac"]["measured"]
        rows.append(_row("v5c.sufficiency_frac", v, f">= {gate['sufficiency']}", "exact",
                         f"{src}; re-keyed from the build's shard.sufficiency_frac",
                         ok=float(v) >= float(gate["sufficiency"])))
    if "shard.leakage_count" in shard:
        v = shard["shard.leakage_count"]["measured"]
        rows.append(_row("v5c.leakage_count", v, f"<= {gate['leakage_max']}", "exact",
                         f"{src}; re-keyed from the build's shard.leakage_count",
                         ok=int(v) <= int(gate["leakage_max"])))
    for key in COMPANIONS:
        if key in shard:
            r = shard[key]
            rows.append(_row(key, r["measured"],
                             f"report-only here; [S21] judged it {r.get('verdict', '?')} against "
                             f"{r.get('target', '?')}", "—", f"{src}; the build's [S21] row"))

    if "max_base_k" in detail:
        k = int(detail["max_base_k"])
        rows.append(_row("v5c.max_base_k", k, f"<= {gate['k_max']}", "exact", src,
                         ok=k <= int(gate["k_max"])))
    if "n_target_pointers" in detail:
        n_ptr = int(detail["n_target_pointers"])
        rows.append(_row("v5c.target_pointers", n_ptr, f">= {gate['target_pointers_min']}",
                         "exact", src, ok=n_ptr >= int(gate["target_pointers_min"])))
        if detail.get("n_examples"):
            rows.append(_row("v5c.target_pointer_rows_frac",
                             round(int(detail.get("target_pointer_rows", 0))
                                   / int(detail["n_examples"]), 6),
                             "report-only: rows whose TARGET carries at least one pointer", "—",
                             src))

    audit = detail.get("audit") or {}
    if audit.get("rows"):
        n = int(audit["rows"])
        flt = round(int(audit.get("rows_flt_boundary", 0)) / n, 6)
        priv = round(int(audit.get("rows:private", 0)) / n, 6)
        rows.append(_row("v5c.rows_outside_base_flt_frac", flt,
                         f"<= {gate['rows_outside_base_flt_frac_max']}", "a lower-bound lexer "
                         "audit", src, ok=flt <= float(gate["rows_outside_base_flt_frac_max"])))
        rows.append(_row("v5c.rows_outside_base_private_frac", priv,
                         f"<= {gate['rows_outside_base_private_frac_max']}", "a lower-bound "
                         "lexer audit", src,
                         ok=priv <= float(gate["rows_outside_base_private_frac_max"])))
        rows.append(_row("v5c.rows_outside_base_frac", round(int(audit.get("rows_outside", 0)) / n,
                                                                 6),
                         "report-only: every class, instrument false positives included "
                         "([S43c.thresholds])", "—", src))

    comp = detail.get("compliance")
    if comp is not None:
        red = sorted(str(a) for a in comp.get("red_articles") or ())
        allowed = {str(a) for a in gate["compliance_red_articles_allowed"]}
        ran = int(comp.get("n_tests", 0)) > 0
        if gate.get("compliance_report_only"):
            # the maintainer's decision of 2026-09-28: a record, never a verdict, until the suite's
            # lexer is repaired. A suite that did not run is still a failure, not a record.
            rows.append(_row("v5c.compliance_red_articles", red,
                             f"report-only (maintainer 2026-09-28; C6 wanted a subset of "
                             f"{sorted(allowed)}; red outside it: {sorted(set(red) - allowed)})",
                             "—", src, ok=None if ran else False))
        else:
            rows.append(_row("v5c.compliance_red_articles", red,
                             f"a subset of {sorted(allowed)}", "exact", src,
                             ok=set(red) <= allowed and ran))

    if "frozen_eval_leak" in detail:
        leak = int(detail["frozen_eval_leak"])
        rows.append(_row("v5c.frozen_eval_population_leak", leak,
                         f"<= {gate['frozen_eval_population_leak_max']}", "exact", src,
                         ok=leak <= int(gate["frozen_eval_population_leak_max"])))
    return rows
