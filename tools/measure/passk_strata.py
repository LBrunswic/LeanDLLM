"""pass@k on the ambient-floor STRATA of the 200 pinned targets, from verdict shards. No Lean, no GPU.

NOT A GATED MEASUREMENT. `tools/measure/score_passk.py` reports the AGGREGATE pass@k over all
targets and keeps no per-target detail. `doc/pass1-audit.md` showed why the aggregate is not
enough to read: a zero-parameter policy — one tactic word — closes 53 of the 200 (GAP-M7-007,
`tests/fixtures/ambient_baseline.json`), so a model's aggregate carries the default simp set's
reach inside it. This joins the same verdict shards `score_passk` reads and reports pass@k
separately on the REACHABLE 53 and the COMPLEMENT 147 — the stratum the pre-registered ranking key
(`tests/fixtures/main150m_eval_prereg.json`) lives in — for every variant present.

The join, the estimator and the strata are `scmd.report.s18`'s (`verdict_counts`,
`stratum_pass_at_k`), so the number this prints and the number the S18 report carries cannot drift.

Example:
    python tools/measure/passk_strata.py \\
        --verdicts /data/scmd/data/s17_v1/p256/verdicts-node1.jsonl --ks 1,8,32,64 \\
        --out /data/scmd/data/s18_v1/pilot-file-strata.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.common.paths import repo_root                        # noqa: E402
from scmd.report.s18 import stratum_pass_at_k, verdict_counts   # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--verdicts", required=True, nargs="+")
    ap.add_argument("--ks", default="1,8,32")
    ap.add_argument("--strata-from", default="",
                    help="JSON with `reachable_decls`; default tests/fixtures/ambient_baseline.json")
    ap.add_argument("--out", default="")
    ap.add_argument("--measured-at", default="")
    ap.add_argument("--host", default="")
    args = ap.parse_args()

    strata_path = Path(args.strata_from) if args.strata_from else \
        repo_root() / "tests" / "fixtures" / "ambient_baseline.json"
    reachable = list(json.loads(strata_path.read_text(encoding="utf-8"))["reachable_decls"])
    ks = [int(k) for k in args.ks.split(",") if k.strip()]

    counts, conflicts = verdict_counts([Path(p) for p in args.verdicts])
    out: dict = {"_doc": "pass@k per ambient-floor stratum, joined from verdict shards. NOT A GATED "
                         "MEASUREMENT.",
                 "strata_from": str(strata_path), "n_reachable": len(reachable),
                 "inputs": list(args.verdicts), "measured_at": args.measured_at, "host": args.host,
                 "verdict_conflicts": conflicts, "variants": {}}
    for variant, per_target in sorted(counts.items()):
        comp = [d for d in per_target if d not in set(reachable)]
        row: dict = {"n_targets": len(per_target), "n_complement": len(comp),
                     "n_reachable_present": sum(1 for d in reachable if d in per_target)}
        for name, decls in (("aggregate", None), ("reachable", reachable), ("complement", comp)):
            row[name] = {}
            for k in ks:
                r = stratum_pass_at_k(per_target, decls, k)
                row[name][f"pass_at_{k}"] = None if r is None else round(r["pass_at_k"], 6)
                if r is not None:
                    row[name]["ever_solved"] = r["ever_solved"]
                    row[name]["n_targets_scored"] = r["n_targets"]
        out["variants"][variant] = row
        agg, rc, cp = row["aggregate"], row["reachable"], row["complement"]
        print(f"{variant:28s} " + "  ".join(
            f"pass@{k}: agg {agg.get(f'pass_at_{k}')} / reach {rc.get(f'pass_at_{k}')} / "
            f"compl {cp.get(f'pass_at_{k}')}" for k in ks))
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(out, indent=2, sort_keys=True) + "\n",
                                  encoding="utf-8")
        print(f"-> {args.out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
