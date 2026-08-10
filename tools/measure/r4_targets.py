"""Draw R4's three target sets ONCE and write them down, so the draw is an input and not a program.

    python tools/measure/r4_targets.py --out-dir $data_root/data/s17_v1/r4

NOT A GATED MEASUREMENT. It selects rows; it computes nothing a threshold reads.

WHY THIS IS A FILE AND NOT A CALL INSIDE THE SCORER — THE S15 LESSON, PAID FOR ONCE ALREADY.
Regenerating `gold_oracle.jsonl` after an extractor change produced 200 declarations sharing ZERO
rows with the committed set, and a control build at the change's parent reproduced the NEW draw — so
the drift was latent rather than caused by it. A moving draw silently voids every test keyed to
declaration names. `[S17]` pairs two arms BY TARGET across nine separate GPU jobs spread over a day;
if `probe_targets` is called independently by each of them, a corpus rebuild between job 2 and job 7
re-rolls the draw and the pairing becomes a scrambled join that `gate.paired_indicators` can only
catch if the names actually differ.

So the draw happens once, here, and every scorer takes `--names-from`.

THE THREE SETS ARE DRAWN INDEPENDENTLY AND THEY OVERLAP, WHICH IS CORRECT.
`file`, `temporal` and `novel_premises` are three different partitions of one corpus, so a row can
be test-side in more than one. Each set is that split's own draw; forcing them disjoint would make
each set unrepresentative of the split it is supposed to measure.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

SPLITS = ("file", "temporal", "novel_premises")


def main() -> int:
    from scmd.common.paths import load_host_config
    from scmd.data.splits import load_assignment
    from scmd.eval.smoke import probe_targets
    from scmd.train.run import RunSpec, ShardSource

    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="configs/pilot40m.toml")
    ap.add_argument("--n", type=int, default=0, help="0 = `[S17].n_theorems_min`")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--host", default="")
    ap.add_argument("--force", action="store_true",
                    help="overwrite an existing draw. Refused by default: the whole point of this "
                         "file is that the draw does not move underneath a campaign")
    args = ap.parse_args()

    cfg = load_host_config(args.host or None)
    import tomllib
    gates = tomllib.loads(
        (Path(__file__).resolve().parents[2] / "config" / "gates.toml").read_text("utf-8"))
    n = int(args.n or gates["S17"]["thresholds"]["n_theorems_min"])

    spec = RunSpec.load(Path(args.config))
    src = ShardSource.from_host(cfg, spec, device="cpu")
    reader = src.base.reader
    assignment = load_assignment(cfg.shard_root / spec.shard)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, object] = {
        "_doc": "R4's pinned target draw. Every s17-pass1 job reads these; none re-draws.",
        "n_requested": n, "seed": spec.seed, "shard": spec.shard, "config": str(args.config),
        "splits": {},
    }
    for split in SPLITS:
        dest = out_dir / f"targets-{split}.jsonl"
        if dest.exists() and not args.force:
            raise SystemExit(f"{dest} exists. Re-drawing would move the target set underneath a "
                             "campaign that pairs by target; pass --force if that is the intent.")
        rows = probe_targets(reader.decls, assignment, split=split, n=n, seed=spec.seed,
                             side="test")
        names = [reader.decls[i] for i in rows]
        dest.write_text("".join(json.dumps({"decl": d}) + "\n" for d in names), encoding="utf-8")
        manifest["splits"][split] = {"n": len(names), "file": dest.name,
                                     "first": names[0] if names else None,
                                     "last": names[-1] if names else None}
        print(f"{split}: {len(names)} targets -> {dest}", file=sys.stderr)
        if len(names) < n:
            print(f"  WARNING: {split} yielded {len(names)} of {n} requested — `[S17]`'s "
                  f"n_theorems_min is {n} and a short set makes that row unsatisfiable",
                  file=sys.stderr)
    # the overlap, reported rather than left for a reader to wonder about
    sets = {s: {json.loads(ln)["decl"]
                for ln in (out_dir / f"targets-{s}.jsonl").read_text("utf-8").splitlines() if ln}
            for s in SPLITS}
    manifest["pairwise_overlap"] = {
        f"{a}&{b}": len(sets[a] & sets[b])
        for i, a in enumerate(SPLITS) for b in SPLITS[i + 1:]}
    manifest["three_way_overlap"] = len(sets["file"] & sets["temporal"] & sets["novel_premises"])
    (out_dir / "targets-manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"overlap {manifest['pairwise_overlap']} · three-way {manifest['three_way_overlap']}",
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
