"""#7 TrainRowsStatClaim: recount the trainable rows with the run side's own code.

`scmd.train.v5e.train_universe` -> `scmd.data.view.splits2.train_rows(doc, Shard2(view), split)` over the
view's `examples/const.i64` and `splits.json`'s `assignment_by_id`, against `splits.json`'s `stats.train_rows`.
Read-only. Writes one JSON document (sorted keys) to --out.

    PYTHONNOUSERSITE=1 PYTHONPATH=/home/maxbrain/LeanDLLM-lp2 ~/miniconda3/envs/scmd/bin/python \
        lean/scmd-lp/tools/evidence/train_rows.py --out /data/scmd/scratch/v6/lp-evidence/train_rows.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--view", default="/data/scmd/shards/corpus_v6_ml_view")
    ap.add_argument("--split", default="mathlib,p2m,ns_euler,init,std")
    ap.add_argument("--out", default="", help="write the document here too (stdout always)")
    a = ap.parse_args()
    from scmd.data.view.shard2 import Shard2
    from scmd.train.v5e import train_universe

    root = Path(a.view)
    names = a.split.split(",")
    universe, doc = train_universe(root, Shard2(root), names)
    out = {"format": "scmd-lp-evidence/train-rows/1", "view": a.view, "split": names,
           "n_const": int(len(Shard2(root).const)), "n_train_universe": len(universe or ()),
           "stats_train_rows": int(doc["stats"]["train_rows"]),
           "splits_sha256": sha256_file(root / "splits.json"),
           "const_sha256": sha256_file(root / "examples" / "const.i64")}
    if a.out:
        Path(a.out).write_text(json.dumps(out, sort_keys=True, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, sort_keys=True))


if __name__ == "__main__":
    main()
