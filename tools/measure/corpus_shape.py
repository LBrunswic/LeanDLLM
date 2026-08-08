"""CORPUS SHAPE: the length distributions the build counts drops from but never reports.

    python tools/measure/corpus_shape.py                      # corpus_v2, ~seconds
    python tools/measure/corpus_shape.py --shard corpus_v1 --out /tmp/v1.json

NOT A GATED MEASUREMENT. CPU only, no GPU, no REPL, no Lean — it reads the shard's OFFSET arrays,
which is why it costs seconds over 192,836 examples rather than minutes.

WHY IT EXISTS. `BuildStats` counts what a budget REJECTED — `n_over_ly`, `n_over_lt`,
`premise_truncated` — and nothing anywhere reports the distribution those budgets were chosen
against. So `Ly = 384` has been the decoder's sequence length for the whole project and no committed
artifact says what fraction of it is live. It is **6.7%**: the median proof is 11 tokens.

That is not a curiosity. Every §5.4 throughput figure, R6's length-driven instability, R8, and the
packing win `references/gpu/notes/optimizations.md` prices at 1.866x are all functions of this
number, and it was only ever available as "0.69% of proofs exceed 384" — a statement about the tail
that says nothing about the body.

THE LADDER IS THE POINT. `--ladder` prices each candidate `Ly` by what it would truncate, so the
budget can be re-decided against a distribution instead of against a tail bound. It is reported and
DECIDES NOTHING: `Ly` is a schema field, moving it changes `corpus_id`, and that is a post-R4
decision by the same rule as every other corpus change.

A NOTE ON READING RAGGED OFFSETS. Per-row counts come from a cumulative sum differenced at the
offsets, NOT from `np.add.reduceat`, which mishandles empty groups — and 31.5% of this corpus's rows
are empty in `premise_len`. The first draft of this pass used `reduceat` and reported 13,717 rows
with a truncated slot against the true 11,308; the cumsum agrees with the figure `reports/gaps/
S17.json` already carried, which is what caught it.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

#: Percentiles reported for every length. `p99.9` is included because a budget is usually chosen
#: against a tail bound, and the whole point here is to show the body beside the tail.
PCTS: tuple[float, ...] = (50.0, 75.0, 90.0, 95.0, 99.0, 99.9)

#: Candidate decoder budgets to price. `384` is what ships.
LY_LADDER: tuple[int, ...] = (96, 128, 160, 192, 224, 256, 320, 384)


def _dist(a: Any, *, cap: int | None = None) -> dict[str, Any]:
    import numpy as np

    a = np.asarray(a, dtype=np.int64)
    q = np.percentile(a, list(PCTS))
    out = {
        "n": int(a.size),
        "mean": float(a.mean()),
        "min": int(a.min()) if a.size else 0,
        "max": int(a.max()) if a.size else 0,
        **{f"p{p:g}": float(v) for p, v in zip(PCTS, q)},
    }
    if cap:
        out["cap"] = int(cap)
        out["frac_at_cap"] = float((a >= cap).mean())
        out["n_at_cap"] = int((a >= cap).sum())
        out["live_frac_of_cap"] = float(a.mean() / cap)
    return out


def _per_row(flags: Any, offsets: Any) -> Any:
    """Per-row counts over a ragged array, safe on EMPTY rows. See the module docstring."""
    import numpy as np

    cs = np.concatenate([[0], np.cumsum(np.asarray(flags, dtype=np.int64))])
    return cs[offsets[1:]] - cs[offsets[:-1]]


def main() -> int:
    import numpy as np

    from scmd.common.paths import load_host_config
    from scmd.data.shard import ShardReader

    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shard", default="corpus_v2")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    t0 = time.time()
    cfg = load_host_config()
    r = ShardReader(cfg.shard_root / args.shard)
    g = r.manifest.geometry
    rest_cap = g.lp - g.name_lp

    proof = np.diff(r._o["proof"])                          # noqa: SLF001 — offsets are the API here
    target = np.diff(r._o["target"])                        # noqa: SLF001
    off_pl = r._o["premise_len"]                            # noqa: SLF001
    slots = np.diff(off_pl)
    plen = np.asarray(r._a["premise_len"], dtype=np.int64)  # noqa: SLF001

    trunc_rows = _per_row(plen >= rest_cap, off_pl)
    doc: dict[str, Any] = {
        "shard": args.shard,
        "corpus_id": r.manifest.corpus_id,
        "n_examples": len(r),
        "geometry": {"lt": g.lt, "ly": g.ly, "lp": g.lp, "name_lp": g.name_lp,
                     "k_max": g.k_max, "d_max": g.d_max, "vocab_size": g.vocab_size},
        "proof": _dist(proof, cap=g.ly),
        "target": _dist(target, cap=g.lt),
        "n_gold_slots": _dist(slots),
        "premise_rest": _dist(plen, cap=rest_cap),
        "strata": {
            "zero_gold_rows": int((slots == 0).sum()),
            "zero_gold_frac": float((slots == 0).mean()),
            "has_gold_rows": int((slots > 0).sum()),
            "total_gold_slots": int(plen.size),
        },
        "truncation": {
            "slots_at_lp_cap": int((plen >= rest_cap).sum()),
            "rows_with_a_truncated_slot": int((trunc_rows > 0).sum()),
            "frac_of_has_gold_rows": float((trunc_rows > 0).sum() / max(1, (slots > 0).sum())),
            "note": "the builder's own `shard.premise_truncated` counts SLOTS and is a different "
                    "quantity from the row count; both are reported so neither is mistaken for the "
                    "other",
        },
        "ly_ladder": [
            {"ly": L, "frac_truncated": float((proof > L).mean()),
             "n_truncated": int((proof > L).sum()),
             "rel_cost_vs_shipped": round(L / g.ly, 4)}
            for L in LY_LADDER],
        "rule": "lengths from the shard's ragged OFFSET arrays; per-row counts from a differenced "
                "cumulative sum, never np.add.reduceat (which mishandles the 31.5% empty rows)",
        "host": cfg.name,
        "wall_s": round(time.time() - t0, 2),
    }

    dest = Path(args.out) if args.out else (
        Path(cfg.data_root) / "data" / "corpus_shape" / f"{args.shard}.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    p = doc["proof"]
    print(f"{args.shard}: {doc['n_examples']:,} examples, corpus_id {doc['corpus_id']}",
          file=sys.stderr)
    print(f"  PROOF   mean {p['mean']:.2f} of Ly={g.ly} -> {100 * p['live_frac_of_cap']:.1f}% LIVE, "
          f"{100 * (1 - p['live_frac_of_cap']):.1f}% pad · p50 {p['p50']:.0f} p90 {p['p90']:.0f} "
          f"p99 {p['p99']:.0f} max {p['max']}", file=sys.stderr)
    t = doc["target"]
    print(f"  TARGET  mean {t['mean']:.2f} of Lt={g.lt} -> {100 * t['live_frac_of_cap']:.1f}% live",
          file=sys.stderr)
    s = doc["strata"]
    print(f"  STRATA  zero-gold {s['zero_gold_rows']:,} ({100 * s['zero_gold_frac']:.2f}%) · "
          f"{s['total_gold_slots']:,} gold slots over {s['has_gold_rows']:,} rows", file=sys.stderr)
    print("  Ly LADDER  " + " · ".join(
        f"{d['ly']}:{100 * d['frac_truncated']:.2f}%" for d in doc["ly_ladder"]), file=sys.stderr)
    print(f"wrote {dest} in {doc['wall_s']}s", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
