"""What fraction of the corpus fits a geometry, under a given tokenizer — from records, no build.

The question a geometry or tokenizer change actually asks is "how much of the corpus would I keep",
and a shard build is a six-hour way to answer it. This reads `records.jsonl` and tokenises each
block's TARGET and proof once, then reports the fit at every budget on the ladder, per source.

It is the honest half of the v5b filterability claim. A WIDE shard makes every narrower GEOMETRY a
selection (`tools/corpus/v5_filter.py`), but no shard makes a different TOKENIZER a selection —
different tokenizer, different token ids. What this gives instead is the fit curve of the new
tokenizer for the price of one pass, so a rebuild is a decision taken on a number rather than the
way the number is obtained.

Per source, because the four sources of corpus_v5 have completely different shapes: measured at
ms16k on 2026-09-20, `LT = 128` keeps 99.1% of mathlib, 77.6% of FLT's `P2M/Sol` and 26.7% of the
`Theorems` shims, whose statements are the whole theorem the solution proves.
"""
from __future__ import annotations

import argparse
import collections
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

LT_LADDER = (128, 192, 256, 384, 512, 768, 1024)
LY_LADDER = (384, 512, 768, 1024, 1536, 2048)
JOINT = ((128, 384), (256, 512), (384, 1024), (512, 1536))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--records", required=True)
    ap.add_argument("--which", default="ms16k", help="tokenizer artifact key")
    ap.add_argument("--keywords", default="theorem,lemma", help="which blocks count as TARGETs")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    from scmd.data.build import target_text
    from scmd.tok.hf import LeanTokenizer

    tok = LeanTokenizer.from_artifact(args.which)
    kw = {k.strip() for k in args.keywords.split(",") if k.strip()}
    t0 = time.time()
    stat: dict[str, dict] = collections.defaultdict(
        lambda: {"n": 0, "lt": collections.Counter(), "ly": collections.Counter(),
                 "joint": collections.Counter(), "t_tokens": 0, "y_tokens": 0})
    n = 0
    with open(args.records, encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            lib = r.get("library") or "mathlib"
            for d in r["decls"]:
                if not d.get("proof_source") or d.get("keyword") not in kw:
                    continue
                t = len(tok.encode(target_text(d)))
                y = len(tok.encode(d["proof_source"]))
                s = stat[lib]
                s["n"] += 1
                s["t_tokens"] += t
                s["y_tokens"] += y
                for a in LT_LADDER:
                    s["lt"][a] += t <= a
                for b in LY_LADDER:
                    s["ly"][b] += y <= b
                for a, b in JOINT:
                    s["joint"][(a, b)] += t <= a and y <= b
                n += 1
            if args.limit and n >= args.limit:
                break
    out = {"tokenizer": args.which, "records": args.records, "keywords": sorted(kw),
           "elapsed_s": round(time.time() - t0, 1), "n_blocks": n, "per_source": {}}
    for lib, s in sorted(stat.items()):
        out["per_source"][lib] = {
            "n": s["n"], "mean_target_tokens": round(s["t_tokens"] / s["n"], 2),
            "mean_proof_tokens": round(s["y_tokens"] / s["n"], 2),
            "lt": {str(k): round(v / s["n"], 4) for k, v in sorted(s["lt"].items())},
            "ly": {str(k): round(v / s["n"], 4) for k, v in sorted(s["ly"].items())},
            "joint": {f"{a}x{b}": round(v / s["n"], 4) for (a, b), v in sorted(s["joint"].items())}}
    tot = sum(s["n"] for s in stat.values())
    out["all_sources"] = {
        "n": tot,
        "joint": {f"{a}x{b}": round(sum(s["joint"][(a, b)] for s in stat.values()) / tot, 4)
                  for a, b in JOINT}}
    Path(args.out).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(f"{n} block(s) in {out['elapsed_s']}s -> {args.out}")
    for lib, s in out["per_source"].items():
        print(f"  {lib:18} n {s['n']:7}  LT<=128 {s['lt']['128']:.4f}  LT<=384 {s['lt']['384']:.4f}  "
              f"LY<=384 {s['ly']['384']:.4f}  128x384 {s['joint']['128x384']:.4f}  "
              f"384x1024 {s['joint']['384x1024']:.4f}")
    print(f"  {'ALL':18} n {tot:7}  " + "  ".join(f"{k} {v:.4f}" for k, v in out["all_sources"]["joint"].items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
