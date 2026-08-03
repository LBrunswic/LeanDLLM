"""Can the `sibling` tier be filled? The supply side of `[S8b].mixture_realised_maxdev`.

GAP-M2-012: the realised mixture misses §7.1's endpoint by 0.0390 on `sibling` — 0.211033 against a
nominal 0.25, and 0.0562 / 0.1938 before P4's entry repaired the module lookup — and `[S8b]`'s own block says what that means before anyone measures it: "a firing
here means a POOL could not supply the mixture, which is a fact about mathlib". This is the script
that checks the claim rather than repeating it, and it separates the two candidate causes.

The DEMAND is not in question: `tier_counts` is reproduced exactly here (it is the first consumer
of the example's rng, so the draw need not be run), and it asks for 0.250196 of the slots. What is
measured is the CEILING — how many of the slots it asks for the corpus could fill at best — under
each legal reading of §7.1's "same file / same namespace":

  cur    as shipped. `PremisePools.module_of` is keyed by the PREMISE UNIVERSE, so a target no
         theorem cites has no module entry at all, `siblings_of` looks up `""`, and the "same
         file" half degrades to "same namespace". That is 108,165 of 192,836 targets.
  fix    the same rule with the target's module read from S2's records. NOT monotone against `cur`:
         a target whose file has >= `min_pool` cited premises then uses the file, where today it
         accidentally used the (often larger) namespace.
  union  the slash in "same file / same namespace" read as the disjunction it is written as.

Every ceiling is an UPPER bound: the real draw takes `retrieval_hard` first and bans those names,
so the realised figure sits below the `cur` line here (0.1938 against 0.203288).

Usage:
    python tools/measure/sibling_supply.py                     # all three rules, per arity
    python tools/measure/sibling_supply.py --json out.json

No Lean toolchain and no REPL. Reads `$data_root` artifacts only — S2's `records.jsonl`, S3's
`deps.jsonl` and the shard — so it re-derives on any host that has them. ~12 min on node1, most of
it the 707 MB records pass.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Mapping, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from scmd.common.paths import load_host_config  # noqa: E402
from scmd.common.rng import example_seed, python_random  # noqa: E402
from scmd.common.schemas import CURRICULUM_END, K_CHOICES  # noqa: E402
from scmd.data.assemble import choose_k  # noqa: E402
from scmd.data.cli import _modules_of, measure_dir, premise_universe  # noqa: E402
from scmd.data.distractors import MIN_SIBLING_POOL, PremisePools, tier_counts  # noqa: E402
from scmd.data.shard import ShardReader  # noqa: E402
from scmd.lean.corpus import ARTIFACT_DIRS  # noqa: E402
from scmd.tok.corpus import load_deps  # noqa: E402

SIB = "sibling"


def target_modules(records: Path, wanted: set[str]) -> dict[str, str]:
    """`target -> defining module`, from S2's records rather than from the premise universe.

    The one input `PremisePools` does not have: `_modules_of` is called with the universe, so a
    target that is never cited is absent from `module_of` and its file is unreachable.
    """
    out: dict[str, str] = {}
    with records.open(encoding="utf-8") as fh:
        for line in fh:
            rec = json.loads(line)
            mod = rec.get("module") or ""
            for d in (rec.get("decls") or ()):
                nm = d.get("full_name")
                if nm in wanted and nm not in out:
                    out[nm] = d.get("module") or mod
    return out


def ceilings(decls: Sequence[str], *, pools: PremisePools, target_module: Mapping[str, str],
             deps_by_decl: Mapping[str, Sequence[str]], seed: int = 0, epoch: int = 0) -> dict:
    """The arithmetic, with no I/O — so `tests/unit/test_measure_sibling_supply.py` can pin it.

    One pass over the targets. For each: the arity the assembler would draw (raised by §3's
    sufficiency guarantee exactly as `assemble` raises it), the sibling demand `tier_counts`
    would ask for, and the eligible pool under each of the three rules.
    """
    n_slots = want_tot = 0
    ceil = {"cur": 0, "fix": 0, "union": 0}
    zero = {"cur": 0, "fix": 0, "union": 0}
    change: Counter = Counter()
    per_k: dict[int, Counter] = {c: Counter() for c in K_CHOICES}

    for i, decl in enumerate(decls):
        gold = list(deps_by_decl.get(decl, ()))
        k = choose_k(seed, epoch, i)
        if len(gold) > k:
            bigger = [c for c in K_CHOICES if c >= len(gold)]
            if not bigger:
                continue
            k = min(bigger)
        n = k - len(gold)
        if n <= 0:
            continue
        want = tier_counts(n, CURRICULUM_END, python_random(example_seed(seed, epoch, i)))[SIB]
        n_slots += n
        row = per_k[k]
        row["examples"] += 1
        row["slots"] += n
        row["want"] += want
        if not want:
            continue
        want_tot += want

        banned = {decl, *gold}
        ns = pools.by_namespace.get(decl.rpartition(".")[0], ())
        mod_cur = pools.by_module.get(pools.module_of.get(decl, ""), ())
        mod_fix = pools.by_module.get(target_module.get(decl, ""), ())
        elig = {
            "cur": _eligible(mod_cur if len(mod_cur) >= MIN_SIBLING_POOL else (ns or mod_cur),
                             banned),
            "fix": _eligible(mod_fix if len(mod_fix) >= MIN_SIBLING_POOL else (ns or mod_fix),
                             banned),
            "union": _eligible(set(mod_fix) | set(ns), banned),
        }
        for rule, e in elig.items():
            ceil[rule] += min(want, e)
            zero[rule] += 1 if e == 0 else 0
        change["better" if elig["fix"] > elig["cur"] else
               "worse" if elig["fix"] < elig["cur"] else "same"] += 1
        row["ceiling"] += min(want, elig["cur"])
        row["short"] += 1 if elig["cur"] < want else 0
        row["pool_total"] += elig["cur"]

    def frac(x: int) -> float:
        return round(x / max(1, n_slots), 6)

    want_frac = frac(want_tot)
    return {
        "n_examples": len(decls),
        "n_distractor_slots": n_slots,
        "want_sibling_frac": want_frac,
        "ceiling_frac": {r: frac(v) for r, v in ceil.items()},
        "maxdev_floor": {r: round(want_frac - frac(v), 6) for r, v in ceil.items()},
        "examples_with_zero_eligible": dict(zero),
        "pool_change_fix_vs_cur": dict(change),
        "per_k": {str(c): {
            "examples": per_k[c]["examples"],
            "distractor_slots": per_k[c]["slots"],
            "want_frac": round(per_k[c]["want"] / max(1, per_k[c]["slots"]), 6),
            "ceiling_frac": round(per_k[c]["ceiling"] / max(1, per_k[c]["slots"]), 6),
            "examples_short_frac": round(per_k[c]["short"] / max(1, per_k[c]["examples"]), 6),
            "eligible_pool_mean": round(per_k[c]["pool_total"] / max(1, per_k[c]["examples"]), 3),
        } for c in K_CHOICES},
    }


def _eligible(pool, banned: set[str]) -> int:
    return sum(1 for p in pool if p not in banned)


def measure(seed: int = 0, epoch: int = 0) -> dict:
    """Load `$data_root`'s artifacts and run `ceilings` over the whole corpus."""
    cfg = load_host_config(None)
    corpus = Path(cfg.corpus_root)
    records = corpus / ARTIFACT_DIRS["extract"] / "records.jsonl"
    deps_path = corpus / ARTIFACT_DIRS["deps"] / "deps.jsonl"

    types, _cited = premise_universe(records, deps_path)
    universe = set(types)
    pools = PremisePools.build(_modules_of(records, universe))
    print(f"universe {len(universe)} premises over {len(pools.by_module)} modules "
          f"({len(universe) / max(1, len(pools.by_module)):.1f} per module) and "
          f"{len(pools.by_namespace)} namespaces", file=sys.stderr, flush=True)

    reader = ShardReader(measure_dir("shards", cfg.data_root))
    decls = list(reader.decls)
    out = ceilings(decls, pools=pools,
                   target_module=target_modules(records, set(decls)),
                   deps_by_decl=load_deps(deps_path), seed=seed, epoch=epoch)
    out["targets_in_premise_universe"] = sum(1 for d in decls if d in universe)
    out["premises_per_module"] = round(len(universe) / max(1, len(pools.by_module)), 3)
    out["host"] = cfg.name
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", type=Path, help="write the full result here")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--epoch", type=int, default=0)
    args = ap.parse_args()

    out = measure(seed=args.seed, epoch=args.epoch)
    print(f"\ndemand {out['want_sibling_frac']:.6f} of {out['n_distractor_slots']} distractor "
          f"slots\n")
    print(f"  {'rule':8s} {'ceiling':>10s} {'maxdev floor':>14s} {'zero-eligible':>15s}")
    for rule in ("cur", "fix", "union"):
        print(f"  {rule:8s} {out['ceiling_frac'][rule]:10.6f} "
              f"{out['maxdev_floor'][rule]:14.6f} {out['examples_with_zero_eligible'][rule]:15d}")
    print(f"\n  {'K':>4s} {'want':>9s} {'ceiling':>9s} {'short':>9s} {'pool mean':>10s}")
    for c in K_CHOICES:
        r = out["per_k"][str(c)]
        print(f"  {c:4d} {r['want_frac']:9.6f} {r['ceiling_frac']:9.6f} "
              f"{r['examples_short_frac']:9.6f} {r['eligible_pool_mean']:10.3f}")
    if args.json:
        args.json.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"\nwrote {args.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
