#!/usr/bin/env python3
"""The boundary-widening control: `deps_v3b` against `deps_v3`, per declaration.

WHAT A WIDENED BOUNDARY MAY AND MAY NOT DO
──────────────────────────────────────────
Moving `Batteries.` from ambient to premise can only ADD dependencies: resolution (which candidate
an atom names) never consults premise-vs-ambient, and the classification test `is_premise` widens
monotonically. So for every declaration present in both artifacts:

  * `deps(v3b) ⊇ deps(v3)` — a single shrink is a resolver defect, and the pass is refused;
  * the delta decomposes by DEFINING MODULE into `Batteries.*` (the boundary, intended) and
    everything else (drift).

THE DRIFT TERM EXISTS BECAUSE deps_v3 IS AN S3-ERA ARTIFACT. The control as first stated — "delta
exclusively Batteries-declared" — assumed deps_v3 was produced by today's resolver over today's
name table, and the 200-file pricing sample refuted that: 12 mathlib-declared additions rode along
(0.4% of decls), the S15 gold-oracle lesson in a new artifact — an old draw re-derived under new
code drifts. So the drift is REPORTED with its top modules rather than silently absorbed, and the
verdict bounds it instead of denying it.

Exit 0: no declaration is LOST, superset holds everywhere, and drift is under `--drift-max`
(default 1% of compared decls). Anything else is exit 1 with the violations printed.

THE COVERAGE TERM WAS ADDED AT S32 AND ITS ABSENCE WAS THIS TOOL'S OWN DEFECT: `set(old) - set(new)`
was never computed, so a pass that dropped declarations printed `CONTROL: PASS`.

FOR A *POPULATION* WIDENING, USE `deps_population_control.py` INSTEAD. It asserts something stronger
than the superset above — identical dep sets on the intersection — because which blocks are TARGETs
has no bearing on what a block's deps are. Passing a population widening through this tool would
accept a pass that changed existing rows.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))


def load(deps_path: Path) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    with deps_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            for d in (json.loads(line).get("decls") or ()):
                out[d["full_name"]] = set(d.get("deps") or ())
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--old", type=Path, required=True, help="deps_v3/deps.jsonl")
    ap.add_argument("--new", type=Path, required=True, help="deps_v3b/deps.jsonl")
    ap.add_argument("--env-names", type=Path, required=True)
    ap.add_argument("--boundary-prefix", default="Batteries.",
                    help="defining-module prefix the widening admits")
    ap.add_argument("--drift-max", type=float, default=0.01,
                    help="max fraction of compared decls whose delta is NOT boundary-declared")
    args = ap.parse_args()

    from scmd.lean.ambient import NameUniverse
    u = NameUniverse.load(args.env_names)

    old, new = load(args.old), load(args.new)
    both = set(old) & set(new)
    only_new = set(new) - set(old)
    # COVERAGE, and its absence was this tool's own defect until S32. `set(old) - set(new)` was
    # never computed, so a pass that silently DROPPED declarations printed `CONTROL: PASS` — not
    # hypothetical, since `deps_v3n_ctrl` is a self-declared INCOMPLETE run with a crashed module.
    # A refusal that cannot fire reads exactly like one that passed (`EvalHarness._draw`).
    lost = sorted(set(old) - set(new))

    shrunk = sorted(n for n in both if not new[n] >= old[n])
    grew = [n for n in both if new[n] > old[n]]
    boundary_decls, drift_decls = [], []
    drift_mods: Counter[str] = Counter()
    n_boundary_deps = 0
    for n in grew:
        delta = new[n] - old[n]
        off = {x for x in delta if not (u.module_of(x) or "").startswith(args.boundary_prefix)}
        n_boundary_deps += len(delta) - len(off)
        if off:
            drift_decls.append((n, sorted(off)))
            for x in off:
                drift_mods[u.module_of(x) or "?"] += 1
        if len(delta) > len(off):
            boundary_decls.append(n)

    drift_frac = len(drift_decls) / len(both) if both else 0.0
    print(f"decls compared          {len(both):,}  (new-only: {len(only_new):,})")
    print(f"decls LOST              {len(lost)}   (must be 0 — a widening is additive)")
    print(f"superset violations     {len(shrunk)}")
    print(f"decls gaining boundary deps  {len(boundary_decls):,}  "
          f"({n_boundary_deps:,} {args.boundary_prefix}* deps added)")
    print(f"decls with drift        {len(drift_decls):,}  ({drift_frac:.4%} of compared; "
          f"max {args.drift_max:.2%})")
    for m, c in drift_mods.most_common(8):
        print(f"    drift module: {c:5d}  {m}")
    for n in shrunk[:10]:
        print(f"    SHRUNK: {n}: lost {sorted(old[n] - new[n])[:4]}")
    for n in lost[:10]:
        print(f"    LOST: {n} is in --old and absent from --new")

    ok = not shrunk and not lost and drift_frac <= args.drift_max
    print("CONTROL:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
