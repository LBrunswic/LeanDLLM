"""Join verdict shards into per-target `(n, c)` and report pass@k. No Lean, no GPU, seconds.

NOT A GATED MEASUREMENT. It reads `verify_pool.py`'s verdict JSONLs — possibly several, from
several hosts — and computes what `pass1_payload` never has: **pass@k for k > 1**.

WHY THAT IS MISSING IN THE FIRST PLACE. `PROBE` pins `ks = (1,)` and `cmd_s16_pass1` substitutes it
verbatim, so every committed payload in this project carries `pass_at_1` and nothing else. `FULL`
declares `ks = (1, 8, 32)` at `n = 64` and has no producer, because R4 has never run. The per-target
counts were always there; only the estimator call was missing.

THE ESTIMATOR IS `scmd.eval.passk`, WHICH IS S14-GREEN AND REFUSES `n <= k`. Codex's unbiased form
needs strictly more samples than the `k` it estimates, so a 64-draw pass reports k up to 63 and the
naive "solved if any of n" is reported separately and labelled — never silently substituted, which
is the one thing `pass_at_k_naive` exists to make impossible to do by accident.

DUPLICATE VERDICTS ARE THE EXPECTED CASE, NOT AN ERROR. A resumed or re-sharded run can write the
same `(variant, decl, draw)` twice. They are deduplicated on that key, and a DISAGREEMENT between
two verdicts for one key is reported rather than resolved — it would mean Lean answered differently
for the same question, which is a fact about the toolchain and not something a scorer should average
away.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.eval.passk import pass_at_k, pass_at_k_naive          # noqa: E402


def load(paths: list[Path]) -> tuple[dict[tuple[str, str, int], bool], dict[str, int]]:
    """`(variant, decl, draw) -> verified`, plus a count of keys whose verdicts disagreed."""
    seen: dict[tuple[str, str, int], bool] = {}
    conflicts: dict[str, int] = {}
    for p in paths:
        for ln in p.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            k = (str(r.get("variant", "?")), str(r["decl"]), int(r["draw"]))
            v = bool(r.get("verified", False))
            if k in seen and seen[k] != v:
                conflicts[k[0]] = conflicts.get(k[0], 0) + 1
            seen[k] = v
    return seen, conflicts


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--verdicts", required=True, nargs="+")
    ap.add_argument("--ks", default="1,2,4,8,16,32")
    ap.add_argument("--out", default="")
    ap.add_argument("--measured-at", default="")
    ap.add_argument("--host", default="")
    args = ap.parse_args()

    seen, conflicts = load([Path(p) for p in args.verdicts])
    if not seen:
        raise SystemExit("no verdicts")

    per: dict[str, dict[str, list[bool]]] = {}
    for (variant, decl, _draw), ok in seen.items():
        per.setdefault(variant, {}).setdefault(decl, []).append(ok)

    ks = [int(k) for k in args.ks.split(",") if k.strip()]
    out: dict[str, Any] = {
        "_doc": "pass@k joined from pooled verdict shards. NOT A GATED MEASUREMENT.",
        "measured_at": args.measured_at, "host": args.host,
        "inputs": [str(p) for p in args.verdicts],
        "verdict_conflicts": conflicts, "variants": {},
    }
    width = max(len(v) for v in per)
    print(f"{'variant':{width}s} {'targets':>7s} {'n':>3s} " +
          " ".join(f"{'p@' + str(k):>8s}" for k in ks) + f" {'p@n(nv)':>8s} {'solved':>6s}")
    for variant in sorted(per):
        tg = per[variant]
        ns = {len(v) for v in tg.values()}
        n = min(ns)
        row: dict[str, Any] = {"n_targets": len(tg), "n_draws": n,
                               "n_draws_ragged": sorted(ns) if len(ns) > 1 else None,
                               "n_candidates": sum(len(v) for v in tg.values()),
                               "pass_at": {}, "solved": sum(1 for v in tg.values() if any(v))}
        cells = []
        for k in ks:
            # `pass_at_k` REFUSES n <= k rather than quietly degrading to the naive form.
            vals = [pass_at_k(len(v), sum(v), k) for v in tg.values() if len(v) > k]
            if len(vals) != len(tg):
                cells.append("       -")
                row["pass_at"][k] = None
                continue
            m = statistics.fmean(vals)
            row["pass_at"][k] = round(m, 6)
            cells.append(f"{m:8.5f}")
        naive = statistics.fmean(pass_at_k_naive(len(v), sum(v), len(v)).value
                                 for v in tg.values())
        row["pass_at_n_naive"] = round(naive, 6)
        row["successes_per_solved"] = round(
            statistics.fmean(sum(v) for v in tg.values() if any(v)), 4) if row["solved"] else 0.0
        out["variants"][variant] = row
        print(f"{variant:{width}s} {len(tg):7d} {n:3d} " + " ".join(cells) +
              f" {naive:8.5f} {row['solved']:6d}")

    if conflicts:
        print(f"\nWARNING: {sum(conflicts.values())} key(s) had DISAGREEING verdicts: {conflicts}. "
              "Lean answered differently for the same question — investigate rather than average.",
              file=sys.stderr)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(out, indent=2, sort_keys=True) + "\n",
                                  encoding="utf-8")
        print(f"-> {args.out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
