"""MISSING GOLD: gold proofs that cite a premise their own `BASE` does not contain.

    python tools/measure/missing_gold.py --n 5000          # a sample, ~minutes
    python tools/measure/missing_gold.py --all             # every corpus row
    python tools/measure/missing_gold.py --eval-draw       # [S16]'s 200 probe targets, recorded

NOT A GATED MEASUREMENT. CPU only — no GPU, no REPL — so it runs beside a multi-day training run.

WHY IT EXISTS. `[S16]`'s gold control fed the GOLD PROOF through the pass@1 probe, whose only
correct answer is 1.0, and read **366/400**. Thirteen of the seventeen failing targets failed with
`admissible = False`: the human proof cites a name that is not in the `BASE` this project extracted
for it. Three of those had Lean HAPPY — `correct_but_inadmissible` — so the proof is right and the
premise set is not sufficient for it.

**That was recorded as prose and a count, which is not enough to act on and not enough to attribute.**
A count over 200 targets cannot distinguish a property of the CORPUS from an artifact of one draw,
and the difference decides whether §3's sufficiency guarantee holds. This pass records the names.

THE RULE IS THE VERIFIER'S, NOT A SECOND ONE. `scmd.lean.verify.admissibility` is called directly —
stage 1, "allowed to be wrong only by being too permissive", which makes every row it reports a
LOWER bound on the missing gold rather than an estimate. Its own docstring records three leaks that
were fixed by making stage 1 defer rather than reject (`dot_on_term`, the `pow_mem` ambiguity, the
tactic-head atom), so what survives it is what the shipped verifier would actually refuse.

`BASE` here is the GOLD DEP SET, not the shard's K slots. A distractor that happens to cover a
missing premise makes a particular draw admissible; it does not make the dep set sufficient, and
sufficiency is the property §3 claims and C1 rests on.

WHAT THE TWO OUTPUTS ARE FOR. `--eval-draw` writes the 200 probe targets with their missing names,
which is the defect ITSELF on the record. The corpus scan writes the rate, stratified by `|gold|`,
which is what says whether it is the corpus or the draw.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

_UNIVERSE: Any = None


def _load_universe(cfg: Any) -> Any:
    """`NameUniverse` from this host's dumped environment table, once per process."""
    global _UNIVERSE                                        # noqa: PLW0603 — one per worker
    if _UNIVERSE is None:
        from scmd.lean.ambient import NameUniverse

        table = Path(cfg.data_root) / "lean" / "env_names_v1.tsv"
        if not table.is_file():
            raise SystemExit(f"no {table}. Run the corpus pass on this host, or `make lean-probes`.")
        _UNIVERSE = NameUniverse.load(table)
    return _UNIVERSE


def scan_one(row: dict[str, Any], deps: list[str], universe: Any) -> dict[str, Any] | None:
    """One declaration through the shipped stage-1 rule. `None` when it is admissible."""
    from scmd.lean.verify import Target, admissibility

    target = Target(full_name=row["full_name"], source_name=row["source_name"],
                    module=row["module"], stmt_source=row["stmt_source"], header="",
                    prefix_source=row.get("prefix_source") or "",
                    opens=tuple(row.get("opens") or ()))
    ok, outside = admissibility(row.get("proof_source") or "", target, deps, universe)
    if ok:
        return None
    return {"decl": row["full_name"], "module": row["module"], "n_gold": len(deps),
            "missing": list(outside)[:16], "n_missing": len(outside)}


#: The shard this pass is about. Named once here rather than spelled at three call sites, so
#: `_corpus_inputs` and `ShardReader` cannot drift onto different corpora — which is exactly
#: the shape A11 is about.
SHARD: str = "corpus_v2"


def _rows(cfg: Any, *, limit: int, seed: int, names: set[str] | None,
          shard: str = "corpus_v2"):
    """`(record, deps)` pairs. Streams `records.jsonl` once and joins `deps.jsonl` in memory."""
    import argparse as _ap

    from scmd.common.rng import python_random
    from scmd.data.cli import _corpus_inputs  # noqa: PLC2701
    from scmd.tok.corpus import iter_blocks, load_deps

    # A11: the SHARD names its own inputs. Passing it is what stops this pass reading
    # corpus_v2's artifacts under another shard, exit 0, with the error invisible in the
    # headline figures (`doc/corpus-review-2026-08-19.md` §8, five instruments).
    _c, records, deps_path = _corpus_inputs(
        _ap.Namespace(host=cfg.name, records="", deps="", shard=shard))
    by_decl = load_deps(deps_path)
    out = []
    for d in iter_blocks(records):
        n = d.get("full_name")
        if names is not None and n not in names:
            continue
        if n not in by_decl:
            # A row with NO deps record at all. It is still a corpus row — 8 of the 12 targets the
            # gold control failed on are exactly this — so it is counted rather than skipped, with
            # an empty BASE, which is what the model would actually be given.
            out.append((d, []))
            continue
        out.append((d, list(by_decl[n])))
    if names is None and 0 < limit < len(out):
        out = python_random(seed).sample(out, limit)
    return out


def main() -> int:
    from scmd.common.paths import load_host_config

    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n", type=int, default=5000, help="sample size; ignored with --all")
    ap.add_argument("--all", action="store_true", help="every corpus row")
    ap.add_argument("--eval-draw", action="store_true",
                    help="[S16]'s 200 pass@1 probe targets, in the pre-registered order")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    cfg = load_host_config()
    names: set[str] | None = None
    if args.eval_draw:
        from scmd.data.splits import load_assignment
        from scmd.eval.cli import _gate_thresholds  # noqa: PLC2701
        from scmd.eval.smoke import probe_targets
        from scmd.data.shard import ShardReader

        gate = _gate_thresholds("S16")
        reader = ShardReader(cfg.shard_root / SHARD)
        rows = probe_targets(reader.decls, load_assignment(cfg.shard_root / SHARD),
                             split=str(gate["pass1_probe_split"]),
                             n=int(gate["pass1_probe_targets"]), seed=0, side="test")
        names = {reader.decls[i] for i in rows}
        print(f"eval draw: {len(names)} distinct target names", file=sys.stderr)

    t0 = time.time()
    pairs = _rows(cfg, shard=SHARD, limit=0 if (args.all or args.eval_draw) else args.n,
                  seed=args.seed, names=names)
    print(f"{len(pairs)} rows to scan ({time.time() - t0:.1f}s to load)", file=sys.stderr)

    universe = _load_universe(cfg)
    findings, n_zero_gold, n_bad_zero, n_bad_has = [], 0, 0, 0
    t1 = time.time()
    for i, (row, deps) in enumerate(pairs):
        zero = not deps
        n_zero_gold += zero
        f = scan_one(row, deps, universe)
        if f is not None:
            findings.append(f)
            n_bad_zero += zero
            n_bad_has += not zero
        if (i + 1) % 5000 == 0:
            print(f"  {i + 1}/{len(pairs)} · {len(findings)} missing-gold "
                  f"({len(findings) / (i + 1):.4f}) · {time.time() - t1:.0f}s", file=sys.stderr)

    n = len(pairs)
    n_has = n - n_zero_gold
    summary = {
        "n_scanned": n,
        "n_missing_gold": len(findings),
        "frac_missing_gold": len(findings) / n if n else 0.0,
        "zero_gold": {"n": n_zero_gold, "n_missing": n_bad_zero,
                      "frac": n_bad_zero / n_zero_gold if n_zero_gold else None},
        "has_gold": {"n": n_has, "n_missing": n_bad_has,
                     "frac": n_bad_has / n_has if n_has else None},
        "population": ("eval_draw" if args.eval_draw else "corpus" if args.all else "sample"),
        "seed": args.seed, "wall_s": round(time.time() - t1, 1),
        "rule": "scmd.lean.verify.admissibility (stage 1) — a LOWER bound, it defers what it "
                "cannot justify; BASE is the GOLD DEP SET, not the shard's K slots",
    }
    print(json.dumps(summary, indent=2), file=sys.stderr)

    dest = Path(args.out) if args.out else (
        Path(cfg.data_root) / "data" / "missing_gold"
        / f"{summary['population']}.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps({**summary, "findings": findings}, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8")
    print(f"wrote {dest} ({len(findings)} findings)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    os.environ.setdefault("PYTHONNOUSERSITE", "1")
    raise SystemExit(main())
