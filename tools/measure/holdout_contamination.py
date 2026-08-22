"""HOLD-OUT CONTAMINATION: does a held-out row have a near-twin in the set the model trained on?

    python tools/measure/holdout_contamination.py                # ~minutes, CPU only, no Lean
    python tools/measure/holdout_contamination.py --threshold 0.8 --out /tmp/c.json

NOT A GATED MEASUREMENT. It re-uses `scmd.data.splits.near_duplicate_pairs` and
`scmd.data.build.target_text` unchanged, so the signature is the build's own and the numbers are
comparable to `shard.near_dup_frac`.

WHY IT EXISTS, AND IT IS NOT THE CHECK THE BUILD RUNS. `scmd.data.cli.cmd_build` calls
`near_duplicate_pairs(splits[0], ...)` — **the `file` split, alone**. Two things follow that nothing
in the repo says:

  * `temporal`'s 5,639 test rows and `novel_premises`' 9,641 have NEVER been checked for a training
    near-twin. Together they are 63% of the population a held-out loss is computed over.
  * the train side it checks is each split's OWN train side, which is larger than the set the arms
    actually trained on. `ShardSource` trains on the THREE-WAY INTERSECTION (168,807 of 192,836), so
    the build's check compares against rows the model never saw. That direction is conservative — a
    larger train side can only find more twins — but it answers a different question.

The question a held-out loss needs answered is exactly one: **is a row I am scoring a near-duplicate
of a row the model was trained on?** A contaminated held-out set makes a falling curve mean
something other than generalisation, and `tools/measure/heldout_loss.py` publishes that curve. This
is its control, and it is deliberately a separate pass so that neither can quietly define the other.

BLOCKED, NOT ALL-PAIRS. `near_duplicate_pairs` blocks on shared rare shingles; a pair sharing no
token above the blocking cutoff cannot reach the threshold, so blocking changes cost and not
answers. That is the shipped implementation's own guarantee and this pass does not re-derive it.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def main() -> int:
    from scmd.common.paths import load_host_config
    from scmd.common.schemas import SPLITS
    from scmd.data.build import target_text
    from scmd.data.cli import _corpus_inputs                # noqa: PLC2701
    from scmd.data.shard import ShardReader
    from scmd.data.splits import Split, load_assignment, near_duplicate_pairs, split_indices

    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shard", default="corpus_v2")
    ap.add_argument("--threshold", type=float, default=0.9,
                    help="Jaccard on shingled statements; 0.9 is the build's own bar")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    t0 = time.time()
    cfg = load_host_config()
    shard_dir = cfg.shard_root / args.shard
    reader = ShardReader(shard_dir)
    assignment = load_assignment(shard_dir)
    # A11: the SHARD names its own inputs. Passing it is what stops this pass reading
    # corpus_v2's extraction under another shard, exit 0, with the error invisible in the
    # headline figures (`doc/corpus-review-2026-08-19.md` §8, five instruments).
    _c, records, _d = _corpus_inputs(
        argparse.Namespace(host=cfg.name, records="", deps="", shard=args.shard))

    # THE TRAINING UNIVERSE, not a split's train side: `split_indices(side="train")` over ALL THREE
    # splits is what `ShardSource.universe_for` hands the loop, and it is the only set the arms saw.
    train_rows = set(split_indices(reader.decls, assignment, side="train", splits=SPLITS))
    per_split_rows = {s: set(split_indices(reader.decls, assignment, side="test", splits=(s,)))
                      for s in SPLITS}
    union_rows = set().union(*per_split_rows.values())
    train_names = {reader.decls[i] for i in train_rows}
    print(f"train universe {len(train_rows):,} rows / {len(train_names):,} names · "
          f"held out {len(union_rows):,}", file=sys.stderr)

    wanted = train_names | {reader.decls[i] for i in union_rows}
    statements: dict[str, str] = {}
    with records.open(encoding="utf-8") as fh:
        for line in fh:
            rec = json.loads(line)
            for d in (rec.get("decls") or ()):
                n = d.get("full_name")
                if n in wanted:
                    statements[n] = target_text(d)
    print(f"{len(statements):,} statements rendered in {time.time() - t0:.0f}s", file=sys.stderr)

    def _check(name: str, rows: set[int]) -> dict[str, Any]:
        # A duplicated declaration NAME lands on one side for both its rows (`write_splits`
        # partitions `set(decls)`), so a name-keyed check cannot see the two apart. That is
        # GAP-M2-013 and it is why the row counts and the name counts are BOTH reported.
        names = {reader.decls[i] for i in rows} - train_names
        sp = Split(name=name if name in SPLITS else "file",
                   train=frozenset(train_names), test=frozenset(names),
                   basis="held-out contamination probe")
        r = near_duplicate_pairs(sp, statements, threshold=args.threshold)
        return {"n_rows": len(rows), "n_names": len(names), "n_checked": r.n_test,
                "n_near_dup": r.n_near_dup,
                "frac": r.n_near_dup / r.n_test if r.n_test else 0.0,
                "offenders": r.offenders[:25]}

    out: dict[str, Any] = {
        "shard": args.shard,
        "corpus_id": reader.manifest.corpus_id,
        "threshold": args.threshold,
        "train_universe_rows": len(train_rows),
        "train_universe_names": len(train_names),
        "populations": {"union": _check("union", union_rows),
                        **{s: _check(s, per_split_rows[s]) for s in SPLITS}},
        "rule": "scmd.data.splits.near_duplicate_pairs on scmd.data.build.target_text — the BUILD's "
                "own signature and threshold — but against the THREE-WAY TRAIN INTERSECTION the "
                "arms actually saw, and over all three test sides rather than `file` alone",
        "differs_from_build": "cmd_build checks splits[0] only, against that split's own train side",
        "host": cfg.name,
        "wall_s": round(time.time() - t0, 1),
    }

    dest = Path(args.out) if args.out else (
        Path(cfg.data_root) / "data" / "holdout_contamination" / f"{args.shard}.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    for k, v in out["populations"].items():
        print(f"  {k:16s} {v['n_near_dup']:4d} / {v['n_checked']:6,} = {100 * v['frac']:.4f}%",
              file=sys.stderr)
    print(f"wrote {dest} in {out['wall_s']}s", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
