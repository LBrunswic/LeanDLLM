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


def _finite(xs: Sequence[Any]) -> list[float]:
    """The finite members, as floats. A diverged branch can contribute a nan or an inf, and one of
    those poisons `fmean`/`variance` for the whole cell — dropping the cell rather than the
    replica. The count that survives is reported per cell, so a thinned cell is visible."""
    return [float(x) for x in xs if x is not None and math.isfinite(float(x))]


def t_key(t: float) -> str:
    """Group key for SDE-time. ROUNDED, deliberately: `0.3 * 1000` is 300.00000000000006 and
    `1 * 300` is 300, so exact float keys put every cell in its own group and the collapse table
    reads empty while looking fine."""
    return f"{t:.6g}"


def reduce(records: Sequence[Mapping[str, Any]],
           sketches: Mapping[tuple[float, int], Mapping[int, Any]] | None = None) -> dict[str, Any]:
    mults = sorted({float(r["mult"]) for r in records})
    ns = sorted({int(n) for r in records for n in r["points"]})
    table: dict[str, dict[str, Any]] = {}
    for m in mults:
        rows = [r for r in records if float(r["mult"]) == m]
        for n in ns:
            have = [r for r in rows if str(n) in r["points"]]
            losses = _finite([r["points"][str(n)]["heldout_loss"] for r in have])
            d0 = _finite([r["points"][str(n)]["dtheta_sq"] for r in have])
            effs = _finite([r["points"][str(n)].get("n_eff") for r in have])
            skips = _finite([r["points"][str(n)].get("n_skipped") for r in have])
            cell: dict[str, Any] = {"replicas": len(losses),
                                    "mean": statistics.fmean(losses) if losses else None,
                                    "V": statistics.variance(losses) if len(losses) > 1 else None,
                                    "D": statistics.fmean(d0) if d0 else None,
                                    # SDE-time, the variable m and n were found to act only
                                    # through. n_eff where the record carries it (optimizer steps,
                                    # not attempts); n otherwise, which is exact for every record
                                    # written before divergence handling existed.
                                    "t": m * (statistics.fmean(effs) if effs else n),
                                    "n_eff": statistics.fmean(effs) if effs else None,
                                    "skipped_frac": (statistics.fmean(skips) / n) if skips else None,
                                    # a replica that died before this n contributes nothing here,
                                    # so what survives is conditioned on surviving
                                    "censored": len(have) < len(rows)}
            if sketches is not None:
                sks = [sketches[(m, int(r["replica"]))][n] for r in have
                       if (m, int(r["replica"])) in sketches and n in sketches[(m, int(r["replica"]))]]
                pair = _finite([float(((a.double() - b.double()) ** 2).sum())
                                for a, b in itertools.combinations(sks, 2)])
                cell["S"] = statistics.fmean(pair) if pair else None
                cell["replicas_S"] = len(sks)
            s, d = cell.get("S"), cell["D"]
            # drift^2 = D - S/2. S is pure diffusion by construction: replicas share one schedule
            # and one data stream per r, so the common drift cancels in theta_r - theta_r'.
            cell["drift2"] = (d - s / 2) if (s is not None and d is not None) else None
            cell["drift2_frac"] = (cell["drift2"] / d) if (cell["drift2"] is not None and d) else None
            table[f"{m:g}|{n}"] = cell
    out: dict[str, Any] = {"mults": mults, "ns": ns, "cells": table, "alpha_V": {}, "alpha_S": {},
                           "beta_S": {}, "beta_V": {}, "gammaD": {}, "alpha_S_mults": {},
                           "sde_residual": {}, "collapse": {}}
    for n in ns:
        for key, name in (("V", "alpha_V"), ("S", "alpha_S")):
            # Fit over the multipliers that HAVE a value, not only when every one does. The old
            # `all(...)` guard meant a single diverged m deleted alpha_S at that n for the whole
            # grid — which is precisely what extending the design upward in m now causes.
            got = [(m, table[f"{m:g}|{n}"].get(key)) for m in mults]
            got = [(m, y) for m, y in got if y is not None]
            if len(got) >= 2:
                out[name][str(n)] = slope([m for m, _ in got], [y for _, y in got])
                if name == "alpha_S":
                    out["alpha_S_mults"][str(n)] = [m for m, _ in got]
    for m in mults:
        for key, name in (("S", "beta_S"), ("V", "beta_V"), ("D", "gammaD")):
            ys = [table[f"{m:g}|{n}"].get(key) for n in ns]
            out[name][f"{m:g}"] = [slope(ns[i:i + 2], ys[i:i + 2])
                                   if ys[i] is not None and ys[i + 1] is not None else None
                                   for i in range(len(ns) - 1)]

    # ── the SDE identity ────────────────────────────────────────────────────────────────────────
    # Under any Ito SDE with SDE-time t = m*n the diffusion term is S = m * g(t) for some g, hence
    # alpha_S = 1 + beta_g and beta_S = beta_g: the two exponents sit exactly 1 apart. NOTE this is
    # ALGEBRAICALLY EQUIVALENT to the S/m-vs-t collapse below (d logS/d logm - d logS/d logn = 1
    # integrates to S = m*g(mn)) — the two are one test rendered two ways, not two independent
    # confirmations. It also holds for a SATURATING g, so it says nothing about whether the descent
    # is diffusive or relaxed; that reading belongs to beta_S alone.
    resid = []
    for m in mults:
        vals = []
        for i in range(len(ns) - 1):
            a, b = out["alpha_S"].get(str(ns[i + 1])), out["beta_S"][f"{m:g}"][i]
            vals.append((a - b - 1.0) if (a is not None and b is not None) else None)
        out["sde_residual"][f"{m:g}"] = vals
        resid += [abs(v) for v in vals if v is not None]
    out["sde_residual_rms"] = math.sqrt(sum(v * v for v in resid) / len(resid)) if resid else None

    # ── the collapse table ──────────────────────────────────────────────────────────────────────
    # Cells sharing an SDE-time but reached with different multipliers. If the SDE description
    # holds, S/m and drift^2 each depend on t alone, so within a group they agree.
    groups: dict[str, list[dict[str, Any]]] = {}
    for m in mults:
        for n in ns:
            c = table[f"{m:g}|{n}"]
            if c.get("S") is not None:
                groups.setdefault(t_key(c["t"]), []).append(
                    {"m": m, "n": n, "S_over_m": c["S"] / m, "drift2": c.get("drift2"), "D": c["D"]})
    spreads = []
    for key, g in sorted(groups.items(), key=lambda kv: float(kv[0])):
        if len({e["m"] for e in g}) < 2:
            continue
        sm = [e["S_over_m"] for e in g]
        dr = [e["drift2"] for e in g if e["drift2"] is not None and e["drift2"] > 0]
        entry = {"t": float(key), "cells": g,
                 "S_over_m_spread": max(sm) / min(sm) if min(sm) > 0 else None,
                 "drift2_spread": max(dr) / min(dr) if len(dr) > 1 and min(dr) > 0 else None,
                 # rounded for the same reason t_key is: 0.3/0.1 is 2.9999999999999996, which a
                 # `m_range >= 3` admission test silently fails
                 "m_range": round(max(e["m"] for e in g) / min(e["m"] for e in g), 6)}
        out["collapse"][key] = entry
        if entry["S_over_m_spread"] is not None:
            spreads.append(entry["S_over_m_spread"])
    out["collapse_max_spread"] = max(spreads) if spreads else None

    div = {f"{float(r['mult']):g}|{r['replica']}": r["diverged"]
           for r in records if r.get("diverged")}
    out["diverged"], out["n_diverged"] = div, len(div)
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
