"""Arm 3's INERT PROOF, assembly half (plan cozy-humming-stardust §B "Inert proof"; REPORT-ONLY).

Run once with the OLD code and once with the NEW code (`--repo` puts that tree first on `sys.path`),
both on the existing training view 545a1e67 (`corpus_v5e_ml_view`) through the training path itself
(`V5eSource.from_host` on the arm's run config, so the train constructor site is the one exercised).
For a seeded sample of `--rows` train rows and each epoch in `--epochs`, it records

  * every load's PLAN (its pre-arm-3 fields: slots, tiers, K, the counts), digested per row;
  * every COLLATED BATCH (rows taken `--batch` at a time in sample order, `V5eSource.collate` at the
    model's geometry: every array's dtype, shape and bytes, the spans and the cut counts), digested
    per batch;

and writes `<out>/<tag>.<arm>.json` with one digest per row/batch and an overall sha256. Two runs
are identical exactly when their overall shas are equal; `--compare a.json b.json` says so and
names the first difference.

    python tools/measure/v5e_deep/inert_assembly.py --repo <tree> --arm none --tag new --out <dir>
    python tools/measure/v5e_deep/inert_assembly.py --compare <dir>/old.none.json <dir>/new.none.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
import time
from pathlib import Path

ARMS = {"none": "configs/pilot40m-v5e-none.toml", "lean_core": "configs/pilot40m-v5e-leancore.toml"}
PLAN_FIELDS = ("i", "seed", "epoch", "draw", "const_id", "k", "slots", "tiers", "n_gold", "n_distractors",
               "n_context", "context_cut", "context_unshowable", "ablation", "gold_removed",
               "replacements", "gold_kept_out_of_context")


def _h(*parts) -> str:
    h = hashlib.sha256()
    for p in parts:
        h.update(p if isinstance(p, bytes) else repr(p).encode())
        h.update(b"\0")
    return h.hexdigest()


def batch_digest(out) -> str:
    import numpy as np
    parts = []
    for k in sorted(out):
        v = out[k]
        if isinstance(v, np.ndarray):
            parts += [k, str(v.dtype), v.shape, np.ascontiguousarray(v).tobytes()]
        else:
            parts += [k, json.dumps(v, sort_keys=True, default=str)]
    return _h(*parts)


def run(args) -> int:
    repo = Path(args.repo).resolve()
    sys.path.insert(0, str(repo))
    import scmd
    if Path(scmd.__file__).resolve().parents[1] != repo:
        raise SystemExit(f"scmd resolves to {scmd.__file__}, not {repo}")
    from scmd.common.paths import load_host_config
    from scmd.data.view.spec import code_sha
    from scmd.train.run import RunSpec
    from scmd.train.v5e import V5eSource

    cfg = load_host_config(None)
    spec = RunSpec.load(repo / ARMS[args.arm], [f"seed={args.seed}"])
    t0 = time.time()
    src = V5eSource.from_host(cfg, spec, device="cpu")
    rows = sorted(random.Random(args.sample_seed).sample(sorted(int(i) for i in src.universe), args.rows))
    plans, batches = [], []
    for e in args.epochs:
        src.set_epoch(e)
        for i in rows:
            p = src.asm.plan(i, seed=src.seed, epoch=e)
            plans.append(_h(e, i, tuple(getattr(p, f) for f in PLAN_FIELDS)))
        for b in range(0, len(rows), args.batch):
            idx = rows[b:b + args.batch]
            out = src.collate([src.assemble(i, epoch=e) for i in idx])
            batches.append(_h(e, b, batch_digest(out)))
    doc = {"repo": str(repo), "code_sha": code_sha(), "arm": args.arm, "config": ARMS[args.arm],
           "seed": src.seed, "view_id": src.shard.manifest["view"]["view_id"], "shard": str(src.shard.dir),
           "rows": len(rows), "sample_seed": args.sample_seed, "epochs": list(args.epochs),
           "batch": args.batch, "n_plans": len(plans), "n_batches": len(batches),
           "plans_sha256": _h(*plans), "batches_sha256": _h(*batches),
           "seconds": round(time.time() - t0, 1), "plan_digests": plans, "batch_digests": batches,
           "assembler": {"cutoff": src.asm.cutoff, "c_max": src.asm.c_max, "H": src.asm.H,
                         "k_max": src.asm.k_max, "buckets": list(src.asm.buckets), "draw": src.asm.draw_how}}
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    p = out / f"{args.tag}.{args.arm}.json"
    p.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in doc.items() if not k.endswith("_digests")}))
    return 0


def compare(a: str, b: str) -> int:
    x, y = (json.loads(Path(p).read_text(encoding="utf-8")) for p in (a, b))
    same = {k: x[k] == y[k] for k in ("plans_sha256", "batches_sha256", "n_plans", "n_batches", "view_id",
                                      "rows", "epochs", "assembler")}
    first = {}
    for k in ("plan_digests", "batch_digests"):
        d = [j for j, (u, v) in enumerate(zip(x[k], y[k])) if u != v]
        first[k] = d[:3]
    res = {"a": a, "b": b, "code_sha": [x["code_sha"], y["code_sha"]], "identical": all(same.values()),
           "same": same, "first_differences": first}
    print(json.dumps(res, indent=1))
    return 0 if res["identical"] else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo")
    ap.add_argument("--arm", choices=sorted(ARMS), default="none")
    ap.add_argument("--tag", default="run")
    ap.add_argument("--out", default="/data/scmd/scratch/v5e/deep-view/inert")
    ap.add_argument("--rows", type=int, default=2048)
    ap.add_argument("--epochs", type=int, nargs="+", default=[0, 5, 99])
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--sample-seed", type=int, default=20261013)
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--compare", nargs=2)
    a = ap.parse_args()
    return compare(*a.compare) if a.compare else run(a)


if __name__ == "__main__":
    raise SystemExit(main())
