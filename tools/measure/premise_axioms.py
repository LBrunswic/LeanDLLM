#!/usr/bin/env python3
"""Does any CITED premise rest on an axiom outside `A`'s allowed three? (the S7b substrate fork)

WHY THIS EXISTS
───────────────
`verify()`'s third conjunct is `axioms_ok` (`scmd/lean/verify.py`): the proof's `#print axioms`
closure must lie inside `AMBIENT_V1.axioms` — `{propext, Classical.choice, Quot.sound}`
(`scmd/lean/ambient.py`). Under the **hypothesis-binder** substrate that conjunct is a statement
about the MODEL'S PROOF, because a binder contributes nothing to the closure. Verified live on this
host against the pinned toolchain (core only, no `import Mathlib`):

    private theorem scmd_em (p : Prop) : p ∨ ¬p := Classical.em p
    theorem scmd_minted : (1=1) ∨ ¬(1=1) := scmd_em _
    #print axioms scmd_minted   ->  depends on axioms: [propext, Classical.choice, Quot.sound]

    theorem scmd_binder (h : ∀ p:Prop, p ∨ ¬p) : (1=1) ∨ ¬(1=1) := h _
    #print axioms scmd_binder   ->  does not depend on any axioms

So under the **minted-globals** candidate the premise's own axiom closure is unioned into the
target's, and `axioms_ok` becomes partly a statement about the PREMISE DRAW: the same model output,
verified against the same target, can pass or fail depending on which premises the assembler dealt.
A gate whose verdict moves with the distractor sampler is not measuring the model.

Whether that is a live hazard or a theoretical one is an empirical question about mathlib, and it
had no instrument. This is the instrument. It asks Lean — not the extraction — for the axiom
closure of every premise the corpus actually cites, and reports:

  * the distinct axiom SETS found, with how many premises carry each;
  * every premise whose closure leaves `ALLOWED_AXIOMS`, unweighted and citation-weighted.

`sorryAx` is the one that would matter most: a premise resting on it would let a minted-globals
example carry a hole into a "verified" proof. `Lean.ofReduceBool` / `Lean.trustCompiler` and the
generated `<decl>._native.native_decide.ax_1` (the form this pin actually emits — see
`ALLOWED_AXIOMS`' comment, which is why that set is an ALLOWLIST) are the `native_decide` family
and would widen the trusted base the same way.

THE POPULATION IS *CITED*, NOT *DECLARED*
─────────────────────────────────────────
`cited_premise_counts` (`scmd/lean/corpus.py`) reads `deps.jsonl` directly, so the population is
the 110,181 names some dep set actually names — the wider set that includes GAP-M2-001's 9,328
environment names with no S2 record. Those are exactly the names a minted-globals substrate would
have to mint, so filtering to what S2 stored would measure the wrong universe. Citation counts ride
along because a premise cited 4,000 times is 4,000 chances to hit the hazard, and the unweighted
rate would hide that.

WHY ONE SESSION AND BATCHED COMMANDS
────────────────────────────────────
`import Mathlib` costs ~14 s once; a REPL round trip costs milliseconds but 110,181 of them do not.
Commands carry `--batch` `#print axioms` lines each. Replies are matched back BY THE NAME LEAN
PRINTS, never by position, because a name that fails to parse takes the rest of its command with it
(S7's `unknown tactic` lesson: a parse error is not catchable from inside). Any name left without a
verdict is retried alone, so a poisoned batch costs a retry rather than a silent hole in the
denominator — `n_unresolved` is reported and is part of what the run cannot rule out.

THE ANSWER IS NEGATIVE, WHICH IS WHY THE PARSER HAS A PLANTED CONTROL
─────────────────────────────────────────────────────────────────────
Measured 2026-08-02 over the whole cited universe — 110,181 of 110,181 resolved, 0 unresolved,
102 s — **no premise leaves `ALLOWED_AXIOMS`**: eight distinct closures, every one a subset of the
allowed three, no `sorryAx` and no `native_decide` axiom. A checker that never fires is
indistinguishable from `return True`, so `tests/unit/test_measure_premise_axioms.py` feeds
`parse_reply` the replies a planted `by sorry` and a planted `by native_decide` really produced on
this pin, and asserts both are seen and rejected.

What this therefore does NOT rule out: a premise universe that later widens beyond `deps.jsonl`,
and the `paraphrase` tier, whose slot statements are NEW declarations proved by the certificate
battery rather than mathlib declarations — their closures are the battery's and are not measured
here. Re-run this after either changes.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.common.paths import load_host_config          # noqa: E402
from scmd.lean.ambient import ALLOWED_AXIOMS            # noqa: E402
from scmd.lean.corpus import DEPS_DIR, cited_premise_counts  # noqa: E402
from scmd.lean.repl import LeanPaths, ReplSession       # noqa: E402

#: `#print axioms` prints `'<name>' depends on axioms: [a, b]` or `'<name>' does not depend on any
#: axioms`. The name group is GREEDY on purpose: a mathlib name may end in `'` (7.35% of cited names
#: carry a suffix), so a lazy match would truncate `Foo.bar'` to `Foo.bar`.
_DEPENDS: re.Pattern[str] = re.compile(r"^'(.+)' depends on axioms: \[(.*)\]\s*$", re.S)
_NODEPS: re.Pattern[str] = re.compile(r"^'(.+)' does not depend on any axioms\s*$", re.S)


def parse_reply(reply) -> tuple[dict[str, tuple[str, ...]], list[str]]:
    """`{name: sorted axiom tuple}` plus the raw error texts, matched by printed name."""
    got: dict[str, tuple[str, ...]] = {}
    for m in reply.messages:
        data = str(m.get("data", "")).strip()
        if (hit := _DEPENDS.match(data)) is not None:
            axs = tuple(sorted(a.strip() for a in hit.group(2).split(",") if a.strip()))
            got[hit.group(1)] = axs
        elif (hit := _NODEPS.match(data)) is not None:
            got[hit.group(1)] = ()
    errors = [str(m.get("data", ""))[:200] for m in reply.errors]
    return got, errors


def query(session: ReplSession, env: int, names: list[str],
          timeout_s: int) -> tuple[dict[str, tuple[str, ...]], list[str]]:
    code = "\n".join(f"#print axioms {n}" for n in names)
    reply = session.run(code, env=env, timeout_s=timeout_s)
    if not reply.ok:
        return {}, [f"repl-{reply.outcome.value}: {reply.error[:200]}"]
    return parse_reply(reply)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sample", type=int, default=0,
                    help="distinct cited premises to draw (0 = the whole cited universe)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--batch", type=int, default=400, help="`#print axioms` lines per command")
    ap.add_argument("--timeout-s", type=int, default=600)
    ap.add_argument("--deps", default="", help="deps.jsonl (default: the host's deps artifact)")
    ap.add_argument("--max-listed", type=int, default=200,
                    help="offending names written to the artifact (the COUNT is never capped)")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    cfg = load_host_config()
    deps_path = Path(args.deps) if args.deps else Path(cfg.corpus_root) / DEPS_DIR / "deps.jsonl"

    cited = cited_premise_counts(deps_path)
    universe = sorted(cited)
    print(f"cited universe: {len(universe)} distinct premises, "
          f"{sum(cited.values())} citations  ({deps_path})", flush=True)

    if args.sample and args.sample < len(universe):
        names = sorted(random.Random(args.seed).sample(universe, args.sample))
        basis = f"seeded uniform sample of {len(names)} distinct cited premises (seed {args.seed})"
    else:
        names = universe
        basis = f"the whole cited universe ({len(names)} distinct premises)"
    drawn_citations = sum(cited[n] for n in names)
    print(f"drawing: {basis}\n  citation weight covered: {drawn_citations}/"
          f"{sum(cited.values())} = {drawn_citations / sum(cited.values()):.6f}", flush=True)

    session = ReplSession(LeanPaths.from_host(cfg))
    t0 = time.monotonic()
    verdicts: dict[str, tuple[str, ...]] = {}
    errors: list[str] = []
    try:
        r = session.import_mathlib(timeout_s=cfg.lean.repl_import_timeout_s)
        if not r.ok or session.base_env is None:
            raise RuntimeError(f"import Mathlib failed: {r.outcome.value}: {r.error[:300]}")
        env = session.base_env
        print(f"import Mathlib: {time.monotonic() - t0:.1f}s", flush=True)

        missing: list[str] = []
        for i in range(0, len(names), args.batch):
            chunk = names[i:i + args.batch]
            got, errs = query(session, env, chunk, args.timeout_s)
            verdicts.update({n: a for n, a in got.items() if n in cited})
            errors.extend(errs[:3])
            missing.extend(n for n in chunk if n not in verdicts)
            done = min(i + args.batch, len(names))
            print(f"  [{done}/{len(names)}] verdicts {len(verdicts)} "
                  f"missing {len(missing)}  {time.monotonic() - t0:.0f}s", flush=True)

        # A name with no verdict is retried ALONE: in a batch, one unparseable name takes every
        # line after it with it, so the miss is usually its neighbours' rather than its own.
        if missing:
            print(f"retrying {len(missing)} unresolved names individually", flush=True)
            for j, n in enumerate(missing):
                if n in verdicts:
                    continue
                got, errs = query(session, env, [n], args.timeout_s)
                verdicts.update({k: a for k, a in got.items() if k in cited})
                errors.extend(errs[:1])
                if (j + 1) % 200 == 0:
                    print(f"  retry [{j + 1}/{len(missing)}] verdicts {len(verdicts)}", flush=True)
    finally:
        session.close()
    wall = time.monotonic() - t0

    asked = set(names)
    resolved = {n: a for n, a in verdicts.items() if n in asked}
    unresolved = sorted(asked - set(resolved))

    sets: dict[tuple[str, ...], int] = {}
    sets_weighted: dict[tuple[str, ...], int] = {}
    offenders: list[tuple[str, int, tuple[str, ...]]] = []
    extra_axioms: dict[str, int] = {}
    for n, axs in resolved.items():
        sets[axs] = sets.get(axs, 0) + 1
        sets_weighted[axs] = sets_weighted.get(axs, 0) + cited[n]
        if bad := tuple(a for a in axs if a not in ALLOWED_AXIOMS):
            offenders.append((n, cited[n], axs))
            for a in bad:
                extra_axioms[a] = extra_axioms.get(a, 0) + 1
    offenders.sort(key=lambda t: (-t[1], t[0]))

    n_res = len(resolved)
    w_res = sum(cited[n] for n in resolved)
    w_bad = sum(c for _, c, _ in offenders)
    print(f"\nresolved {n_res}/{len(names)}  unresolved {len(unresolved)}  wall {wall:.0f}s")
    print(f"distinct axiom sets: {len(sets)}")
    for axs, k in sorted(sets.items(), key=lambda t: -t[1]):
        label = ", ".join(axs) if axs else "(none)"
        print(f"  {k:7d} ({k / n_res:.6f})  weighted {sets_weighted[axs]:8d}   [{label}]")
    print(f"\noutside ALLOWED_AXIOMS: {len(offenders)} premises "
          f"({len(offenders) / n_res if n_res else 0:.6f}), "
          f"citation-weighted {w_bad}/{w_res} = {w_bad / w_res if w_res else 0:.6f}")
    print(f"  offending axioms: {extra_axioms or '{}'}")
    print(f"  sorryAx present: {'sorryAx' in extra_axioms}")
    for n, c, axs in offenders[:20]:
        print(f"    {c:6d}x  {n}  [{', '.join(axs)}]")

    if args.out:
        Path(args.out).write_text(json.dumps({
            "deps": str(deps_path), "host": cfg.name,
            "toolchain": str(cfg.lean.toolchain), "mathlib_rev": cfg.lean.mathlib_rev,
            "allowed_axioms": sorted(ALLOWED_AXIOMS),
            "basis": basis, "seed": args.seed, "batch": args.batch,
            "universe": {"n_distinct": len(universe), "n_citations": sum(cited.values())},
            "drawn": {"n_distinct": len(names), "n_citations": drawn_citations},
            "resolved": {"n_distinct": n_res, "n_citations": w_res},
            "unresolved": {"n": len(unresolved), "names": unresolved[:args.max_listed]},
            "axiom_sets": [{"axioms": list(a), "n_premises": k,
                            "n_citations": sets_weighted[a]}
                           for a, k in sorted(sets.items(), key=lambda t: -t[1])],
            "outside_allowed": {
                "n_premises": len(offenders),
                "frac_premises": round(len(offenders) / n_res, 8) if n_res else 0.0,
                "n_citations": w_bad,
                "frac_citations": round(w_bad / w_res, 8) if w_res else 0.0,
                "axioms": extra_axioms,
                "sorryAx_present": "sorryAx" in extra_axioms,
                "names": [{"name": n, "citations": c, "axioms": list(a)}
                          for n, c, a in offenders[:args.max_listed]],
            },
            "repl_errors": errors[:40],
            "wall_s": round(wall, 1),
        }, indent=2) + "\n", encoding="utf-8")
        print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
