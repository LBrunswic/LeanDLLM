"""ARM-vs-CONTROL POINTER-MRR DELTA — the WL-channel campaign's decision rule, computed.

    python tools/measure/pointer_mrr_delta.py --arm s33-cdepth --control s33-control
    python tools/measure/pointer_mrr_delta.py --arm-json a.json --control-json b.json --out d.json

WHY THIS EXISTS. `[S31]` and `[S33]` both decide transfer on `eval.pointer_mrr_delta_*` — "paired
bootstrap CI over held-out gold-premise rows, zero-gold rows excluded and their fraction reported".
`tools/measure/pointer_mrr.py` produces ONE arm's number and its per-declaration values; nothing
computed the delta, which is how `[S31]` came to declare its own decision rule against nothing.
`tools/measure/gate_key_producers.py` names that gap WR-121 and
`tests/unit/test_gate_key_producers.py` carried the three `[S31]` rows in KNOWN_UNSATISFIABLE. This
file is the missing half; `scmd.report.cli s33-gate` is what turns it into rows.

WHAT IS PAIRED, AND WHY IT HAS TO BE. Each side's `per_decl` maps a declaration to ITS OWN mean
reciprocal rank over that declaration's gold slots. The delta is taken over the INTERSECTION of the
two declaration sets, per declaration, so a difference in which rows each side could score cannot
masquerade as a difference in quality. Rows only one side scored are counted and reported, never
silently dropped into an unpaired mean.

THREE REFUSALS, EACH FROM A FAILURE THIS CAMPAIGN HAS ALREADY PAID FOR:

  * DIFFERENT HELD-OUT DESIGNS. `design_sha` pins the population, the epoch and the assembly seed.
    Two runs scored under different designs are two different questions, and their difference is
    not a delta. Refused, not warned.
  * DIFFERENT HOSTS. GAP-M7-008 measured host nondeterminism flipping 11 of 200 targets on an
    IDENTICAL checkpoint. An arm drawn on one card against a control drawn on another is void —
    `[S31]`'s clause says so and `[S33]`'s repeats it, because node1's card is out for repair and
    the borrowed hosts are where the arms run.
  * AN EMPTY INTERSECTION, or one so small the CI is meaningless. A delta over three declarations
    is a number with the shape of a measurement.

THE CI IS A PAIRED PERCENTILE BOOTSTRAP over the per-declaration differences, seeded so the same
two artifacts always yield the same interval. It is deliberately not a t-interval: per-declaration
MRR is bounded in (0, 1], discrete at the low ranks, and visibly skewed.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path
from typing import Any, Mapping, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

#: Below this many paired declarations the interval is reported but marked untrustworthy. Not a
#: gate: `[S31]`/`[S33]` bar nothing on n, they bar on the CI, and a stage that silently dropped an
#: under-powered comparison would be hiding the very thing the reader needs.
MIN_PAIRED = 200

BOOTSTRAP = 10_000
SEED = 20260825


def paired_deltas(arm: Mapping[str, float],
                  control: Mapping[str, float]) -> tuple[list[str], list[float]]:
    """(declarations, arm − control) over the intersection, in a stable order."""
    common = sorted(set(arm) & set(control))
    return common, [float(arm[d]) - float(control[d]) for d in common]


def bootstrap_ci(deltas: Sequence[float], *, resamples: int = BOOTSTRAP, seed: int = SEED,
                 alpha: float = 0.05) -> tuple[float, float]:
    """Percentile CI of the mean paired difference. Seeded: same inputs, same interval."""
    import random

    n = len(deltas)
    if n == 0:
        return (float("nan"), float("nan"))
    rnd = random.Random(seed)
    means = []
    for _ in range(resamples):
        s = 0.0
        for _ in range(n):
            s += deltas[rnd.randrange(n)]
        means.append(s / n)
    means.sort()
    lo = means[int((alpha / 2) * resamples)]
    hi = means[min(resamples - 1, int((1 - alpha / 2) * resamples))]
    return (lo, hi)


def compare(arm_doc: Mapping[str, Any], control_doc: Mapping[str, Any], *,
            resamples: int = BOOTSTRAP, seed: int = SEED) -> dict[str, Any]:
    """The whole comparison, refusals included. Pure — no filesystem, no torch."""
    a_sha, c_sha = arm_doc.get("design_sha"), control_doc.get("design_sha")
    if a_sha != c_sha:
        raise ValueError(
            f"held-out designs differ: arm {a_sha!r} vs control {c_sha!r}. Two runs scored under "
            "different designs are two different questions and their difference is not a delta")
    a_host, c_host = arm_doc.get("host"), control_doc.get("host")
    if a_host and c_host and a_host != c_host:
        raise ValueError(
            f"arm drew on {a_host!r} and control on {c_host!r}. GAP-M7-008 measured host "
            "nondeterminism flipping 11 of 200 targets on an identical checkpoint; a cross-host "
            "delta is void ([S31]'s clause, [S33]'s repeat of it)")

    arm_pd = arm_doc.get("per_decl") or {}
    ctl_pd = control_doc.get("per_decl") or {}
    decls, deltas = paired_deltas(arm_pd, ctl_pd)
    if not deltas:
        raise ValueError(
            f"no declaration scored by both sides (arm {len(arm_pd)}, control {len(ctl_pd)}). "
            "Until 2026-08-22 `per_decl` was silently empty for every run — check that both "
            "artifacts were produced after that fix before reading this as a real disjointness")

    lo, hi = bootstrap_ci(deltas, resamples=resamples, seed=seed)
    mean = sum(deltas) / len(deltas)
    return {
        "arm": arm_doc.get("run"), "control": control_doc.get("run"),
        "delta": round(mean, 6),
        "ci95": [round(lo, 6), round(hi, 6)],
        "excludes_zero": bool(lo > 0 or hi < 0),
        "median_delta": round(statistics.median(deltas), 6),
        "n_paired": len(deltas),
        "n_arm_only": len(set(arm_pd) - set(ctl_pd)),
        "n_control_only": len(set(ctl_pd) - set(arm_pd)),
        "underpowered": len(deltas) < MIN_PAIRED,
        "arm_mrr": arm_doc.get("mrr"), "control_mrr": control_doc.get("mrr"),
        "arm_zero_gold_frac": arm_doc.get("zero_gold_frac"),
        "control_zero_gold_frac": control_doc.get("zero_gold_frac"),
        "design_sha": a_sha, "host": a_host or c_host,
        "arm_step": arm_doc.get("step"), "control_step": control_doc.get("step"),
        "bootstrap": {"resamples": resamples, "seed": seed, "kind": "paired percentile"},
        # The declaration-level differences are NOT written out: 100k+ floats per comparison, and
        # the two `pointer_mrr.py` artifacts this reads are already the record they come from.
        "sample_decls": decls[:5],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--arm", default="", help="run id; its pointer_mrr artifact is looked up")
    ap.add_argument("--control", default="", help="run id of the control it is read against")
    ap.add_argument("--arm-json", default="", help="explicit path, instead of --arm")
    ap.add_argument("--control-json", default="", help="explicit path, instead of --control")
    ap.add_argument("--resamples", type=int, default=BOOTSTRAP)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    from scmd.common.paths import load_host_config

    cfg = load_host_config()
    base = Path(cfg.data_root) / "data" / "pointer_mrr"

    def _load(explicit: str, run: str, what: str) -> dict[str, Any]:
        p = Path(explicit) if explicit else base / f"{run}.json"
        if not p.is_file():
            raise SystemExit(f"no {what} pointer-MRR artifact at {p}; run "
                             f"`tools/measure/pointer_mrr.py --run {run or '<run>'}` first")
        return json.loads(p.read_text(encoding="utf-8"))

    arm_doc = _load(args.arm_json, args.arm, "arm")
    ctl_doc = _load(args.control_json, args.control, "control")
    try:
        doc = compare(arm_doc, ctl_doc, resamples=args.resamples, seed=args.seed)
    except ValueError as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2

    dest = Path(args.out) if args.out else (base / f"delta-{doc['arm']}-vs-{doc['control']}.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"delta {doc['delta']:+.6f}  95% CI [{doc['ci95'][0]:+.6f}, {doc['ci95'][1]:+.6f}]  "
          f"n={doc['n_paired']}"
          + ("  UNDERPOWERED" if doc["underpowered"] else "")
          + f"  -> {dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
