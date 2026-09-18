"""The per-step TRACE layer of `lr_branches.py`: catapult incidence, firing step, update norm.

`lr_branches_read.py` reduces the interval statistics (`S`, `D`, the SDE-time collapse) and never
looks at `trace`. Every catapult figure in `doc/p17-catapult.md` was therefore produced by a
throwaway script, which is how amendment 13's two corrections got in: a five-branch SAMPLE gave a
step bound that silently picked one of two available statistics, and a pooled count double-counted
initial conditions shared between two grids. Both are properties of a reader, not of the data.

So the trace layer gets one reader, and the figures the doc quotes are re-derivable by command.
Three rules it enforces rather than documents:

* **The window is part of the metric.** Amendment 9 pins the catapult metric to the first 50 steps.
  A peak searched over a full 300- or 2000-step trace is a different quantity, and at low
  multipliers it is just the noisiest step of a flat run.
* **Firing step and peak step are different numbers.** The latest first-crossing is 26 and the
  latest peak is 42 over the same 68 branches. `fired_at` returns both, named, so no caller can
  write "fires at" and mean whichever it happened to compute.
* **A record is keyed by its initial condition, not by its file.** `(seed, replica)` fixes the data
  order and mask stream independently of `m`, so the same `(m, r)` in two out-dirs is one initial
  condition measured twice, not two replicas.

No torch: the records are JSON and this runs in the `unit` tier on any host.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

CATAPULT_WINDOW = 50      # amendment 9: the metric's window, not a display choice
CATAPULT_THRESHOLD = 2.0  # amendment 11: on the ABSOLUTE peak, not peak/loss[0]

LOSS = 1
UPDATE_NORM = 4


def _rows(rec: Mapping[str, Any]) -> list[list[float]]:
    return list(rec.get("trace") or [])


def peak(rec: Mapping[str, Any], window: int | None = CATAPULT_WINDOW) -> float | None:
    """Max loss within `window` steps. `window=None` searches the whole trace, which is a
    DIFFERENT quantity and is only ever the right one when comparing against the window."""
    rows = [r for r in _rows(rec) if window is None or r[0] <= window]
    return max((r[LOSS] for r in rows), default=None)


def fired_at(rec: Mapping[str, Any],
             threshold: float = CATAPULT_THRESHOLD,
             window: int | None = CATAPULT_WINDOW) -> dict[str, int | None]:
    """Both step statistics, named. `crossed` is the first step above `threshold`; `peaked` is the
    step of the maximum. They differ by up to 38 steps in the measured campaign, so a caller that
    wants "when did it fire" must say which."""
    rows = [r for r in _rows(rec) if window is None or r[0] <= window]
    if not rows:
        return {"crossed": None, "peaked": None}
    crossed = next((int(r[0]) for r in rows if r[LOSS] > threshold), None)
    return {"crossed": crossed,
            "peaked": int(max(rows, key=lambda r: r[LOSS])[0]) if crossed is not None else None}


def has_update_norm(rec: Mapping[str, Any]) -> bool:
    """Records written before the column existed have four trace columns and are not an error —
    they are simply silent on row 3. `trace_cols` is in the record so this is a check, not a guess."""
    cols = rec.get("trace_cols") or []
    return "update_norm" in cols and all(len(r) > UPDATE_NORM for r in _rows(rec))


def update_norm(rec: Mapping[str, Any],
                window: int | None = CATAPULT_WINDOW) -> dict[str, float] | None:
    """Peak and median ‖Δθ‖ over the window, and both divided by η.

    The ratio is the quantity row 3 turns on: if AdamW's per-coordinate normalisation bounds the
    update to ~η whatever the gradient does, ‖Δθ‖/η is near-flat across multipliers over which the
    loss peak spans four orders of magnitude."""
    if not has_update_norm(rec):
        return None
    rows = [r for r in _rows(rec) if window is None or r[0] <= window]
    vals = sorted(float(r[UPDATE_NORM]) for r in rows)
    if not vals:
        return None
    lr = float(rec["lr"])
    mx, med = vals[-1], vals[len(vals) // 2]
    return {"max": mx, "median": med, "max_over_lr": mx / lr, "median_over_lr": med / lr}


def initial_condition(rec: Mapping[str, Any]) -> tuple[Any, int, float]:
    """What makes two records the SAME draw: the seed, the replica index, and the multiplier.

    `IndexStream(run_seed=f"lrbranch-{seed}-{r}")` and `MdlmObjective(seed + 1000*(r+1))` depend on
    (seed, r) alone, so the same (m, r) in two out-dirs shares weights AND data. Amendment 13
    measured the consequence: such a pair is bit-identical at step 1 and then diverges chaotically."""
    return (rec.get("seed"), int(rec["replica"]), float(rec["mult"]))


def load_dirs(dirs: Iterable[Path]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for d in dirs:
        for f in sorted(Path(d).glob("*_r*.json")):
            try:
                rec = json.loads(f.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                continue                      # a truncated record is absent, never half-read
            if rec.get("trace"):
                rec["_src"] = str(f)
                out.append(rec)
    return out


def incidence(records: Sequence[Mapping[str, Any]],
              threshold: float = CATAPULT_THRESHOLD,
              window: int | None = CATAPULT_WINDOW,
              distinct: bool = True) -> dict[float, dict[str, Any]]:
    """Catapult incidence per learning rate.

    `distinct=True` counts each initial condition ONCE however many out-dirs hold it, and reports
    the repeat count separately — because a cell measured twice is not two replicas. `repeats` is
    what Phase 0h reads; `n` is what a replica count means everywhere else."""
    seen: dict[float, dict[tuple, list[float]]] = defaultdict(lambda: defaultdict(list))
    for rec in records:
        p = peak(rec, window)
        if p is not None:
            seen[round(float(rec["lr"]), 9)][initial_condition(rec)].append(p)
    out: dict[float, dict[str, Any]] = {}
    for lr, cells in sorted(seen.items()):
        peaks = [ps[0] if distinct else max(ps) for ps in cells.values()]
        flat = [p for ps in cells.values() for p in ps]
        out[lr] = {"n": len(cells),
                   "fired": sum(1 for p in peaks if p > threshold),
                   "peaks": sorted(peaks),
                   "repeats": {k[1]: len(v) for k, v in sorted(cells.items())},
                   "n_records": len(flat)}
    return out


def largest_gap(peaks: Sequence[float]) -> tuple[float, float, float] | None:
    """The bimodality statistic: the widest multiplicative gap with no branch inside it.

    Quoted in `doc/p17-catapult.md` as the reason an INCIDENCE is the right summary — a mean would
    report a value no branch ever takes."""
    xs = sorted(p for p in peaks if p > 0)
    if len(xs) < 2:
        return None
    lo, hi = max(((xs[i], xs[i + 1]) for i in range(len(xs) - 1)), key=lambda ab: ab[1] / ab[0])
    return (hi / lo, lo, hi)


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("dirs", nargs="+", type=Path)
    ap.add_argument("--threshold", type=float, default=CATAPULT_THRESHOLD)
    ap.add_argument("--window", type=int, default=CATAPULT_WINDOW)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)

    recs = load_dirs(a.dirs)
    inc = incidence(recs, a.threshold, a.window)
    allp = [p for v in inc.values() for p in v["peaks"]]

    if a.json:
        print(json.dumps({"incidence": {str(k): v for k, v in inc.items()},
                          "largest_gap": largest_gap(allp),
                          "n_records": len(recs)}, indent=1))
        return 0

    print(f"{len(recs)} traced records, {sum(v['n'] for v in inc.values())} distinct initial "
          f"conditions, window {a.window}, threshold {a.threshold}")
    print(f"\n{'eta':>12} {'fired':>7} {'peaks (first ' + str(a.window) + ' steps)'}")
    for lr, v in inc.items():
        rep = "" if set(v["repeats"].values()) == {1} else f"   repeats={v['repeats']}"
        print(f"{lr:>12.4e} {v['fired']:>3}/{v['n']:<3} "
              f"{' '.join(f'{p:.2f}' for p in v['peaks'])}{rep}")

    fires = [(fired_at(r, a.threshold, a.window), r) for r in recs]
    fires = [(f, r) for f, r in fires if f["crossed"] is not None]
    if fires:
        print(f"\n{len(fires)} events: latest first-crossing "
              f"{max(f['crossed'] for f, _ in fires)}, latest peak "
              f"{max(f['peaked'] for f, _ in fires)}")
    g = largest_gap(allp)
    if g:
        print(f"largest multiplicative gap: {g[0]:.2f}x between {g[1]:.3f} and {g[2]:.3f}")

    un = [(r, update_norm(r, a.window)) for r in recs if has_update_norm(r)]
    if un:
        print(f"\nupdate norm ({len(un)} records carry the column)")
        print(f"{'m':>8} {'eta':>11} {'max':>11} {'max/eta':>11} {'med/eta':>11}")
        for r, u in sorted(un, key=lambda x: float(x[0]['mult'])):
            print(f"{float(r['mult']):>8g} {float(r['lr']):>11.4e} {u['max']:>11.4g} "
                  f"{u['max_over_lr']:>11.4g} {u['median_over_lr']:>11.4g}")
    else:
        print("\nupdate norm: NO record carries the column (trace_cols width 4)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
