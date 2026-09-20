"""Per-row geometry metrics for a shard — the sidecar that makes a corpus filterable.

Every quantity a geometry decision turns on is already implied by the shard's ragged offsets, and
reading them costs one pass over five small `.off` files rather than a pass over the 300 MB of
token arrays. This writes them once, as a columnar `metrics.u16` + a `metrics.json` schema, so any
consumer — a filter, a tokenizer experiment, an architecture screen — can select rows by predicate
without touching the corpus itself or rebuilding it.

Columns, one `uint16` each, in `decls.txt` order:

  target_len        tokens in the TARGET statement (the `lt` budget)
  proof_len         tokens in the proof (the `ly` budget)
  n_premises        BASE slots the row carries (the `k_max` budget)
  max_premise_len   longest slot REST, in tokens (the `lp - name_lp` budget)
  sum_premise_len   every slot REST summed — what packing would cost
  n_spans           tactic spans, 0 when the row carries none

`max_premise_len` is the length AFTER the build's own prefix truncation, which is the honest
figure: it answers "would a narrower `lp` have truncated this row" (`max_premise_len > lp -
name_lp`) and never claims to know how long a premise the build already cut used to be. A row
built at a WIDE `lp` carries untruncated lengths, which is exactly why the wide build is the one
to measure from.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

COLUMNS = ("target_len", "proof_len", "n_premises", "max_premise_len", "sum_premise_len", "n_spans")
U16_MAX = 65535


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shard", required=True, help="shard directory (holds manifest.json and the arrays)")
    ap.add_argument("--out", default="", help="default: <shard>/metrics.u16 + metrics.json")
    args = ap.parse_args()

    import numpy as np

    from scmd.data.shard import ShardReader

    t0 = time.time()
    shard = Path(args.shard)
    # `check_geometry=False` ON PURPOSE, and it is safe for exactly this reader: every slice here
    # is OFFSET-driven (`.off` files), so nothing in this tool reads the checkout's LP/LT/LY. The
    # guard exists for a consumer that ASSEMBLES at the constants — S6 moved `Lp` 32 -> 64 and a
    # reader took 32 tokens of a 64-token slot — and that consumer is the training path, which
    # constructs its own reader and still gets the refusal. A wide shard has to be measurable by
    # the checkout that built it or the v5b release cannot exist.
    r = ShardReader(shard, check_geometry=False)
    n = len(r)
    off = {k: np.asarray(r._o[k], dtype=np.int64) for k in ("target", "proof", "premise", "premise_len")}
    cols = {c: np.zeros(n, dtype=np.uint16) for c in COLUMNS}
    cols["target_len"][:] = np.minimum(np.diff(off["target"]), U16_MAX)
    cols["proof_len"][:] = np.minimum(np.diff(off["proof"]), U16_MAX)
    cols["n_premises"][:] = np.minimum(np.diff(off["premise_len"]), U16_MAX)
    cols["sum_premise_len"][:] = np.minimum(np.diff(off["premise"]), U16_MAX)
    lens = np.asarray(r._a["premise_len"], dtype=np.int64)
    starts, ends = off["premise_len"][:-1], off["premise_len"][1:]
    # np.maximum.reduceat skips empty groups, so the rows with no premise are filled explicitly
    nonempty = ends > starts
    if nonempty.any():
        red = np.maximum.reduceat(lens, starts[nonempty])
        cols["max_premise_len"][nonempty] = np.minimum(red, U16_MAX)
    if r.has_spans:
        so = np.asarray(r._o["spans"], dtype=np.int64)
        cols["n_spans"][:] = np.minimum(np.diff(so) // 2, U16_MAX)

    out = Path(args.out) if args.out else shard / "metrics.u16"
    np.stack([cols[c] for c in COLUMNS], axis=1).astype("<u2").tofile(out)
    man = json.loads((shard / "manifest.json").read_text(encoding="utf-8"))
    meta = {"schema": "shard-metrics-v1", "columns": list(COLUMNS), "dtype": "<u2", "n_rows": n,
            "order": "decls.txt", "corpus_id": man.get("corpus_id"),
            "geometry": man.get("geometry"), "shard": str(shard),
            "truncated_at": {"premise_rest": (man.get("geometry") or {}).get("lp", 0)
                             - (man.get("geometry") or {}).get("name_lp", 0)},
            "elapsed_s": round(time.time() - t0, 1)}
    (out.with_suffix(".json")).write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    pct = {c: [int(np.percentile(cols[c], q)) for q in (50, 90, 99, 100)] for c in COLUMNS}
    print(f"{n} rows -> {out} ({out.stat().st_size / 1e6:.1f} MB), {meta['elapsed_s']}s")
    for c in COLUMNS:
        print(f"  {c:18} p50 {pct[c][0]:6} p90 {pct[c][1]:6} p99 {pct[c][2]:6} max {pct[c][3]:6}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
