"""Draw NAMED TARGET POPULATIONS and write them as `--names-from` files. No Lean, no GPU, seconds.

NOT A GATED MEASUREMENT. Every campaign so far scored ONE population — the 200 names pinned in
`/data/scmd/data/s17_v1/stageA-names.jsonl`, drawn from the `file` split's test side — and every
reading of the ceiling therefore rests on 200 rows whose partition (53 ambient-trivial, 17
unwinnable, 130 informative) is itself most of the answer. This tool widens that, deliberately and
reproducibly, into populations that ask DIFFERENT questions:

  * `heldout` — the complement of what the arm trained on: the union of the three per-split test
    sides, which is `scmd.eval.heldout.heldout_design`'s population, NOT any one split's test side.
    `ShardSource` trains on the three-way INTERSECTION, so a `file`-test row can still be train-side
    of `temporal` and `novel_premises`; only the union is honestly unseen. Drawn DISJOINT from the
    pinned 200 by default, so the pinned set stays an independent reference and the two can be
    pooled or read apart.
  * `train` — the three-way train intersection. The memorisation control. A model whose `train`
    pass@32 equals its `heldout` pass@32 has not memorised; a large gap prices what the 100 epochs
    bought. Nothing in this project has ever measured it, so every "the model cannot prove" reading
    to date is unable to distinguish "cannot" from "never saw".
  * `v3only` — declarations present in a SECOND shard and absent from this one. Against corpus_v3
    that is the 66 libraries beyond mathlib: out-of-distribution by construction, and the only
    population that asks whether anything transfers past the training corpus.

TWO NAMES, TWO SHARDS, ONE POPULATION. `main` reads `corpus_v2_ms32k` and `pilot` reads `corpus_v2`
— different shards, 413 rows apart — so a population meant for a PAIRED comparison must resolve in
both or the pair silently scores different rows. `--also-in` intersects against another shard's
`decls.txt` before drawing, and the count it removes is printed rather than absorbed.

DUPLICATE NAMES ARE THE EXPECTED CASE. `decls.txt` repeats nine names over corpus_v2, so a name is
not a key; `probe_targets` resolves each pinned name to its FIRST occurrence, and this tool draws
over distinct names so the two agree by construction.

Example:
    python tools/measure/target_populations.py --config configs/main150m.toml \\
        --population heldout --n 600 --seed 20260823 \\
        --exclude /data/scmd/data/s17_v1/stageA-names.jsonl \\
        --also-in corpus_v2 \\
        --out /data/scmd/data/ceiling_v1/pop/heldout600.jsonl
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_REPO))

from scmd.common.paths import load_host_config                  # noqa: E402
from scmd.common.rng import python_random                       # noqa: E402
from scmd.common.schemas import SPLITS                          # noqa: E402


def _read_names(path: Path) -> list[str]:
    raw = path.read_text(encoding="utf-8")
    if path.suffix == ".jsonl":
        return [json.loads(ln)["decl"] for ln in raw.splitlines() if ln.strip()]
    parsed = json.loads(raw)
    return list(parsed["targets"] if isinstance(parsed, dict) else parsed)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True, help="names the shard the population resolves in")
    ap.add_argument("--population", required=True, choices=("heldout", "train", "v3only"))
    ap.add_argument("--n", type=int, required=True)
    ap.add_argument("--seed", type=int, required=True, help="recorded in the header and the sha")
    ap.add_argument("--exclude", default="", help="a names file whose entries are removed first")
    ap.add_argument("--also-in", default="",
                    help="shard name; keep only decls that also resolve there (paired comparisons)")
    ap.add_argument("--other-shard", default="corpus_v3",
                    help="`v3only`: the shard supplying the names this one lacks")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    from scmd.data.shard import ShardReader                     # noqa: PLC0415
    from scmd.data.splits import load_assignment, split_indices  # noqa: PLC0415
    from scmd.train.run import RunSpec                          # noqa: PLC0415

    cfg = load_host_config()
    spec = RunSpec.load(Path(args.config))
    root = cfg.shard_root / spec.shard
    decls = ShardReader(root).decls
    assignment = load_assignment(root)

    if args.population == "v3only":
        other = ShardReader(cfg.shard_root / args.other_shard).decls
        pool_names = sorted(set(other) - set(decls))
        source = f"{args.other_shard} \\ {spec.shard}"
    else:
        side = "train" if args.population == "train" else "test"
        if args.population == "train":
            rows = set(split_indices(decls, assignment, side="train", splits=SPLITS))
        else:
            rows = set()
            for s in SPLITS:
                rows |= set(split_indices(decls, assignment, side="test", splits=(s,)))
        pool_names = sorted({decls[r] for r in rows})
        source = f"{spec.shard} · {args.population} ({side}-side, union over {list(SPLITS)})"

    n_pool = len(pool_names)
    n_excluded = n_pool_after_also = 0
    if args.exclude:
        drop = set(_read_names(Path(args.exclude)))
        before = len(pool_names)
        pool_names = [d for d in pool_names if d not in drop]
        n_excluded = before - len(pool_names)
    if args.also_in:
        keep = set(ShardReader(cfg.shard_root / args.also_in).decls)
        before = len(pool_names)
        pool_names = [d for d in pool_names if d in keep]
        n_pool_after_also = before - len(pool_names)

    if len(pool_names) < args.n:
        raise SystemExit(f"population {args.population!r} has {len(pool_names)} eligible names, "
                         f"fewer than the requested {args.n}. Widening needs a smaller --n or a "
                         f"different pool; this tool will not draw with replacement.")

    drawn = sorted(python_random(args.seed).sample(pool_names, args.n))
    sha = hashlib.sha256("\n".join(drawn).encode()).hexdigest()[:16]

    # THE PROVENANCE GOES IN A SIDECAR, NOT IN THE FILE. `sampler_screen.py:463` reads EVERY
    # non-blank line as `json.loads(ln)["decl"]`, so a header line inside the JSONL is a KeyError at
    # load — and a header the reader tolerated would be worse, because it would silently become a
    # 201st target. The `.meta.json` beside it carries the draw's identity instead.
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps({"decl": d}) + "\n" for d in drawn), encoding="utf-8")
    out.with_suffix(".meta.json").write_text(json.dumps({
        "_doc": "target population for --names-from. NOT A GATED MEASUREMENT.",
        "population": args.population, "source": source, "shard": spec.shard,
        "config": args.config, "n": args.n, "seed": args.seed, "population_sha": sha,
        "n_pool": n_pool, "n_excluded_by_exclude": n_excluded,
        "n_dropped_by_also_in": n_pool_after_also, "n_eligible": len(pool_names),
        "exclude": args.exclude, "also_in": args.also_in, "host": cfg.name,
        "names_file": str(out),
    }, indent=1, sort_keys=True) + "\n", encoding="utf-8")

    print(f"{args.population}: pool {n_pool} -> eligible {len(pool_names)} "
          f"(-{n_excluded} excluded, -{n_pool_after_also} not in {args.also_in or '—'}) "
          f"-> drew {args.n} · population_sha {sha} -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
