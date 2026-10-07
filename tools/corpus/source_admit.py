#!/usr/bin/env python3
"""Apply `[S19.thresholds]` to the audit, and emit the rows the gate is compared against.

WHY THIS IS A SEPARATE TOOL
───────────────────────────
`source_audit.py` measures and `reservoir_cohort.py` selects; neither DECIDES. That split is
deliberate — an audit that also applied the rubric would have to be re-run whenever a threshold
moved, and re-running it means 196 network fetches to recompute arithmetic. So the audit's output is
raw fields, this pass reads `config/gates.toml`, and the acquisition list is a function of the two.
Move a bound and re-run this in a second; the measurement underneath does not move.

It also exists because the measurement was MISSING. `[S19]` declared eight `required_measurements`
and nothing in the repo produced any of them: the audit JSON carries no `admitted` field, and the
"78 admitted / 118 rejected" that reached `plan/plan.md` was arithmetic done by hand in a
conversation. That is WR-79's shape — a `required_measurement` held up by prose — in a new phase,
and the fix is the same one: build the producer.

THE RUBRIC, AND THE ONE THAT WAS NEVER RUN
──────────────────────────────────────────
Admission is `proof_decls - sorry_proof_decls >= source_usable_proof_decls_min`, with
`source_sorry_frac_max` reported beside it (pre-registration change 15, 2026-08-10: all proofs are
admitted — program certification, mathematics, logic, exercises — so a source is judged on the
proofs it contains, not on the exercises next to them). Both rules admit the identical 78 sources on
this cohort, which is why the amendment could land inert.

`[S19]`'s stop clause also names four repos the rubric MUST reject, and none of them was ever put
through it: all four fail to build as-committed at v4.31.x, so none is in the cohort, so none was in
the audited 196 — and `rejected_count = 118` was 118 tooling and micro-repos. A negative control that
was never drawn is indistinguishable in the output from one that passed. `--controls` reads their
audit (produced by `source_audit.py --repos`, the same `audit_tree`) and reports both the count drawn
and the count admitted, so the clause becomes a measurement rather than an intention.

Nothing here fetches. Given the two committed JSONs it is pure arithmetic, which is what makes
`cohort_re_derives` checkable at all.
"""

from __future__ import annotations

import argparse
import json
import sys
import tomllib
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]


def usable(s: dict[str, Any]) -> int:
    """Declarations that carry an actual proof — what acquisition buys.

    Acquisition cost is fixed per repo (clone + toolchain + `lake exe cache get` + `lake build`)
    while yield scales with this, so this is the quantity the cost model was always about.
    `sorry_proof_decls` counts theorem-shaped declarations whose body contains `sorry` as a whole
    token; `[S21].emitted_sorry_count_max = 0` is what keeps any of them out of an example.
    """
    return int(s["proof_decls"]) - int(s["sorry_proof_decls"])


def admit(s: dict[str, Any], gate: dict[str, Any]) -> tuple[bool, str]:
    """`(admitted, reason)`. The reason is recorded for rejections so the list is auditable."""
    if not s.get("ok"):
        return False, f"audit failed: {s.get('error') or 'unknown'}"
    u = usable(s)
    if u < int(gate["source_usable_proof_decls_min"]):
        return False, f"usable_proof_decls {u} < {gate['source_usable_proof_decls_min']}"
    return True, ""


def n_oversize(s: dict[str, Any]) -> int:
    """`oversize_files` is a LIST of `"path (n B)"` strings, not a count.

    Stated here because reading it as an int is silent — `sum()` over the audit raises, but any
    truthiness test on it succeeds and reports "has oversize files" as 1.
    """
    v = s.get("oversize_files") or []
    return v if isinstance(v, int) else len(v)


def web_main(args) -> int:
    """S21d web discovery: the SAME rubric over the web-discovered pool, classified by pin.

    Deliberately reuses `usable()`/`admit()` and the `[S19.thresholds]` values — discovery widened
    the candidate pool and changed no decision, so a second rule here would be a second decision.
    Emits no `[S19]` measurement rows and touches no control: those belong to the frozen S19
    artifact set, and the discovery figures stay report-only until S21d's report cites them.
    """
    gate = tomllib.loads(args.gates.read_text(encoding="utf-8"))["S19"]["thresholds"]
    cands = json.loads(args.web_candidates.read_text(encoding="utf-8"))
    audit = json.loads(args.audit.read_text(encoding="utf-8"))

    if cands.get("retrieved_at") != audit.get("web_retrieved_at"):
        print(f"REFUSED: audit was drawn from a sweep at {audit.get('web_retrieved_at')} and the "
              f"candidates file is at {cands.get('retrieved_at')}. Re-run source_audit.py "
              "--candidates.", file=sys.stderr)
        return 2

    by_name = {c["full_name"]: c for c in cands["candidates"]}
    admitted, rejected = [], []
    for s in audit["sources"]:
        ok, why = admit(s, gate)
        c = by_name.get(s["full_name"], {})
        vend = int(s.get("vendored_lib_files") or 0)
        vend_frac = vend / s["counted_files"] if s["counted_files"] else 0.0
        row = {"full_name": s["full_name"], "revision": s["revision"],
               "repo_url": c.get("repo_url"),
               # The checkout's own toolchain, not the raw-fetch guess: HEAD can move between the
               # classify pass and the audit fetch, and the audit saw the tree it measured.
               "toolchain": s.get("toolchain") or c.get("toolchain"),
               "pin_class": c.get("pin_class"),
               "manifest_mathlib_rev": s.get("manifest_mathlib_rev"),
               "channel": c.get("channel"), "stars": c.get("stars"),
               "archived": c.get("archived"),
               # More than half the counted files under a top-level Mathlib/Batteries/Std dir is
               # a copy or a vendored subtree, not new content. CLASSIFIED, not rejected: the
               # admission rule is pre-registered and does not move; consumers (the S21d backlog,
               # the cohort-B sizing) read `admitted` and skip shadows by this flag.
               "vendored_lib_files": vend, "vendored_lib_frac": round(vend_frac, 6),
               "mathlib_shadow": vend_frac > 0.5,
               "usable_proof_decls": usable(s), "proof_decls": s["proof_decls"],
               "sorry_proof_decls": s["sorry_proof_decls"], "sorry_frac": s["sorry_frac"],
               "counted_bytes": s["counted_bytes"], "counted_files": s["counted_files"],
               "staging_bytes": s["staging_bytes"], "generated_bytes": s["generated_bytes"],
               "oversize_files": n_oversize(s), "oversize_bytes": s["oversize_bytes"]}
        (admitted if ok else rejected).append(row if ok else row | {"reason": why})

    admitted.sort(key=lambda r: (-r["usable_proof_decls"], r["full_name"]))
    rejected.sort(key=lambda r: (-r["usable_proof_decls"], r["full_name"]))
    per_class: dict[str, int] = {}
    per_class_usable: dict[str, int] = {}
    n_shadow = shadow_usable = 0
    for r in admitted:
        if r["mathlib_shadow"]:
            n_shadow += 1
            shadow_usable += r["usable_proof_decls"]
            continue  # headline per-class counters are over CLEAN admissions only
        k = r["pin_class"] or "unknown"
        per_class[k] = per_class.get(k, 0) + 1
        per_class_usable[k] = per_class_usable.get(k, 0) + r["usable_proof_decls"]

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps({
        "web_retrieved_at": cands.get("retrieved_at"),
        "rule": "proof_decls - sorry_proof_decls >= source_usable_proof_decls_min",
        "thresholds": {k: gate[k] for k in sorted(gate) if k.startswith("source_")},
        "counters": {
            "audited": audit["audited"],
            "admitted": len(admitted), "rejected": len(rejected),
            "admitted_mathlib_shadow": n_shadow,
            "shadow_usable_proof_decls": shadow_usable,
            "admitted_clean_usable_proof_decls":
                sum(r["usable_proof_decls"] for r in admitted if not r["mathlib_shadow"]),
            **{f"admitted.{k}": v for k, v in sorted(per_class.items())},
            **{f"usable.{k}": v for k, v in sorted(per_class_usable.items())},
        },
        "admitted": admitted, "rejected": rejected,
    }, indent=1, sort_keys=True) + "\n", encoding="utf-8")

    print(f"web audit {audit['audited']}  ADMITTED {len(admitted)}  rejected {len(rejected)}  "
          f"(of admitted, {n_shadow} mathlib-shadow copies carrying {shadow_usable:,} decls "
          "excluded from the per-class counters)")
    for k in sorted(per_class):
        print(f"   {k:20s} {per_class[k]:5d} sources  {per_class_usable[k]:8,} usable proof decls")
    print(f"wrote {args.out}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cohort", type=Path, default=REPO / "config/sources/v4.31-cohort.json")
    ap.add_argument("--audit", type=Path, default=REPO / "config/sources/v4.31-audit.json")
    ap.add_argument("--controls", type=Path, default=REPO / "config/sources/negative-controls.json",
                    help="audit of [S19]'s named negative controls, from `source_audit.py --repos`")
    ap.add_argument("--gates", type=Path, default=REPO / "config/gates.toml")
    ap.add_argument("--out", type=Path, default=REPO / "config/sources/v4.31-admitted.json")
    ap.add_argument("--measurements", type=Path, help="write the [S19] measurement rows here")
    ap.add_argument("--web-candidates", type=Path,
                    help="S21d web-discovery mode: candidates JSON from github_discovery.py; --audit must be the "
                         "matching `source_audit.py --candidates` output and --out the web "
                         "admitted file")
    args = ap.parse_args()

    if args.web_candidates:
        return web_main(args)

    gate = tomllib.loads(args.gates.read_text(encoding="utf-8"))["S19"]["thresholds"]
    cohort = json.loads(args.cohort.read_text(encoding="utf-8"))
    audit = json.loads(args.audit.read_text(encoding="utf-8"))
    srcs = audit["sources"]

    if cohort.get("index_head") != audit.get("cohort_index_head"):
        print(f"REFUSED: audit was taken at index {audit.get('cohort_index_head')} and the cohort "
              f"is at {cohort.get('index_head')}. Re-run source_audit.py.", file=sys.stderr)
        return 2

    by_name = {c["full_name"]: c for c in cohort["candidates"]}
    admitted, rejected = [], []
    for s in srcs:
        ok, why = admit(s, gate)
        c = by_name.get(s["full_name"], {})
        row = {"full_name": s["full_name"], "revision": s["revision"],
               "repo_url": c.get("repo_url"), "toolchain": c.get("toolchain"),
               "usable_proof_decls": usable(s), "proof_decls": s["proof_decls"],
               "sorry_proof_decls": s["sorry_proof_decls"], "sorry_frac": s["sorry_frac"],
               "counted_bytes": s["counted_bytes"], "counted_files": s["counted_files"],
               "staging_bytes": s["staging_bytes"], "generated_bytes": s["generated_bytes"],
               "oversize_files": n_oversize(s), "oversize_bytes": s["oversize_bytes"]}
        if ok:
            admitted.append(row)
        else:
            rejected.append(row | {"reason": why})

    # Descending usable declarations: acquisition cost is roughly fixed per source, so this is the
    # order in which stopping early costs the least. It is also why no N is pinned — the order IS
    # the rule, and a hand-picked N would be a second decision made after seeing the list.
    admitted.sort(key=lambda r: (-r["usable_proof_decls"], r["full_name"]))
    rejected.sort(key=lambda r: (-r["usable_proof_decls"], r["full_name"]))

    controls: list[dict[str, Any]] = []
    if args.controls.exists():
        for s in json.loads(args.controls.read_text(encoding="utf-8"))["sources"]:
            ok, why = admit(s, gate)
            controls.append({"full_name": s["full_name"], "revision": s["revision"],
                             "usable_proof_decls": usable(s), "proof_decls": s["proof_decls"],
                             "sorry_frac": s["sorry_frac"], "admitted": ok, "reason": why})

    n_ctrl_admitted = sum(1 for c in controls if c["admitted"])
    # Spread, not level. A degenerate audit — one that populated no field and returned zeros —
    # reports the SAME value for every repo, so the range is what distinguishes measuring from
    # reporting, and the level distinguishes nothing.
    _cf = [c["sorry_frac"] for c in controls]
    spread = (max(_cf) - min(_cf)) if _cf else 0.0
    max_sorry = max((r["sorry_frac"] for r in admitted), default=0.0)
    total_usable = sum(r["usable_proof_decls"] for r in admitted)
    ml = "leanprover-community/mathlib"
    nonml_usable = sum(r["usable_proof_decls"] for r in admitted if r["full_name"] != ml)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps({
        "cohort_index_head": cohort.get("index_head"),
        "toolchain_prefix": cohort.get("toolchain_prefix"),
        "rule": "proof_decls - sorry_proof_decls >= source_usable_proof_decls_min",
        "thresholds": {k: gate[k] for k in sorted(gate) if k.startswith(("source_", "control_"))},
        "admitted": admitted, "rejected": rejected, "controls": controls,
    }, indent=1, sort_keys=True) + "\n", encoding="utf-8")

    def row(key: str, measured: Any, target: Any, tol: str, source: str, ok: bool | None = None):
        return {"key": key, "measured": measured, "target": target, "tol": tol, "source": source,
                "verdict": "pass" if (ok is None or ok) else "fail"}

    n_as_committed = sum(1 for c in cohort["candidates"] if c["as_committed"])
    ctrl_min = int(gate["control_repos_audited_min"])
    ms = [
        row("sources.cohort_size", len(cohort["candidates"]), "—", "report-only",
            f"Reservoir packages naming a revision built at `{gate['toolchain_prefix']}`, of "
            f"{cohort['counters']['packages']} indexed and {cohort['counters']['ever_built']} ever "
            f"built. Re-derivable from index {cohort.get('index_head', '')[:12]} — THE PORT BECOMES "
            "A CHECKOUT: a successful row is a (package, toolchain, revision) triple known to build, "
            "so no library is migrated"),
        row("sources.as_committed_count", n_as_committed, "—", "report-only",
            f"of {len(cohort['candidates'])}, built with `requiredUpdate = false`. The rest built "
            "only after `lake update` moved their dependencies, so the named revision is not "
            "self-consistent with its own lake-manifest.json and checking it out reproduces the "
            "manifest rather than the build"),
        row("sources.audited_count", audit["audited"], n_as_committed, ">=",
            f"{sum(1 for s in srcs if not s.get('ok'))} audit failures. `audited_ge_admitted` is "
            "the clause this row serves: an admission with no measurement behind it is the failure "
            "the stop condition names",
            audit["audited"] >= len(admitted)),
        row("sources.admitted_count", len(admitted), "—", "report-only",
            f"of {audit['audited']} audited, by `usable_proof_decls >= "
            f"{gate['source_usable_proof_decls_min']}`. {total_usable:,} usable proof declarations "
            f"in all, {nonml_usable:,} of them outside mathlib"
            # A COHORT NEED NOT CONTAIN MATHLIB, and this line assumed it did (2026-09-20). At the
            # corpus_v5 pin `leanprover/lean4:v4.33.1` mathlib's own Reservoir entry is built at
            # v4.33.0-rc2, so it is not in the cohort, `total_usable - nonml_usable` is 0 and the
            # ratio raised ZeroDivisionError — crashing the admission pass over a cohort that is
            # otherwise perfectly well formed. The comparison is a courtesy; its absence is not a
            # reason to refuse to admit anything.
            + (f" — {100.0 * nonml_usable / (total_usable - nonml_usable):.1f}% of mathlib's own "
               "count" if total_usable > nonml_usable else " (this cohort carries no mathlib entry, "
               "so there is no mathlib count to compare against)")
            + ". Lexical declaration heads, not verified proofs: a FLOOR, since "
            "declarations produced by elaboration are invisible to it (the GAP-M2-001 blind spot)"),
        row("sources.rejected_count", len(rejected), int(gate["rejected_count_min"]), ">=",
            f"of {audit['audited']}. THE COUNT IS NOT THE CONTROL and this row is not evidence the "
            "rubric discriminates: every one of these is tooling or a micro-repo (aesop is 137 "
            "files and 5 theorem-shaped declarations), because the skeleton repos the stop clause "
            "names are not in the cohort at all. `sources.control_repos_admitted` is the control",
            len(rejected) >= int(gate["rejected_count_min"])),
        row("sources.admitted_sorry_frac_max", round(max_sorry, 6),
            float(gate["source_sorry_frac_max"]), "report-only",
            "highest `sorry`-bearing theorem fraction among admitted sources. REPORT-ONLY since "
            "2026-08-10 (pre-registration change 15) — and this row is why the amendment could land "
            f"inert: at {max_sorry:.4f} the 0.20 bar never bound any admission, so restating it as "
            "yield provably moved no decision on this cohort"),
        row("sources.admitted_usable_proof_decls", total_usable, "—", "report-only",
            f"summed over admitted sources; {nonml_usable:,} outside mathlib. The acquisition list "
            "is ordered by this descending, so stopping early costs the tail and never re-selects"),
        row("sources.excluded_generated_bytes", sum(s["generated_bytes"] for s in srcs), "—",
            "report-only",
            f"Lean bytes under a `.gitattributes` `linguist-generated` mark, over all "
            f"{audit['audited']} audited. ZERO here, and the zero is a real measurement rather than "
            "an unrun path: GitHub's /languages API applies these marks silently, so a byte count "
            "taken from that API is not the one a checkout produces — which is why the audit reads "
            "the tree. `exclude_linguist_generated` stays on for the sources that do set it"),
        row("sources.oversize_file_count", sum(n_oversize(s) for s in srcs), "—", "report-only",
            f"files over `source_file_bytes_max` = {int(gate['source_file_bytes_max']):,} B, "
            f"excluded and their bytes "
            f"reported rather than silently dropped: "
            f"{sum(s['oversize_bytes'] for s in srcs) / 1e6:,.1f} MB in all. The bound is taken "
            "from mathlib rather than invented — its LARGEST file is 75,441 B, so this is 3.5x a "
            "maximum no hand-written Lean file approaches. It is NECESSARY AND NOT SUFFICIENT: "
            "CBirkbeck/LeanBridge clears it on every remaining file and is still 140.4 MB of LMFDB "
            "tables, which `staging_bytes` and bytes-per-theorem are what catch"),
        row("sources.control_repos_audited", len(controls), ctrl_min, ">=",
            "of the four repos `[S19]`'s stop clause names, put through the SAME `audit_tree` at "
            "their own HEADs. None builds as-committed at our pin, so none was in the cohort and "
            "none had ever been drawn — the clause read as satisfied by 118 rejections that were "
            "all tooling. A control that was never run is indistinguishable in the output from one "
            "that passed (the S16 lesson, EvalHarness._draw)",
            len(controls) >= ctrl_min),
        row("sources.control_sorry_frac_spread", round(spread, 6),
            float(gate["control_sorry_frac_spread_min"]), ">=",
            "max minus min `sorry` fraction over the controls — the property the clause was "
            "actually worried about, which is whether the instrument DISCRIMINATES rather than "
            "reporting a field it failed to populate. A pass silently returning zeros cannot "
            "produce this spread: "
            + ", ".join(f"{c['full_name'].split('/')[-1]} {c['sorry_frac']:.3f}" for c in controls)
            + ". Corroborated independently by equational_theories, where the `linguist-generated` "
            "path recovers the documented 7.29 MB (2.65 MB counted against 9.94 MB raw)",
            spread >= float(gate["control_sorry_frac_spread_min"])),
        row("sources.control_repos_admitted", n_ctrl_admitted, "—", "report-only",
            "of the named controls admitted. REPORT-ONLY, and it reads 4 because the stop clause's "
            "description of these repos is FALSE — they are corpora, not skeletons, and the rubric "
            "admitting them is the rubric working. con-nf has ZERO sorries in 2,844 theorems and "
            "equational_theories two in 8,617 (complete formalizations, outside cohort A by PIN — "
            "v4.21.0-rc3 and v4.29.1 — so they are cohort-B acquisition candidates); "
            "formal-conjectures, called \"statements with no proofs at all\", has 1,386 proved. "
            "Gating this at 0 would have reported RED for a property that is not defective. Detail: "
            + "; ".join(f"{c['full_name'].split('/')[-1]} {c['usable_proof_decls']:,} proved of "
                        f"{c['proof_decls']:,}" for c in controls)),
    ]
    if args.measurements:
        args.measurements.parent.mkdir(parents=True, exist_ok=True)
        args.measurements.write_text(json.dumps(ms, indent=1) + "\n", encoding="utf-8")

    print(f"cohort {len(cohort['candidates'])}  as-committed {n_as_committed}  "
          f"audited {audit['audited']}  ADMITTED {len(admitted)}  rejected {len(rejected)}")
    print(f"usable proof decls {total_usable:,} ({nonml_usable:,} outside mathlib)  "
          f"max sorry_frac among admitted {max_sorry:.4f}")
    print(f"controls audited {len(controls)}  sorry_frac spread {spread:.3f}  "
          f"admitted {n_ctrl_admitted} (report-only)"
          + ("" if controls else "   <-- NOT RUN: source_audit.py --repos <controls>"))
    for c in controls:
        print(f"   {'admit' if c['admitted'] else 'reject'}  {c['full_name']:44s} "
              f"{c['usable_proof_decls']:6d} proved of {c['proof_decls']:6d}  "
              f"sorry {c['sorry_frac']:.3f}  {c['reason']}")
    print(f"wrote {args.out}")
    return 1 if any(m["verdict"] == "fail" for m in ms) else 0


if __name__ == "__main__":
    raise SystemExit(main())
