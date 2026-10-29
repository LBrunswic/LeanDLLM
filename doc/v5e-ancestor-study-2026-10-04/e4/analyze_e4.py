"""E4's tables from `scmdb opaque`'s per-row lines (each carrying its `strata`).

usage: python3 analyze_e4.py <e4.jsonl> <out e4_summary.json> [<sufficiency.jsonl of the same database>]

Shares are over rows whose baseline check passed; each comes with a Wilson 95% interval. The
`uniform` stratum is the population estimate, and the other two are targeted. A verdict is `ok`,
`refused` (a kernel refusal) or `unknown` (the check ran out of its heartbeat budget: `timeout`).
The STATEMENT level (the target's type alone, with every candidate swapped) is reported apart from
the PROOF level (the candidates the statement does not need), because a type synonym an instance
argument sees through makes the statement itself ill-typed, whatever the proof. `needs_body ⊆ unfolds`
asks whether rule v3's syntactic record (equation lemmas the term cites) covers the bodies the kernel
needs. Given the round trip's `sufficiency.jsonl`, which substituted premises in the target's own
term only, the closure-aware `suff` is compared with it row by row.
"""
import collections
import json
import math
import statistics
import sys
from pathlib import Path

VARIANTS = ("all", "noabbrev", "nocore", "neither")


def wilson(k: int, n: int, z: float = 1.96):
    if n == 0:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(k / n, 4), round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]


def outcome(v) -> str:
    if v is None or v == "ok":
        return "ok"
    return "unknown" if "timeout" in str(v) else "refused"


def table(rows: list[dict]) -> dict:
    errs = collections.Counter(r["error"] for r in rows if r.get("error"))
    ok = [r for r in rows if r.get("baseline") == "ok"]
    n = len(ok)
    hint = {}
    for r in ok:
        for name, h, core in r.get("candidates") or []:
            hint[name] = (h, core)
    nb = [r for r in ok if r.get("needs_body")]
    sizes = collections.Counter(min(len(r.get("needs_body") or []), 3) for r in ok)
    covered = [r for r in nb if set(r["needs_body"]) <= set(r.get("unfolds_names") or [])]
    ms = sorted(r.get("ms", 0) for r in ok)
    out = {
        "n_rows": len(rows), "errors": dict(errs),
        "baseline_refused": sum(1 for r in rows if "baseline" in r and r["baseline"] != "ok"),
        "n_baseline_ok": n,
        "suff_refused": wilson(sum(1 for r in ok if r.get("suff") != "ok"), n),
        "suff_rescued_by_one": sum(1 for r in ok if r.get("suff") != "ok" and len(r.get("transparent") or []) == 1),
        "with_candidates": wilson(sum(1 for r in ok if r.get("candidates")), n),
        "candidates_per_row": {"mean": round(statistics.mean(len(r.get("candidates") or []) for r in ok), 2) if ok else None,
                               "median": statistics.median(len(r.get("candidates") or []) for r in ok) if ok else None},
        "statement_refused": wilson(sum(1 for r in ok if outcome((r.get("statement") or {}).get("all")) == "refused"), n),
        "statement_or_proof_refused": wilson(sum(1 for r in ok if outcome((r.get("statement") or {}).get("all")) == "refused"
                                                 or outcome((r.get("opaque") or {}).get("all")) == "refused"), n),
        "closure_nonempty": sum(1 for r in ok if r.get("closure")),
        "statement_unknown": sum(1 for r in ok if outcome((r.get("statement") or {}).get("all")) == "unknown"),
        "statement_needs_size": dict(sorted(collections.Counter(
            min(len((r.get("statement") or {}).get("needs_body") or []), 3) for r in ok).items())),
        "statement_needs_top": collections.Counter(
            d for r in ok for d in (r.get("statement") or {}).get("needs_body") or []).most_common(20),
        "opaque_refused": {v: wilson(sum(1 for r in ok if outcome((r.get("opaque") or {}).get(v)) == "refused"), n)
                           for v in VARIANTS},
        "opaque_unknown": {v: sum(1 for r in ok if outcome((r.get("opaque") or {}).get(v)) == "unknown")
                           for v in VARIANTS},
        "budget_exhausted": sum(1 for r in ok if r.get("budget_exhausted")),
        "needs_body_rows": wilson(len(nb), n),
        "needs_body_size": {("3+" if k == 3 else str(k)): v for k, v in sorted(sizes.items())},
        "needs_body_within_unfolds": wilson(len(covered), len(nb)),
        "needs_body_has_abbrev": wilson(sum(1 for r in nb if any(hint.get(d, ("", False))[0] == "abbrev" for d in r["needs_body"])), len(nb)),
        "needs_body_has_core": wilson(sum(1 for r in nb if any(hint.get(d, ("", False))[1] for d in r["needs_body"])), len(nb)),
        "ddmin_incomplete": sum(1 for r in ok if r.get("ddmin_complete") is False),
        "ddmin_tests_mean": round(statistics.mean(r.get("ddmin_tests") or 0 for r in nb), 2) if nb else 0,
        "refusal_kinds_all": dict(collections.Counter((r["opaque"]["all"].split(": ", 1)[-1]).split(" ")[0]
                                                      for r in ok if (r.get("opaque") or {}).get("all", "ok") != "ok").most_common(10)),
        "ms": {"median": ms[len(ms) // 2] if ms else None, "p95": ms[int(len(ms) * 0.95)] if ms else None,
               "max": ms[-1] if ms else None},
        "needs_body_top": [[d, c, *hint.get(d, ("?", None))] for d, c in
                           collections.Counter(d for r in nb for d in r["needs_body"]).most_common(30)],
    }
    return out


def main(path: Path, out: Path, suff: Path | None) -> None:
    rows = [json.loads(l) for l in path.read_text().splitlines() if l.strip()]
    strata = sorted({s for r in rows for s in r.get("strata", [])})
    res = {"n_lines": len(rows), "by_stratum": {s: table([r for r in rows if s in r.get("strata", [])]) for s in strata},
           "all": table(rows)}
    if suff and suff.exists():
        v5d = {}
        for l in suff.read_text().splitlines():
            o = json.loads(l)
            v5d[o["target"]] = o
        both = [(r, v5d.get(r["target"])) for r in rows if r.get("baseline") == "ok"]
        both = [(r, o) for r, o in both if o is not None]
        flip = collections.Counter((o.get("ok") and not o.get("transparent"), r.get("suff") == "ok") for r, o in both)
        res["suff_vs_term_only"] = {"n": len(both), "term_ok_closure_ok": flip[(True, True)],
                                    "term_ok_closure_refused": flip[(True, False)],
                                    "term_refused_closure_ok": flip[(False, True)],
                                    "both_refused": flip[(False, False)],
                                    "examples_closure_only": [r["target"] for r, o in both
                                                              if o.get("ok") and not o.get("transparent")
                                                              and r.get("suff") != "ok"][:20]}
    out.write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps({s: {k: t[k] for k in ("n_baseline_ok", "statement_refused", "opaque_refused", "opaque_unknown", "needs_body_rows", "needs_body_within_unfolds", "budget_exhausted")}
                      for s, t in res["by_stratum"].items()}, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]) if len(sys.argv) > 3 else None)
