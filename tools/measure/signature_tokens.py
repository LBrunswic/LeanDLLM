"""SIGNATURE TOKENS — what a tokenised signature costs, against the pad it would sit in.

    python tools/measure/signature_tokens.py
    python tools/measure/signature_tokens.py --limit 20000        # a shakeout
    python tools/measure/signature_tokens.py --out /tmp/sigtok.json

NOT A GATED MEASUREMENT. It reads `tools/measure/signature_keys.py`'s artifact, S2's `records.jsonl`
and S3's `deps.jsonl`, and it writes no report row. No Lean and no GPU — the tokenizer is
`scmd.tok.pure`, which is stdlib-only and is what node1 has.

WHY IT EXISTS
-------------
"How many tokens would a signature add to a premise?" is the wrong question on its own, because the
slot it would go into is mostly empty already. A premise slot's REST is capped at
`Lp - NAME_LP = 72` and averages 23.39 tokens (`tests/unit/test_measure_corpus_shape.py`), so ~48.6
positions per slot are `<pad>`. And the cross-attention mask's measured sparsity is 0.0000
(`references/gpu/notes/packing.md` — 20-60 real tokens per 80-position slot means no 128-wide key
block is ever empty), so every position is computed whatever `premise_len` says.

**A signature that fits in existing pad therefore costs zero marginal FLOPs.** The question this
pass answers is which encodings fit, for what fraction of premises — so the number it reports is a
FIT FRACTION, not a mean.

The competing use of that same pad is shrinking the slot, which
`references/gpu/notes/packing.md` prices at a measured 1.866x ceiling. The two are alternatives, and
`tools/measure/slot_buckets.py` is the other side of the trade.

THE ENCODINGS
-------------
Built from the `Key` constructors, never from the toolchain's `keysAsPattern`: that rendering
reconstructs each head through `mkConstWithLevelParams` and so prints universe parameters the key
sequence does not carry (`E-discr-tree-key-drops-universes-but-the-rendering-shows-them`), making it
both longer and unfaithful.

  * `full`         — the whole compact conclusion path
  * `depth{8,16,24,32}` — its first N keys. A discrimination tree matches by descending from the
    root, so the first N keys ARE its top N levels; a depth-limited prefix is what the data
    structure itself uses at every internal node, not a lossy shortcut invented here.
  * `head_sockets` — the conclusion's head symbol plus one character per binder kind. The cheapest
    thing that still says "what this block produces, and what shape its sockets are".

Every figure is reported twice: unweighted over distinct premises, and CITATION-WEIGHTED, because a
slot is filled by a premise in proportion to how often it is cited and the two differ (S6 measured
the same split for `Lp` itself — 0.899 distinct against 0.941 weighted at `Lp = 64`).
"""
from __future__ import annotations

import argparse
import json
import socket
import sys
import time
from argparse import RawDescriptionHelpFormatter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

#: corpus_v2 ships `premise_style: "source"` in its manifest `extra`. Pricing the signature against
#: a rendering the corpus does not use would compare it to the wrong free space.
STYLE = "source"

DEPTHS = (8, 16, 24, 32)


def dist(vals: list[int], weights: list[int] | None = None) -> dict:
    if not vals:
        return {}
    s = sorted(vals)
    n = len(s)

    def p(q: int) -> int:
        return s[min(n - 1, (n * q) // 100)]

    out = {"n": n, "mean": round(sum(s) / n, 3), "p50": p(50), "p75": p(75), "p90": p(90),
           "p95": p(95), "p99": p(99), "max": s[-1]}
    if weights is not None:
        tw = sum(weights)
        if tw:
            out["weighted_mean"] = round(sum(v * w for v, w in zip(vals, weights)) / tw, 3)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=RawDescriptionHelpFormatter)
    ap.add_argument("--keys", default="", help="signature_keys.py's keys.jsonl")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--tokenizer", default="ms16k")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    from scmd.common.paths import load_host_config
    from scmd.common.schemas import LP, NAME_LP
    from scmd.data.cli import premise_universe
    from scmd.data.premise import premise_rest
    from scmd.lean.corpus import DEPS_DIR, EXTRACT_DIR
    from scmd.tok.align import encode_continuation
    from scmd.tok.pure import PureTokenizer

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from signature_keys import split_keys  # noqa: E402 — sibling script, same directory

    cfg = load_host_config()
    keys_path = Path(args.keys) if args.keys else (
        Path(cfg.data_root) / "data" / "signature_keys" / "keys.jsonl")
    if not keys_path.exists():
        print(f"no signature keys at {keys_path} — run tools/measure/signature_keys.py first",
              file=sys.stderr)
        return 2

    rest_cap = LP - NAME_LP
    t0 = time.time()

    sig = {}
    with keys_path.open(encoding="utf-8") as fh:
        for line in fh:
            row = json.loads(line)
            sig[row["name"]] = row
    print(f"{len(sig)} signatures from {keys_path}", file=sys.stderr)

    universe, counts = premise_universe(Path(cfg.corpus_root) / EXTRACT_DIR / "records.jsonl",
                                        Path(cfg.corpus_root) / DEPS_DIR / "deps.jsonl")
    print(f"{len(universe)} typed premises, {len(counts)} cited", file=sys.stderr)

    tk = PureTokenizer.from_artifact(args.tokenizer)

    names = sorted(set(sig) & set(universe))
    if args.limit:
        names = names[: args.limit]

    def encode(row: dict, kind: str) -> str:
        atoms = split_keys(row["keys"])
        if kind == "full":
            return "".join(atoms)
        if kind == "head_sockets":
            return f"{row['head']}|{row['binder_kinds']}"
        return "".join(atoms[: int(kind.removeprefix("depth"))])

    kinds = ["full", *[f"depth{d}" for d in DEPTHS], "head_sockets"]
    costs: dict[str, list[int]] = {k: [] for k in kinds}
    rest_lens: list[int] = []
    weights: list[int] = []

    for i, name in enumerate(names):
        row = sig[name]
        pp_type, stmt = universe[name]
        rest = premise_rest(name, pp_type, style=STYLE, stmt_source=stmt)
        rest_lens.append(len(encode_continuation(tk, rest)))
        weights.append(counts.get(name, 0))
        for k in kinds:
            costs[k].append(len(encode_continuation(tk, encode(row, k))))
        if i and i % 10000 == 0:
            print(f"  {i}/{len(names)}  {time.time() - t0:.0f}s", file=sys.stderr)

    free = [max(0, rest_cap - r) for r in rest_lens]
    tw = sum(weights) or 1

    encodings = {}
    for k in kinds:
        c = costs[k]
        fits = [1 if cc <= f else 0 for cc, f in zip(c, free)]
        encodings[k] = {
            "tokens": dist(c, weights),
            # THE HEADLINE. Not "does it fit in Lp" but "does it fit in the pad already there",
            # which is the only version of the question with a FLOP consequence.
            "fits_in_existing_pad_frac": round(sum(fits) / len(fits), 6),
            "fits_in_existing_pad_frac_citation_weighted": round(
                sum(f * w for f, w in zip(fits, weights)) / tw, 6),
            # If it does not fit, the slot has to grow. This is what it would cost.
            "mean_overflow_tokens": round(
                sum(max(0, cc - f) for cc, f in zip(c, free)) / len(c), 3),
        }

    doc = {
        "population": {
            "signatures": len(sig),
            "typed_premises": len(universe),
            "joined": len(names),
            "note": ("the join is signature-keys INTERSECT typed-premise-universe. The cited "
                     "universe is larger than the typed one (110,181 vs 100,853, GAP-M2-001): "
                     "9,328 cited names are environment constants S2 never produced a record for, "
                     "so they have a key path here and no SOURCE rendering to price it against."),
        },
        "geometry": {"lp": LP, "name_lp": NAME_LP, "rest_cap": rest_cap,
                     "tokenizer": args.tokenizer, "style": STYLE},
        "premise_rest_tokens": dist(rest_lens, weights),
        "free_positions_per_slot": dist(free, weights),
        "encodings": encodings,
        "rule": ("`fits_in_existing_pad_frac` is the fraction of premises whose signature is no "
                 f"longer than {rest_cap} minus its own rendered rest — i.e. the fraction for which "
                 "adding the signature changes no shape and therefore costs no FLOPs, because the "
                 "cross-attention mask is measured dense (sparsity 0.0000) and the (B*K, Lp) "
                 "reshape computes every position regardless of premise_len."),
        "host": socket.gethostname(),
        "wall_s": round(time.time() - t0, 1),
    }

    out = Path(args.out) if args.out else (
        Path(cfg.data_root) / "data" / "signature_keys" / "tokens.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    print(f"\nwrote {out}", file=sys.stderr)
    print(f"  rest tokens: mean {doc['premise_rest_tokens']['mean']}, "
          f"free positions mean {doc['free_positions_per_slot']['mean']}", file=sys.stderr)
    for k in kinds:
        e = encodings[k]
        print(f"  {k:14s} mean {e['tokens']['mean']:7.2f} tok   "
              f"fits free {e['fits_in_existing_pad_frac']:.4f} "
              f"(weighted {e['fits_in_existing_pad_frac_citation_weighted']:.4f})", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
