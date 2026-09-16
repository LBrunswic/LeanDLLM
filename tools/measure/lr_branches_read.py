"""P17 Phase 0b · B, read out: the regime each learning rate puts the descent in.

    python tools/measure/lr_branches_read.py <data_root>/data/lr_branches/<run>@<step> [--out f.json]

Per (m, n), over replicas r:
  V(m, n)     across-replica variance of the held-out loss (one fixed design: no MC term);
  S(m, n)     mean pairwise replica distance ‖θ_r − θ_r'‖², from the count-sketches (unbiased);
  D(m, n)     mean ‖θ_r − θ₀‖²;
  mean(m, n)  mean held-out loss (the deterministic progress, paired across m by replica).
Exponents, fitted in log space: α_V(n) = d log V / d log m, α_S(n) likewise, and β_S(m) =
d log S / d log n between consecutive n. The pre-registered reading (p17_prereg.json, amendment 2):
ODE-like / relaxing where β_S ≲ 0.3 (the spread has saturated), random-walk-like where β_S ≈ 1.
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import statistics
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any


def slope(xs: Sequence[float], ys: Sequence[float]) -> float | None:
    pts = [(math.log(x), math.log(y)) for x, y in zip(xs, ys, strict=True) if x > 0 and y > 0]
    if len(pts) < 2:
        return None
    mx = statistics.fmean(p[0] for p in pts)
    my = statistics.fmean(p[1] for p in pts)
    den = sum((p[0] - mx) ** 2 for p in pts)
    return sum((p[0] - mx) * (p[1] - my) for p in pts) / den if den else None


def reduce(records: Sequence[Mapping[str, Any]],
           sketches: Mapping[tuple[float, int], Mapping[int, Any]] | None = None) -> dict[str, Any]:
    mults = sorted({float(r["mult"]) for r in records})
    ns = sorted({int(n) for r in records for n in r["points"]})
    table: dict[str, dict[str, Any]] = {}
    for m in mults:
        rows = [r for r in records if float(r["mult"]) == m]
        for n in ns:
            losses = [r["points"][str(n)]["heldout_loss"] for r in rows if str(n) in r["points"]]
            d0 = [r["points"][str(n)]["dtheta_sq"] for r in rows if str(n) in r["points"]]
            cell: dict[str, Any] = {"replicas": len(losses),
                                    "mean": statistics.fmean(losses) if losses else None,
                                    "V": statistics.variance(losses) if len(losses) > 1 else None,
                                    "D": statistics.fmean(d0) if d0 else None}
            if sketches is not None:
                sks = [sketches[(m, int(r["replica"]))][n] for r in rows
                       if (m, int(r["replica"])) in sketches and n in sketches[(m, int(r["replica"]))]]
                pair = [float(((a.double() - b.double()) ** 2).sum())
                        for a, b in itertools.combinations(sks, 2)]
                cell["S"] = statistics.fmean(pair) if pair else None
            table[f"{m:g}|{n}"] = cell
    out: dict[str, Any] = {"mults": mults, "ns": ns, "cells": table, "alpha_V": {}, "alpha_S": {},
                           "beta_S": {}, "beta_V": {}}
    for n in ns:
        for key, name in (("V", "alpha_V"), ("S", "alpha_S")):
            ys = [table[f"{m:g}|{n}"].get(key) for m in mults]
            if all(y is not None for y in ys):
                out[name][str(n)] = slope(mults, ys)
    for m in mults:
        for key, name in (("S", "beta_S"), ("V", "beta_V")):
            ys = [table[f"{m:g}|{n}"].get(key) for n in ns]
            out[name][f"{m:g}"] = [slope(ns[i:i + 2], ys[i:i + 2])
                                   if ys[i] is not None and ys[i + 1] is not None else None
                                   for i in range(len(ns) - 1)]
    return out


def main() -> int:
    import torch

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("branch_dir")
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    d = Path(args.branch_dir)
    records = [json.loads(p.read_text()) for p in sorted(d.glob("m*_r*.json"))]
    sketches = {}
    for r in records:
        f = d / f"m{float(r['mult']):g}_r{r['replica']}.sketch.pt"
        if f.is_file():
            sketches[(float(r["mult"]), int(r["replica"]))] = torch.load(f, weights_only=True)
    out = reduce(records, sketches)
    out["dir"] = str(d)
    text = json.dumps(out, indent=1)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
