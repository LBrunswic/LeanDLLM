"""Where does an arm's ever-solved count stop rising, and is the draw stream what it claims to be?

    python tools/measure/passk_saturation.py curve --verdicts <shard.jsonl>... --out <json>
    python tools/measure/passk_saturation.py draw-identity --a <dir> --b <dir> --out <json>

NOT A GATED MEASUREMENT. It reads `verify_pool.py`'s verdict JSONLs and `sampler_screen.py`'s
candidate JSONLs, spawns no REPL and no GPU, writes nothing into `_STAGE_DIR`, and satisfies no
`required_measurement`.

WHY IT IS SEPARATE FROM `score_passk.py`. That tool answers "what is pass@k at the k I ask for",
which is a statement about a FIXED budget. This one answers "does more budget buy anything", which
is a statement about the LIMIT — and the two want different arithmetic from the same shards. Keeping
them apart also keeps the pre-registered artifact honest: `scmd_passk_saturation_prereg.json`
predicts a saturation count, and a scorer that also emitted saturation could have its prediction and
its result computed by the same code path.

`curve` — THE GROWTH CURVE AND CHAO1, AT PREFIXES OF THE SAME RUN
─────────────────────────────────────────────────────────────────
Ever-solved is reported at each prefix of the draw index, so "45 at 128 and 45 at 256" is a
statement the file makes rather than one a reader infers from two runs. Chao1 is reported at each
requested prefix from THAT PREFIX'S OWN singletons and doubletons.

**That last clause is the whole reason this subcommand exists in this shape.** The 2026-08-09
saturation run missed both pre-registered intervals, and the miss was not the estimator's: Chao1
computed on the p256 run's own first 64 draws predicts baseline 45.25 against a measured 45, while
the same estimator computed on the *committed p64 run's* draws predicted 38.67. The two runs
disagree on f1 (5 against 2) and Chao1 squares f1. A saturation prediction is only about the run it
was computed from, so this tool always reports the prefix Chao1 beside the full-sample one.

`draw-identity` — IS DRAW d THE SAME DRAW IN TWO RUNS?
──────────────────────────────────────────────────────
`--per-draw-seed` is documented as making draw d a function of `(seed, d)` rather than of how far
into one stream a process got, and `sampler_screen_resume.json` verified that a run split 4+4 with
`--resume` reproduces one fresh 8-draw run row-for-row. That pre-flight held `--variants` fixed. It
does NOT establish that two runs with DIFFERENT variant lists agree on draw d, and the p64/p256 pair
measures that they do not: 12.3% of baseline candidates and 22.6% of C1's are bitwise identical at
the same `(variant, decl, draw)` under the same seed.

The comparison is on `ids_sha`, the candidate's own token digest, because that is a property of what
the sampler produced. A verdict-flag comparison is reported beside it and is strictly weaker: two
different candidates can both fail.
"""

from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def chao1(s_obs: int, f1: int, f2: int) -> float | None:
    """Classic Chao1. `None` where f2 = 0, which is where the classic form divides by zero."""
    return None if not f2 else s_obs + (f1 * f1) / (2 * f2)


def chao1_bias_corrected(s_obs: int, f1: int, f2: int) -> float:
    """The bias-corrected form, which is defined at f2 = 0 and is the one to quote there."""
    return s_obs + f1 * (f1 - 1) / (2 * (f2 + 1))


def load_verdicts(paths: list[Path]) -> dict[tuple[str, str, int], bool]:
    """`(variant, decl, draw) -> verified`, last write wins, same key as `score_passk.load`."""
    seen: dict[tuple[str, str, int], bool] = {}
    for p in paths:
        for ln in p.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            seen[(str(r.get("variant", "?")), str(r["decl"]), int(r["draw"]))] = \
                bool(r.get("verified", False))
    return seen


def successes_by_prefix(seen: dict[tuple[str, str, int], bool],
                        ) -> dict[str, dict[str, set[int]]]:
    """`variant -> decl -> {draw indices that VERIFIED}`. Everything else is derived from this."""
    out: dict[str, dict[str, set[int]]] = {}
    for (variant, decl, draw), ok in seen.items():
        per = out.setdefault(variant, {})
        per.setdefault(decl, set())
        if ok:
            per[decl].add(draw)
    return out


def _stats_at(succ: dict[str, set[int]], prefix: int | None) -> dict[str, Any]:
    """Ever-solved, the success histogram and Chao1 over draws `< prefix` (all draws if None)."""
    counts = {d: (len(s) if prefix is None else sum(1 for x in s if x < prefix))
              for d, s in succ.items()}
    counts = {d: c for d, c in counts.items() if c}
    hist = collections.Counter(counts.values())
    f1, f2, s_obs = hist.get(1, 0), hist.get(2, 0), len(counts)
    half = (prefix if prefix is not None
            else (max((max(s) for s in succ.values() if s), default=-1) + 1)) / 2
    return {
        "ever_solved": s_obs, "f1": f1, "f2": f2,
        "chao1": None if chao1(s_obs, f1, f2) is None else round(chao1(s_obs, f1, f2), 4),
        "chao1_bias_corrected": round(chao1_bias_corrected(s_obs, f1, f2), 4),
        "n_solved_on_more_than_half_the_draws": sum(1 for c in counts.values() if c > half),
        "success_histogram": {str(k): v for k, v in sorted(hist.items())},
    }


def cmd_curve(args: argparse.Namespace) -> int:
    seen = load_verdicts([Path(p) for p in args.verdicts])
    if not seen:
        raise SystemExit("no verdicts")
    succ = successes_by_prefix(seen)
    n_draws = {v: max(d for (vv, _, d) in seen if vv == v) + 1 for v in succ}
    prefixes = [int(x) for x in args.prefixes.split(",") if x.strip()]
    chao_at = [int(x) for x in args.chao1_at.split(",") if x.strip()]

    out: dict[str, Any] = {
        "_doc": "Saturation of ever-solved over the draw index, with Chao1 from each prefix's own "
                "singletons and doubletons. NOT A GATED MEASUREMENT.",
        "measured_at": args.measured_at, "host": args.host,
        "inputs": [str(p) for p in args.verdicts],
        "estimator": {
            "name": "Chao1 species richness",
            "classic": "S_obs + f1^2 / (2*f2)",
            "bias_corrected": "S_obs + f1*(f1-1) / (2*(f2+1))",
            "quantity": "the asymptotic number of targets this sampler can ever solve",
            "assumption": "draws are independent given the target",
        },
        "variants": {},
    }
    for variant in sorted(succ):
        n = n_draws[variant]
        row: dict[str, Any] = {
            "n_targets": len(succ[variant]),
            "n_draws": n,
            "ever_solved_by_prefix": {str(p): _stats_at(succ[variant], p)["ever_solved"]
                                      for p in prefixes if p <= n},
            "at_prefix": {str(p): _stats_at(succ[variant], p) for p in chao_at if p <= n},
            "at_full": _stats_at(succ[variant], None),
        }
        out["variants"][variant] = row
        curve = " ".join(f"{p}:{c}" for p, c in row["ever_solved_by_prefix"].items())
        print(f"{variant}  n_targets={row['n_targets']} n_draws={n}")
        print(f"  ever-solved  {curve}")
        for p, st in row["at_prefix"].items():
            print(f"  Chao1@{p:>4s}  S_obs={st['ever_solved']:3d} f1={st['f1']:2d} "
                  f"f2={st['f2']:2d} -> {st['chao1']} (bc {st['chao1_bias_corrected']})")
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(out, indent=2, sort_keys=True) + "\n",
                                  encoding="utf-8")
        print(f"-> {args.out}", file=sys.stderr)
    return 0


def _load_ids(path: Path, max_draw: int | None) -> dict[tuple[str, int], str]:
    out: dict[tuple[str, int], str] = {}
    for ln in path.read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        r = json.loads(ln)
        if max_draw is not None and int(r["draw"]) >= max_draw:
            continue
        out[(str(r["decl"]), int(r["draw"]))] = str(r["ids_sha"])
    return out


def cmd_draw_identity(args: argparse.Namespace) -> int:
    a_dir, b_dir = Path(args.a), Path(args.b)
    variants = ([v.strip() for v in args.variants.split(",") if v.strip()] if args.variants
                else sorted({p.stem.split("screen-", 1)[1].split("-", 1)[1]
                             for p in a_dir.glob("screen-*-*.jsonl")}
                            & {p.stem.split("screen-", 1)[1].split("-", 1)[1]
                               for p in b_dir.glob("screen-*-*.jsonl")}))
    out: dict[str, Any] = {
        "_doc": "Does draw d produce the same candidate in two runs under the same seed? "
                "NOT A GATED MEASUREMENT.",
        "measured_at": args.measured_at, "host": args.host,
        "a": str(a_dir), "b": str(b_dir), "max_draw": args.max_draw,
        "compared_on": "ids_sha — the candidate's own token digest, not its verdict",
        "variants": {},
    }
    for v in variants:
        pa = next(a_dir.glob(f"screen-*-{v}.jsonl"), None)
        pb = next(b_dir.glob(f"screen-*-{v}.jsonl"), None)
        if pa is None or pb is None:
            print(f"skip {v}: not present in both", file=sys.stderr)
            continue
        ia, ib = _load_ids(pa, args.max_draw), _load_ids(pb, args.max_draw)
        common = set(ia) & set(ib)
        same = sum(1 for k in common if ia[k] == ib[k])
        row = {"n_common": len(common), "n_identical": same,
               "identical_frac": round(same / len(common), 6) if common else None,
               "a_file": pa.name, "b_file": pb.name}
        out["variants"][v] = row
        print(f"{v}: common={len(common)} identical={same} "
              f"({row['identical_frac']})")
    if args.verdicts_a and args.verdicts_b:
        va = load_verdicts([Path(p) for p in args.verdicts_a])
        vb = load_verdicts([Path(p) for p in args.verdicts_b])
        if args.max_draw is not None:
            va = {k: x for k, x in va.items() if k[2] < args.max_draw}
            vb = {k: x for k, x in vb.items() if k[2] < args.max_draw}
        common = set(va) & set(vb)
        dis = sum(1 for k in common if va[k] != vb[k])
        out["verdict_flags"] = {
            "n_common": len(common), "n_disagree": dis,
            "note": "strictly weaker than the ids_sha comparison: two different candidates can "
                    "both fail, so agreement here does not imply the same draw.",
        }
        print(f"verdict flags: common={len(common)} disagree={dis}")
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(out, indent=2, sort_keys=True) + "\n",
                                  encoding="utf-8")
        print(f"-> {args.out}", file=sys.stderr)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("curve", help="ever-solved growth and Chao1 from verdict shards")
    c.add_argument("--verdicts", required=True, nargs="+")
    c.add_argument("--prefixes", default="1,2,4,8,16,32,64,128,192,256")
    c.add_argument("--chao1-at", default="64,256",
                   help="prefixes at which to recompute Chao1 from that prefix's OWN f1/f2")
    c.add_argument("--out", default="")
    c.add_argument("--measured-at", default="")
    c.add_argument("--host", default="")
    c.set_defaults(fn=cmd_curve)

    d = sub.add_parser("draw-identity", help="do two runs agree on what draw d is?")
    d.add_argument("--a", required=True, help="a directory of screen-<arm>-<variant>.jsonl")
    d.add_argument("--b", required=True)
    d.add_argument("--variants", default="")
    d.add_argument("--max-draw", type=int, default=None,
                   help="compare only draws below this index (the shorter run's length)")
    d.add_argument("--verdicts-a", nargs="*", default=[])
    d.add_argument("--verdicts-b", nargs="*", default=[])
    d.add_argument("--out", default="")
    d.add_argument("--measured-at", default="")
    d.add_argument("--host", default="")
    d.set_defaults(fn=cmd_draw_identity)

    args = ap.parse_args()
    return int(args.fn(args))


if __name__ == "__main__":
    raise SystemExit(main())
