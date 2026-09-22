"""`[S42]`'s rows — corpus_v5 extraction: the resolver control, the cross-revision axis, and the
shard-level guarantees re-measured on the v5 population.

Every row here is READ from a producer's artifact and re-keyed with its provenance; nothing is
computed from prose. Absent producers DROP their rows so the stage renders INCOMPLETE naming the
key (`s16-gate --pass1-from`'s designed behaviour), never green on a default.

  extract.resolver_vs_imports_agree_frac        tools/measure/v5_resolver_control.py (strong form)
  extract.resolver_vs_flt_imports_subset_frac   the same tool (weak form)
  extract.cross_revision_dup_frac               tools/measure/v5_cross_revision.py (report-only)
  extract.near_dup                              the shard build's `shard.near_dup_frac` (report-only
                                                on first sight — `near_dup_report_only = true`)
  extract.k64_coverage                          `summarise_deps` over the canonical deps.jsonl
  extract.k_coverage_at_arm_k                   the same, at the arm's K (`k_coverage_min_at_arm_k`)
  extract.sufficiency                           the shard build's `shard.sufficiency_frac`
  extract.leakage                               the shard build's `shard.leakage_count`
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

S42_DIR = "s42_v1"


def _row(key: str, measured: Any, target: Any, tol: Any, source: str,
         ok: bool | None = None) -> dict[str, Any]:
    return {"key": key, "measured": measured, "target": target, "tol": tol, "source": source,
            "verdict": "pass" if (ok is None or ok) else "fail"}


def _by_key(path: str | Path | None) -> dict[str, dict[str, Any]]:
    """`{key: row}` from a producer's JSON — either `{"measurements": [...]}` or a bare list."""
    if not path:
        return {}
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = doc["measurements"] if isinstance(doc, dict) else doc
    return {r["key"]: r for r in rows}


def s42_measurements(detail: Mapping[str, Any], gate: Mapping[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    host = detail.get("host", "?")

    res = detail.get("resolver") or {}
    for key in ("extract.resolver_vs_imports_agree_frac", "extract.resolver_vs_flt_imports_subset_frac"):
        if key in res:
            r = res[key]
            lo = float(gate["resolver_vs_imports_agree_frac_min"] if "imports_agree" in key
                       else gate["resolver_vs_flt_imports_subset_frac_min"])
            v = r["measured"]
            rows.append(_row(key, v, f">= {lo}", "frac", r.get("source", "resolver control"),
                             v is not None and float(v) >= lo))
    for key in ("extract.resolver_vs_imports_n", "extract.resolver_vs_flt_imports_n",
                "extract.resolver_dep_in_closure_frac", "extract.resolver_unresolved_dep_names",
                "extract.resolver_targets_scored", "extract.resolver_targets_import_mathlib_root",
                "extract.resolver_targets_import_any_mathlib_module"):
        if key in res:
            rows.append(_row(key, res[key]["measured"], "report-only", res[key].get("tol", "—"),
                             res[key].get("source", "resolver control")))

    xr = detail.get("cross_revision") or {}
    if "extract.cross_revision_dup_frac" in xr:
        r = xr["extract.cross_revision_dup_frac"]
        rows.append(_row("extract.cross_revision_dup_frac", r["measured"],
                         "report-only (first sight; `cross_revision_dup_frac_report_only = true`)",
                         "frac", r.get("source", "cross-revision")))
        if "extract.cross_revision_distribution" in xr:
            d = xr["extract.cross_revision_distribution"]
            rows.append(_row("extract.cross_revision_distribution", d["measured"], "report-only",
                             "count", d.get("source", "cross-revision")))

    sh = detail.get("shard") or {}
    src_sh = f"the shard build's measurements ({detail.get('shard_path', '?')}) [m] {host}"
    if "shard.sufficiency_frac" in sh:
        v = float(sh["shard.sufficiency_frac"]["measured"])
        rows.append(_row("extract.sufficiency", v, float(gate["sufficiency"]), "exact", src_sh,
                         v >= float(gate["sufficiency"])))
    if "shard.leakage_count" in sh:
        v = int(sh["shard.leakage_count"]["measured"])
        rows.append(_row("extract.leakage", v, f"<= {gate['leakage_max']}", "count", src_sh,
                         v <= int(gate["leakage_max"])))
    if "shard.near_dup_frac" in sh:
        v = sh["shard.near_dup_frac"]["measured"]
        rows.append(_row("extract.near_dup", v, "report-only (first sight on a two-revision "
                         "population; v2/v3's 0.002648 / 0.002657 are provenance, not a bound)",
                         "frac", src_sh))

    cov = detail.get("k_coverage") or {}
    if cov:
        src_cov = f"summarise_deps over {detail.get('deps_path', '?')} [m] {host}"
        k64 = float(cov.get("64", 0.0))
        rows.append(_row("extract.k64_coverage", round(k64, 6), f">= {gate['k64_coverage_min']}",
                         "frac", src_cov, k64 >= float(gate["k64_coverage_min"])))
        arm_k = str(detail.get("arm_k", 64))
        if arm_k in cov:
            ka = float(cov[arm_k])
            rows.append(_row("extract.k_coverage_at_arm_k", {"k": int(arm_k), "coverage": round(ka, 6)},
                             f">= {gate['k_coverage_min_at_arm_k']} at the arm's K", "frac", src_cov,
                             ka >= float(gate["k_coverage_min_at_arm_k"])))
    return rows
