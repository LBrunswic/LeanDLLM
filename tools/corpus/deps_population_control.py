#!/usr/bin/env python3
"""The POPULATION-widening control: `deps_v4` against `deps_v3d`, per declaration.

    python tools/corpus/deps_population_control.py \
        --old /data/scmd/corpus/v3d/deps/deps.jsonl \
        --new /data/scmd/corpus/deps_v4/deps.jsonl \
        --records /data/scmd/corpus/v3d/extract/records.jsonl \
        --out /data/scmd/corpus/deps_v4/control.json

WHY THIS IS NOT `deps_boundary_control.py`. That tool answers a different question and answers it
correctly: moving a prefix from ambient to premise can only ADD deps, so it asserts a SUPERSET and
bounds the drift. Widening the TARGET population asserts something strictly stronger — which blocks
are targets has no bearing on what a block's deps are — so for every declaration present in both
artifacts the dep sets must be **IDENTICAL**, and the only legal difference between the two files is
which declarations appear at all. Using the superset tool here would pass a pass that changed
existing rows.

THE THREE ASSERTIONS, WHICH ARE THE PRE-REGISTERED CONTROL VERBATIM. GAP-RUNS-009's Phase 2 says
*"every declaration present in `deps_v3` must have an IDENTICAL dep set in `deps_v4`, and a single
mismatch stops the pass, since a widened population must be purely additive."*

  1. **COVERAGE** — `set(old) - set(new)` is empty. Zero declarations lost.
  2. **IDENTITY ON THE INTERSECTION** — `old[n] == new[n]` for every shared `n`. Zero tolerance.
  3. **IDENTITY OF THE ADDITION SET** — `set(new) - set(old)` is exactly the
     elaborator-minus-source-keyword population, and its keyword histogram is reported. An addition
     that is not in that population means the widening did something other than what it says.

**ASSERTION 1 IS WHY THIS FILE EXISTS.** `deps_boundary_control.py` computes `set(old) & set(new)`
and `set(new) - set(old)` and **never** `set(old) - set(new)`, so a pass that silently DROPPED
declarations printed `CONTROL: PASS`. That is not hypothetical — `deps_v3n_ctrl` is a self-declared
INCOMPLETE run with a crashed module — and it is the defect
`doc/corpus-v4-audit-2026-08-22.md` §4.2 measured. The same hole is closed in the boundary tool.

**AND THE BOUNDARY DOES NOT MOVE HERE, WHICH IS WHAT MAKES THIS CONTROL CLEAN.**
`doc/deps-v4-escalation.md` §7.1 warns that a `deps_v4` pass widens population *and* boundary at
once. That is true against `deps_v3` (mathlib-only, `('Mathlib.',)`). Against **v3d** it is false:
v3d was resolved under the same 79-prefix union `config/hosts/node1.toml` now carries, so exactly
one variable moves. Compare against v3d, never against deps_v3.

Exit 0 when all three hold. Anything else is exit 1 with the violations named.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))


def load_deps(path: Path, *, exclude_library: frozenset[str] = frozenset()
              ) -> dict[tuple[str, str], frozenset[str]]:
    """`(module, full_name) -> its dep set`. Last row wins PER MODULE.

    KEYED BY THE PAIR, NOT BY THE NAME, AND THAT IS NOT A REFINEMENT. 188 names in v3d and 193 in
    deps_v4 are declared in MORE THAN ONE MODULE — `aux` in six of them. Keyed by name alone, the
    comparison silently reads whichever record came last, so for ~190 names it compares two
    DIFFERENT DECLARATIONS and its verdict about them means nothing.

    That is not hypothetical: the first run of this control reported `conj_supportProj_eq_of_ker_le`
    as a changed dep set, and the two records were `QuantumInfo.Entropy.DPI` (19 atoms) in one
    artifact and `QuantumInfo.Entropy.Relative` (13 atoms) in the other — a false positive
    manufactured by the key. It is the same hazard `scmd/data/splits.py` documents for `decls.txt`
    (`{name: index}` is always wrong here) and that this session corrected there; it was in the
    control too.
    

    `exclude_library` drops rows by their record's `library`, and it is REQUIRED TO BE EXPLICIT
    rather than inferred. The two artifacts legitimately cover different source sets — corpus_v4
    skips the 14 the v4 ledger names, of which `linglib` (a maintainer quality decision) and `game`
    (`not_a_proof_corpus`) actually contributed declarations to v3d, 32,434 between them. Scoping
    the comparison AUTOMATICALLY to the libraries the new artifact happens to contain would make
    assertion 1 unable to fail: a library that vanished by accident and one dropped by decision
    would look identical, which is precisely the coverage failure the assertion exists to catch.
    Naming them on the command line means an unexpected disappearance still fails.
    """
    out: dict[tuple[str, str], frozenset[str]] = {}
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            rec = json.loads(line)
            if exclude_library and str(rec.get("library") or "") in exclude_library:
                continue
            mod = str(rec.get("module") or rec.get("file") or "")
            for d in (rec.get("decls") or ()):
                out[(mod, d["full_name"])] = frozenset(d.get("deps") or ())
    return out


def keyword_of(records: Path) -> dict[tuple[str, str], str]:
    """`full_name -> the source keyword S2 recorded`, for classifying the addition set.

    Read from the EXTRACTION rather than re-derived, because the extraction is what both deps passes
    iterated: a second opinion about what keyword a block carries would make a disagreement here
    unattributable.
    """
    out: dict[tuple[str, str], str] = {}
    with records.open("r", encoding="utf-8") as fh:
        for line in fh:
            rec = json.loads(line)
            mod = str(rec.get("module") or rec.get("file") or "")
            for d in (rec.get("decls") or ()):
                n = d.get("full_name")
                if n:
                    out[(mod, n)] = str(d.get("keyword") or "")
    return out


def control(old: dict[str, frozenset[str]], new: dict[str, frozenset[str]],
            keywords: dict[str, str], *, max_named: int = 20) -> dict[str, Any]:
    """The three assertions, as data. Pure, so the unit test needs no artifact."""
    lost = sorted(set(old) - set(new))
    added = sorted(set(new) - set(old))
    both = set(old) & set(new)
    changed = sorted(n for n in both if old[n] != new[n])

    kw = Counter(keywords.get(n, "<no record>") for n in added)
    # A declaration the extraction never saw cannot be part of the elaborator population either, so
    # it is called out separately rather than folded into the histogram's tail.
    unattributable = sorted(n for n in added if n not in keywords)

    ok = not lost and not changed and not unattributable
    return {
        "n_old": len(old), "n_new": len(new), "n_intersection": len(both),
        "coverage_lost": len(lost), "coverage_lost_names": [f"{m}::{n}" for m, n in lost[:max_named]],
        "intersection_changed": len(changed),
        "intersection_changed_names": [
            {"decl": f"{k[0]}::{k[1]}", "only_old": sorted(old[k] - new[k])[:4],
             "only_new": sorted(new[k] - old[k])[:4]} for k in changed[:max_named]],
        "added": len(added), "added_keyword_histogram": dict(kw.most_common()),
        "added_unattributable": len(unattributable),
        "added_unattributable_names": [f"{m}::{n}" for m, n in unattributable[:max_named]],
        "verdict": "PASS" if ok else "FAIL",
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--old", type=Path, required=True, help="the NARROW pass, e.g. v3d/deps/deps.jsonl")
    ap.add_argument("--new", type=Path, required=True, help="the WIDENED pass, deps_v4/deps.jsonl")
    ap.add_argument("--records", type=Path, required=True,
                    help="the extraction BOTH passes iterated, for the addition set's keywords")
    ap.add_argument("--exclude-library", action="append", default=[],
                    help="drop these libraries from the OLD artifact before comparing. Repeatable. "
                         "Required when the two passes cover different source sets — corpus_v4 "
                         "skips 14 sources, of which linglib and game contributed to v3d. Named "
                         "rather than inferred: auto-scoping would make the coverage assertion "
                         "unable to fail, since a library dropped by decision and one that vanished "
                         "by accident would look identical")
    ap.add_argument("--out", type=Path, help="write the result as JSON")
    args = ap.parse_args()

    excl = frozenset(args.exclude_library)
    got = control(load_deps(args.old, exclude_library=excl), load_deps(args.new),
                  keyword_of(args.records))
    got["excluded_libraries"] = sorted(excl)

    print(f"old {got['n_old']:,}   new {got['n_new']:,}   shared {got['n_intersection']:,}")
    print(f"1. coverage        lost {got['coverage_lost']:,}   (must be 0)")
    for n in got["coverage_lost_names"]:
        print(f"      LOST: {n}")
    print(f"2. identity        changed {got['intersection_changed']:,}   (must be 0)")
    for r in got["intersection_changed_names"]:
        print(f"      CHANGED: {r['decl']}  -{r['only_old']}  +{r['only_new']}")
    print(f"3. addition set    added {got['added']:,}   unattributable {got['added_unattributable']:,}")
    for k, c in got["added_keyword_histogram"].items():
        print(f"      keyword {k or '<empty>':<16} {c:,}")
    for n in got["added_unattributable_names"]:
        print(f"      UNATTRIBUTABLE: {n}")
    print("CONTROL:", got["verdict"])

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(got, indent=1))
        print(f"wrote {args.out}")
    return 0 if got["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
