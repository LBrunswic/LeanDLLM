"""corpus_v5: the stratified heavy-tail sample of FLT P2M (maintainer decision, 2026-09-13).

The >=40 KB P2M files (6,372; 22% of files, 65% of bytes) are projected to time out at any budget on
the rented extraction box, and the full tail needs ~2,070 node1-class CPU-hours. The decision was a
STRATIFIED SAMPLE extracted on GCP with large timeouts, so every corpus_v5 variant carries the long,
multi-premise band rather than none of it.

Draw: the admitted heavy population (40,000 <= bytes <= 262,144, the extraction screen's own cap),
sorted by (bytes, relative path), cut into `--strata` equal-count size strata, and `--per-stratum`
files drawn from each with `random.Random(seed)`. Equal allocation over size strata, not
proportional: proportional would put ~70% of the sample below 60 KB and leave the 100-256 KB end —
the part no other artifact covers — with a few dozen files. Every row carries its stratum, so
anything computed on the sample can be reweighted to the population.

Writes the module list (one name per line, for `extract-corpus --redo-modules`) and a JSON manifest
with the population and per-stratum bounds.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

HEAVY_MIN = 40_000
SCREEN_CAP = 262_144


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--package-root", required=True, help="FLT workspace (holds P2M/)")
    ap.add_argument("--strata", type=int, default=10)
    ap.add_argument("--per-stratum", type=int, default=100)
    ap.add_argument("--seed", type=int, default=20260913)
    ap.add_argument("--exclude-done", default="", help="deps.jsonl whose modules are skipped")
    ap.add_argument("--out", required=True, help="module list path; manifest is <out>.json")
    a = ap.parse_args(argv)

    root = Path(a.package_root)
    done: set[str] = set()
    if a.exclude_done:
        for line in open(a.exclude_done, encoding="utf-8"):
            try:
                done.add(json.loads(line)["module"])
            except (ValueError, KeyError):
                continue
    pop = []
    for p in (root / "P2M").rglob("*.lean"):
        b = p.stat().st_size
        if HEAVY_MIN <= b <= SCREEN_CAP:
            rel = p.relative_to(root)
            mod = ".".join(rel.with_suffix("").parts)
            pop.append((b, str(rel), mod))
    pop.sort()
    n = len(pop)
    rng = random.Random(a.seed)
    rows, bounds = [], []
    for k in range(a.strata):
        lo, hi = k * n // a.strata, (k + 1) * n // a.strata
        stratum = [t for t in pop[lo:hi] if t[2] not in done]
        pick = sorted(rng.sample(stratum, min(a.per_stratum, len(stratum))))
        bounds.append({"stratum": k, "n_population": hi - lo, "n_drawn": len(pick),
                       "bytes_min": pop[lo][0], "bytes_max": pop[hi - 1][0]})
        rows += [{"module": m, "file": r, "bytes": b, "stratum": k} for b, r, m in pick]
    out = Path(a.out)
    out.write_text("".join(r["module"] + "\n" for r in rows), encoding="utf-8")
    Path(str(out) + ".json").write_text(json.dumps(
        {"population": n, "heavy_min": HEAVY_MIN, "screen_cap": SCREEN_CAP, "seed": a.seed,
         "strata": bounds, "rows": rows}, indent=1), encoding="utf-8")
    print(f"population {n}; drew {len(rows)} over {a.strata} strata -> {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
