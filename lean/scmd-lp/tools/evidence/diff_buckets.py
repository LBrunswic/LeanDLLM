"""Differential harness for `Scmd.Assembly.EpochBucketsSerialClaim` (#9).

Builds the gen-1 training source exactly as `run.py` does (`RunSpec.load(configs/pilot40m-v6.toml)`,
`V5eSource.from_host`), then drives a REAL `IndexStream` over its train universe with
`bucket_of = EpochBuckets(source.final_k, workers=W)` — the forked pool and the one-epoch-ahead prefetch,
`scmd/train/run.py:2995-2998`, `scmd/train/loop.py:663-690` — for epochs `0 .. E-1`, recording every
`many(epoch, rows)` call and what it returned. Independently, in the parent process and serially, it
computes `final_k(epoch, row)` for every row of the universe (the in-process function the pool must agree
with). A second IndexStream keyed by the plain serial function gives the serial epoch order and digest.

Writes (under `--out`):
  pooled.tsv   one line per `many` call: epoch TAB rows TAB keys   (comma-separated)
  serial.tsv   one line per epoch:       epoch TAB rows TAB keys   (the serial final_k, universe order)
  digests.tsv  epoch TAB pooled-stream sampler_index_sha256 TAB serial-stream sampler_index_sha256
  meta.json    seed, workers, epochs, timings, whether each `many` hit the prefetch

Run (node1, ~7 min of serial assembly per epoch at nice 10, plus the pool):

    PYTHONNOUSERSITE=1 PYTHONPATH=/home/maxbrain/LeanDLLM-lp2 ~/miniconda3/envs/scmd/bin/python \
        tools/evidence/diff_buckets.py --epochs 2 --workers 4 --out /data/scmd/scratch/lp2-evidence/buckets
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

REPO = Path(os.environ.get("SCMD_REPO", "/home/maxbrain/LeanDLLM-lp2"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(REPO / "configs/pilot40m-v6.toml"))
    ap.add_argument("--set", action="append", default=[])
    ap.add_argument("--epochs", type=int, default=2)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0, help="first N universe rows only (0: all)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    from scmd.common.paths import load_host_config
    from scmd.train.buckets import EpochBuckets
    from scmd.train.loop import IndexStream
    from scmd.train.run import RunSpec
    from scmd.train.v5e import V5eSource

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    spec = RunSpec.load(Path(a.config), list(a.set))
    src = V5eSource.from_host(load_host_config(), spec, device="cpu")
    univ = list(src.universe) if src.universe is not None else list(range(src.n_examples))
    if a.limit:
        univ = univ[: a.limit]
    t_build = time.time() - t0

    calls: list[tuple[int, list[int], list[int], bool]] = []

    class Recording(EpochBuckets):
        def many(self, epoch, rows):                 # noqa: D401 - the recorded wrapper
            hit = int(epoch) in self._pending
            ks = super().many(epoch, rows)
            calls.append((int(epoch), [int(r) for r in rows], [int(k) for k in ks], hit))
            return ks

    eb = Recording(src.final_k, workers=a.workers)
    t1 = time.time()
    stream = IndexStream(len(univ), run_seed=spec.seed, epoch=0, universe=univ,
                         bucket_of=eb, micro_batch=spec.micro_batch)
    digests = {0: stream._sha}
    for e in range(1, a.epochs):
        stream.set_epoch(e)
        digests[e] = stream._sha
    t_pool = time.time() - t1
    eb.close()

    t2 = time.time()
    serial: dict[int, list[int]] = {}
    for e in range(a.epochs):
        serial[e] = [int(src.final_k(e, r)) for r in univ]
    t_serial = time.time() - t2

    t3 = time.time()
    sdig: dict[int, str] = {}
    table = {e: dict(zip(univ, serial[e])) for e in serial}
    s_stream = IndexStream(len(univ), run_seed=spec.seed, epoch=0, universe=univ,
                           bucket_of=lambda e, r: table[int(e)][int(r)], micro_batch=spec.micro_batch)
    sdig[0] = s_stream._sha
    for e in range(1, a.epochs):
        s_stream.set_epoch(e)
        sdig[e] = s_stream._sha
    t_sdig = time.time() - t3

    def csv(xs):
        return ",".join(str(int(x)) for x in xs)

    with open(out / "pooled.tsv", "w") as fh:
        fh.write(f"# diff_buckets pooled: EpochBuckets(final_k, workers={a.workers}).many calls, in order\n")
        for e, rows, ks, _ in calls:
            fh.write(f"{e}\t{csv(rows)}\t{csv(ks)}\n")
    with open(out / "serial.tsv", "w") as fh:
        fh.write("# diff_buckets serial: final_k(epoch, row) in-process, universe order\n")
        for e in range(a.epochs):
            fh.write(f"{e}\t{csv(univ)}\t{csv(serial[e])}\n")
    with open(out / "digests.tsv", "w") as fh:
        fh.write("# epoch, pooled-stream sampler_index_sha256, serial-stream sampler_index_sha256\n")
        for e in range(a.epochs):
            fh.write(f"{e}\t{digests[e]}\t{sdig[e]}\n")
    n_mismatch = sum(1 for e, rows, ks, _ in calls for r, k in zip(rows, ks) if table[e][r] != k)
    meta = {"config": a.config, "set": a.set, "seed": int(spec.seed), "micro_batch": int(spec.micro_batch),
            "workers": a.workers, "epochs": a.epochs, "universe_rows": len(univ),
            "calls": [{"epoch": e, "rows": len(rows), "prefetch_hit": hit} for e, rows, _, hit in calls],
            "n_parallel_epochs": eb.n_parallel_epochs, "n_prefetched_hits": eb.n_prefetched_hits,
            "python_mismatches": n_mismatch,
            "digests_equal": all(digests[e] == sdig[e] for e in digests),
            "seconds": {"build": t_build, "pooled_stream": t_pool, "serial_keys": t_serial,
                        "serial_stream": t_sdig}}
    (out / "meta.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta))
    return 0


if __name__ == "__main__":
    sys.exit(main())
