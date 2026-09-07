#!/usr/bin/env python3
"""Build the BM25 hard-negative cache for a shard that does not have one. CPU only.

    python tools/measure/hard_negatives_build.py --shard corpus_v3
    python tools/measure/hard_negatives_build.py --shard corpus_v3 --limit 2000 --out /tmp/probe.json

NOT A GATED MEASUREMENT. It writes one cache file, spawns no REPL, allocates no GPU, satisfies no
`required_measurement`, and no number it prints may be quoted as an `[m]` figure.

WHY THIS EXISTS RATHER THAN `scmd.data.cli assemble`. That pass computes the same cache, and it is
where the committed corpus_v2 one came from — but it reads `measure_dir("shards", data_root)`, the
DEFAULT shard, with no way to name another. It also runs S8/S8b's uniformity, K-draw and throughput
legs and demands a `--stage`, so using it here would judge corpus_v3 by corpus_v2's pre-registered
thresholds and produce a `measurements.json` that looks like a gate claim and is not one. Every
computation below is imported from that module, so the two cannot drift: `premise_universe`,
`premise_rest`, `_target_texts` and `_hard_lists` are the same functions, called with the same
`(k1, b) = (20.0, 1.0)` and the same `basis = target_text_v2` key.

WHAT IT IS FOR, MEASURED 2026-09-07 ON node1. The one cache that exists
(`assemble_v1/hard_negatives.json`, 395 MB, 192,827 lists) was built against corpus_v2, and
`load_hard_negatives` reads it for whatever shard is training. Against corpus_v2 that is exact:
100.0000% of its 192,836 targets have a list. Against corpus_v3 it is not:

    targets with a hard list      192,813 of 257,349   (74.92%)
    targets with NONE              64,536              (25.08%)
    cache name pool               100,068 names, against corpus_v3's 158,326-premise universe

`draw` finds `retrieval_hard` unable to supply on those 64,536 rows and redistributes its
pre-registered 0.65 share hardest-first over `sibling` and `random` — working exactly as designed,
and silently. So a corpus_v3 arm read against a corpus_v2 control differs by corpus AND by
distractor mixture on a quarter of its rows, and the two are not separable after the fact. That is
not a disclosure problem, it is an uninterpretable contrast.

`drop_undrawable_hard` (`scmd/train/run.py`) is the other half of the same story and is NOT a
substitute for this: it removes the 2,911 cached names that corpus_v3 no longer has as premises —
0.0236%, well inside its 1% bound — which makes a v3 run possible and records the loss. It cannot
add lists for targets corpus_v2 never had.

COST, and it is the reason this is worth doing rather than disclosing: `_hard_lists` is ~30 ms per
target over corpus_v2's 100,853-premise index, so corpus_v3's 257,349 targets over a 1.57x larger
index projects to ~3.4 h of ONE core. node1's trainer is pinned to CPUs 0-3 and the box has 24, so
this runs beside a training arm at `nice` without touching it.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shard", required=True, help="shard directory name under $data_root/shards")
    ap.add_argument("--host", default="")
    ap.add_argument("--records", default="", help="explicit records.jsonl; else resolved by sha")
    ap.add_argument("--deps", default="", help="explicit deps.jsonl; else resolved by sha")
    ap.add_argument("--which", default="ms16k", help="tokenizer artifact — unused by BM25, kept so "
                                                     "the resolved inputs match `assemble`'s")
    ap.add_argument("--hard-k", type=int, default=0, help="0 = K_MAX, which is what the curriculum "
                                                          "endpoint needs (see `cmd_assemble`)")
    ap.add_argument("--limit", type=int, default=0, help="first N targets only — for a cheap probe; "
                                                         "0 = every target")
    ap.add_argument("--out", default="", help="explicit output path; else the shard-scoped default")
    a = ap.parse_args()

    from scmd.common.schemas import K_MAX
    from scmd.data.cli import _corpus_inputs, _hard_lists, _target_texts, premise_universe
    from scmd.data.inputs import hard_negatives_path
    from scmd.data.premise import SOURCE, premise_rest
    from scmd.data.shard import ShardReader
    from scmd.tok.corpus import load_deps

    k = a.hard_k or K_MAX
    cfg, records, deps_path = _corpus_inputs(
        argparse.Namespace(host=a.host, records=a.records, deps=a.deps, shard=a.shard))
    shard_dir = Path(cfg.data_root) / "shards" / a.shard
    reader = ShardReader(shard_dir, check_geometry=False)

    t0 = time.time()
    types, _cited = premise_universe(records, deps_path)
    # The slot's REST, exactly as `cmd_assemble` builds it: the leading name is randomised per
    # example since S8b, so what a lookup holds per premise is everything after it, and the BM25
    # query reads the whole slot.
    rests = {n: premise_rest(n, pp, style=SOURCE, stmt_source=src) for n, (pp, src) in types.items()}
    premise_text = {n: n + r for n, r in rests.items()}
    print(f"universe {len(premise_text):,} premises, {len(reader.decls):,} targets "
          f"({time.time() - t0:.0f}s)", file=sys.stderr, flush=True)

    deps_by_decl = load_deps(deps_path)
    n = min(a.limit, len(reader)) if a.limit else len(reader)
    examples = [{"decl": reader.decls[i],
                 "deps": list(deps_by_decl.get(reader.decls[i], ()))} for i in range(n)]
    query_text = _target_texts(records, {ex["decl"] for ex in examples})
    print(f"targets with a statement to query by: {len(query_text):,} of {len(examples):,}",
          file=sys.stderr, flush=True)

    out = Path(a.out) if a.out else hard_negatives_path(cfg.data_root, shard=a.shard)
    # `cache=None`: `_hard_lists` would otherwise READ an existing file at this path and, if its key
    # matched, return it — which for a partial `--limit` probe would silently reuse a full build,
    # and for a rebuild would defeat the point. The write is done here instead, in the same format.
    t1 = time.time()
    lists = _hard_lists(premise_text, examples, k=k, query_text=query_text, cache=None)
    wall = time.time() - t1

    key = {"k": k, "n_docs": len(premise_text), "k1": 20.0, "b": 1.0, "basis": "target_text_v2"}
    empty = sum(1 for v in lists.values() if not v)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"key": key, "lists": lists}), encoding="utf-8")
    print(f"\nwrote {out}  ({out.stat().st_size / 1e6:.0f} MB)")
    print(f"  shard          {a.shard}  (corpus_id {reader.manifest.corpus_id[:16]})")
    print(f"  lists          {len(lists):,} of {len(reader.decls):,} targets")
    print(f"  empty lists    {empty:,}  (a target with no rendered statement cannot be queried)")
    print(f"  k              {k}   universe {len(premise_text):,}")
    print(f"  wall           {wall:.0f}s scoring, {time.time() - t0:.0f}s total")
    if a.limit:
        print(f"  PARTIAL: --limit {a.limit} — this file covers a PREFIX of the shard's targets and "
              "`_hard_lists`'s own cache check refuses a cache that misses any example, so it will "
              "be rebuilt rather than silently reused.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
