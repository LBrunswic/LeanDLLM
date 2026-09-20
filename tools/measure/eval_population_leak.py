"""`[S43.thresholds].frozen_eval_population_leak_max = 0` — the frozen eval populations against a
shard's splits, BEFORE the freeze.

`heldout600` is disjoint from corpus_v2's TRAINED rows by construction: a name is in it because it
is test-side in at least one split, and a run trains on the three-way intersection. That
construction does not carry to a new corpus — measured on corpus_v3, 17 of the 600 are train-side
in all three of v3's own splits, so the v3 arm trained on 17 of its own eval targets. This reads
the committed fixture (`tests/fixtures/eval_populations.json`, the authority; `$data_root` is the
cross-check) and a shard's `splits.json`, and counts, per population, the names that are train-side
in EVERY split (= trainable) and the names the shard does not carry at all (a renamed or removed
mathlib declaration at a new revision is not a leak, but it is a target the arm cannot be scored
on, so it is reported beside the leak). Zero tolerance on the leak; the repair is to score on the
intersection and say so, cheap only while nothing has been spent.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

POPULATIONS = ("heldout600", "pinned200")   # train400 is train-side by design and is not checked


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shard", required=True, help="dir holding splits.json")
    ap.add_argument("--fixture", default="tests/fixtures/eval_populations.json")
    ap.add_argument("--max-leak", type=int, default=0)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    fx = json.loads(Path(args.fixture).read_text(encoding="utf-8"))["populations"]
    doc = json.loads((Path(args.shard) / "splits.json").read_text(encoding="utf-8"))
    assignment: dict[str, dict[str, str]] = doc["assignment"]
    split_names = sorted(doc["splits"])
    src = f"tools/measure/eval_population_leak.py over {args.shard} [m]"
    rows: list[dict[str, Any]] = []
    detail: dict[str, Any] = {}
    for pop in POPULATIONS:
        names = fx[pop]["names"] if "names" in fx[pop] else fx[pop].get("members") or []
        trainable, absent, held = [], [], 0
        for n in names:
            a = assignment.get(n)
            if a is None:
                absent.append(n)
            elif all(a.get(s) == "train" for s in split_names):
                trainable.append(n)
            else:
                held += 1
        detail[pop] = {"n": len(names), "trainable_in_all_splits": len(trainable), "absent": len(absent),
                       "held_out_in_some_split": held, "trainable_names": trainable[:50],
                       "absent_names": absent[:50]}
        rows.append({"key": f"shard.frozen_eval_population_leak_{pop}", "measured": len(trainable),
                     "target": f"<= {args.max_leak}", "tol": "count", "source": src,
                     "verdict": "pass" if len(trainable) <= args.max_leak else "fail"})
        rows.append({"key": f"shard.frozen_eval_population_absent_{pop}", "measured": len(absent),
                     "target": "report-only", "tol": "count", "source": src, "verdict": "pass"})
    total = sum(detail[p]["trainable_in_all_splits"] for p in POPULATIONS)
    rows.insert(0, {"key": "shard.frozen_eval_population_leak", "measured": total,
                    "target": f"<= {args.max_leak}", "tol": "count", "source": src,
                    "verdict": "pass" if total <= args.max_leak else "fail"})
    Path(args.out).write_text(json.dumps({"measurements": rows, "detail": detail, "splits": split_names},
                                         indent=1) + "\n", encoding="utf-8")
    for r in rows:
        print(f"  {r['verdict'].upper():4} {r['key']:48} {r['measured']}")
    return 1 if total > args.max_leak else 0


if __name__ == "__main__":
    raise SystemExit(main())
