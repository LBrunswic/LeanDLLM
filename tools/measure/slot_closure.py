#!/usr/bin/env python3
"""Can a `BASE` slot's premise be named in the scope the verifier elaborates in?

WHY THIS EXISTS
───────────────
GAP-M2-008 fired on the hypothesis-style substrate and handed the maintainer a fork
(`references/lean/notes/minted-globals.md`, whitepaper §7.1 R12). Both branches of that fork —
the hypothesis binder telescope and the minted-private-globals candidate — assume that a slot's
premise can be *mentioned* where the instance is elaborated. Nothing has ever checked it, for a
structural reason:

  * an instance is verified in the TARGET's own header environment — `verify.py:381`,
    `env = cache.env_for(target.header)`, and `[S7b]` says so explicitly ("the header env is also
    the project's deployment substrate");
  * the premise bank was rendered in the ROOT `import Mathlib` scope — `hypo.py:436`,
    `session.import_mathlib()`;
  * and `scmd/data/goldhyp.py:264` binds `deps = list(dict.fromkeys(row["deps"]))` and nothing
    else, so the 1,500-target sample that fired the gap contained **no distractor slots at all**.
    It measured ~2.6 gold slots per instance, never the K=64 the substrate actually poses.

Gold deps are inside their own target's import closure by construction, so that sample could not
exhibit the failure even in principle. GAP-M2-008's mechanism 3 ("the bank's root-scope rendering
guarantee does not transfer to the header env") was therefore measured at 23 rows of 1,485 on the
one population immune to it. Distractors are drawn from the whole premise universe and from BM25's
top-k, neither of which respects any import closure.

The two substrates fail differently and this script prices both:

  * MINTED — the witness `@real_name` must be a constant IN that environment. If the premise's
    defining module is not imported, the prelude declaration is `unknown constant` and the whole
    one-command instance dies. This is the `witness_resolvable` column.
  * HYPOTHESIS — weaker, but not safe: only the slot's TYPE must elaborate there, and a bank
    rendering names constants from its own module neighbourhood. This is the `type_resolvable`
    column, computed over the identifiers the bank's own rendering writes.

No Lean toolchain and no model is involved: this is a graph query over the pinned mathlib tree
joined against committed artifacts.

WHAT "VISIBLE" MEANS HERE. Mathlib at v4.31.0 uses Lean's module system, so import edges are not
all equal: `public import N` re-exports N to M's own importers, plain `import N` does not. Hence
two relations, both computed rather than conflated —

    exported(N) = N ∪ ⋃ { exported(P) : N `public import`s P }
    visible(M)  = M ∪ ⋃ { exported(N) : M imports N, by any form }

`visible` is the set of modules whose declarations M may name, and is what every rate below is
computed against. `--transitive-upper` recomputes with every import treated as public, which is a
strict upper bound and is reported beside it so the modelling choice is visible rather than
load-bearing.

SCOPE OF THE CLAIM. Non-Mathlib modules (`Init`, `Batteries`, `Aesop`, …) are ambient by
`scmd.lean.ambient`'s split and never occupy a `BASE` slot, so the graph is restricted to
Mathlib→Mathlib edges; a Mathlib module is not reachable except through Mathlib modules, so this
does not change any membership test. Rates are per-tier and independent, deliberately: combining
them into one per-example survival number requires a mixture, and `DISTRACTOR_TIERS` is still
4-tier-frozen while the pre-registered endpoint is 3-tier. The combination is reported separately
under `per_example`, parameterised by the mixture rather than baked into it.

    PYTHONNOUSERSITE=1 $PY tools/measure/slot_closure.py --sample 2000
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.common.paths import load_host_config                      # noqa: E402
from scmd.data.cli import ASSEMBLE_DIR                              # noqa: E402
from scmd.data.distractors import PremisePools                      # noqa: E402
from scmd.lean.corpus import DEPS_DIR, EXTRACT_DIR, HYPO_DIR        # noqa: E402
from scmd.lean.deps import lean_atoms                               # noqa: E402

#: `public import X`, `public meta import X`, `import X`, `meta import X`, `import all X`.
IMPORT_RE = re.compile(
    r"^[ \t]*(?P<public>public[ \t]+)?(?:meta[ \t]+)?import[ \t]+(?:all[ \t]+)?"
    r"(?P<mod>[A-Za-z_][A-Za-z0-9_.À-￿]*)[ \t]*$")

MATHLIB = "Mathlib"


# ══ the import graph ═════════════════════════════════════════════════════════════════════════════

def module_name(path: Path, root: Path) -> str:
    return ".".join(path.relative_to(root).with_suffix("").parts)


def read_imports(text: str) -> tuple[list[str], list[str]]:
    """(public imports, all imports), parsed from the module HEADER only.

    The header ends at the first line that is not blank, not a comment and not an import — a
    positive rule, not a keyword allowlist. The earlier allowlist version silently ran on into file
    bodies and matched prose: `Mathlib/Tactic/MinImports.lean` is a tactic *about* imports and
    mentions them in its docstrings, which produced a self-loop and made the graph non-acyclic.
    Block comments NEST in Lean, so the depth is tracked rather than searched for `-/`.
    """
    pub: list[str] = []
    every: list[str] = []
    depth = 0
    for line in text.splitlines():
        s = line.strip()
        if depth:
            depth += s.count("/-") - s.count("-/")
            continue
        if not s:
            continue
        if s.startswith("/-"):
            depth = 1 + s.count("/-") - 1 - s.count("-/")
            depth = max(depth, 0)
            continue
        if s.startswith("--") or s == "module":
            continue
        m = IMPORT_RE.match(line)
        if not m:
            break                       # first real declaration — the header is over
        mod = m.group("mod")
        every.append(mod)
        if m.group("public"):
            pub.append(mod)
    return pub, every


def build_graph(mathlib_root: Path, *, upper: bool = False) -> tuple[list[str], dict[str, int],
                                                                    list[int]]:
    """Returns (modules, index, visible) where `visible[i]` is a bitset over module indices."""
    src = mathlib_root / MATHLIB
    files = sorted(src.rglob("*.lean"))
    mods = [module_name(p, mathlib_root) for p in files]
    idx = {m: i for i, m in enumerate(mods)}

    pub_edges: list[list[int]] = [[] for _ in mods]
    all_edges: list[list[int]] = [[] for _ in mods]
    for p, m in zip(files, mods):
        pub, every = read_imports(p.read_text(encoding="utf-8", errors="replace"))
        i = idx[m]
        pub_edges[i] = [idx[x] for x in pub if x in idx]
        all_edges[i] = [idx[x] for x in every if x in idx]
    if upper:
        pub_edges = all_edges

    # exported(N): transitive over public edges, accumulated in reverse topological order.
    #
    # Kahn rather than a DFS post-order, deliberately. A DFS that marks `done` only on the
    # expanded pass re-pushes every shared child once per parent, and mathlib's import graph is
    # dense enough that the stack blows up long before the walk finishes — measured, on the
    # `--transitive-upper` variant, which is what forced this rewrite. Kahn touches each edge once.
    n = len(mods)
    indeg = [0] * n
    for i in range(n):
        for c in pub_edges[i]:
            indeg[c] += 1          # edge i -> c means i depends on c; c must be finished first
    # Process nodes with no remaining dependents, peeling importers before imports would be
    # backwards, so peel by out-degree instead: a module whose imports are all resolved is ready.
    outdeg = [len(pub_edges[i]) for i in range(n)]
    ready = [i for i in range(n) if outdeg[i] == 0]
    importers: list[list[int]] = [[] for _ in range(n)]
    for i in range(n):
        for c in pub_edges[i]:
            importers[c].append(i)

    exported: list[int] = [0] * n
    seen = 0
    while ready:
        node = ready.pop()
        bits = 1 << node
        for c in pub_edges[node]:
            bits |= exported[c]
        exported[node] = bits
        seen += 1
        for p in importers[node]:
            outdeg[p] -= 1
            if outdeg[p] == 0:
                ready.append(p)
    if seen != n:
        raise SystemExit(f"import graph is not a DAG: {n - seen} modules in a cycle")

    visible = [0] * len(mods)
    for i in range(len(mods)):
        bits = 1 << i
        for c in all_edges[i]:
            bits |= exported[c]
        visible[i] = bits
    return mods, idx, visible


# ══ inputs ═══════════════════════════════════════════════════════════════════════════════════════

def load_module_of(tsv: Path) -> dict[str, str]:
    """name -> declaring module, restricted to the Mathlib-defined premise universe."""
    out: dict[str, str] = {}
    with tsv.open(encoding="utf-8") as fh:
        for line in fh:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 2:
                continue
            name, mod = parts[0], parts[1]
            if mod.startswith(MATHLIB):
                out[name] = mod
    return out


def load_targets(deps_jsonl: Path) -> list[tuple[str, str, tuple[str, ...]]]:
    out: list[tuple[str, str, tuple[str, ...]]] = []
    with deps_jsonl.open(encoding="utf-8") as fh:
        for line in fh:
            rec = json.loads(line)
            for d in rec.get("decls") or ():
                if d.get("is_private"):
                    continue
                out.append((d["full_name"], d.get("module") or rec["module"],
                            tuple(d.get("deps") or ())))
    return out


def load_bank(hypo_jsonl: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    with hypo_jsonl.open(encoding="utf-8") as fh:
        for line in fh:
            for r in json.loads(line).get("rows") or ():
                if r.get("hyp_type"):
                    out[r["name"]] = r["hyp_type"]
    return out


# ══ the measurement ══════════════════════════════════════════════════════════════════════════════

def type_names(hyp_type: str, module_of: dict[str, str], cache: dict[str, tuple[str, ...]]
               ) -> tuple[str, ...]:
    """The premise-universe constants a bank rendering WRITES, deduped and cached per type."""
    hit = cache.get(hyp_type)
    if hit is None:
        hit = tuple({a.text for a in lean_atoms(hyp_type) if a.text in module_of})
        cache[hyp_type] = hit
    return hit


# ══ the filtered-draw simulation (Option 2 of the scope decision) ════════════════════════════════
#
# The default run above prices the UNFILTERED draw — the design as built. `--simulate-filtered-draw`
# prices the closure-restricted draw instead: every distractor slot is filled only from premises
# usable in the target's header env, so per-example usability reduces to the GOLD residue, which no
# draw filter can reach. Two refinements the module-granularity run above cannot express:
#
#   * POSITION. The header env is the target's file CUT AT THE TARGET (`env_cache.py`'s
#     `declaration_context`), so an own-module premise is usable only if it is declared ABOVE the
#     target. `siblings_of` draws own-module first, and the graph gives every module its own bit —
#     the committed sibling 0.9974 is therefore a module-granularity upper bound, and the cut is
#     `char_start` from S2's records. An own-module name with NO source record (an env-generated
#     projection/recursor) is treated as below the target: its parent command's position is not in
#     the extraction, and "cannot prove it is above" must not count as usable.
#   * THE FULL SLOT CONDITION, per substrate. A minted slot elaborates only if the witness constant
#     resolves AND the slot's type text elaborates (`private noncomputable def s : T := @name` needs
#     both) AND a rendering exists to write; a hypothesis binder needs the rendering and its type
#     only. `witness_resolvable` alone — the column the unfiltered run reports — is therefore an
#     upper bound for minted, and the conjunction is what the pre-registered bar binds on.

def own_pos(p: str, tgt_mod: str, pos_of: dict[str, tuple[str, int]]) -> int | None:
    """`p`'s char_start in the TARGET's module, falling back to its longest dotted prefix.

    The fallback is the pinned KB fact "generated declarations DO carry source positions, pointing
    at the parent command": `Foo.rec` / `Foo.mk` / `Foo.bar.eq_1` have no source record of their
    own, but exist in the env exactly when their generating command has elaborated, and that
    command is the longest prefix that IS a source declaration. Module-aware on purpose — a prefix
    whose record lives in ANOTHER module is a namespace ancestor, not the generating command
    (`Finset.sum_comm` walks to `Finset`, a structure declared elsewhere), and its position would
    be compared against the wrong file. A `to_additive`-generated name shares no prefix with its
    generating command at all, so it stays unpositioned and is counted, not guessed.
    """
    name = p
    while name:
        hit = pos_of.get(name)
        if hit is not None:
            return hit[1] if hit[0] == tgt_mod else None
        cut = name.rfind(".")
        name = name[:cut] if cut > 0 else ""
    return None


def slot_ok(p: str, tgt_mod: str, tgt_pos: int | None, vis: int, midx: dict[str, int],
            module_of: dict[str, str], pos_of: dict[str, tuple[str, int]],
            assume_above: bool = False) -> bool:
    """Is the CONSTANT `p` nameable in the target's header env? (module + position, no rendering)

    `assume_above` is the GOLD-side rule and must never be applied to a draw: a gold dep was used
    by the target's own proof, so its generating command elaborated above the target and an
    own-module name with no recoverable position is above BY CONSTRUCTION — the same argument
    covers every constant in a gold dep's type expression, which existed in the env at the
    target's position. A drawn distractor carries no such guarantee, so a draw keeps the
    conservative default and an unpositioned own-module candidate stays dead. A KNOWN position at
    or below the target still fails under either mode: that is a position-impossible dep record
    (self-citation or S3's whole-module-scope mis-resolution), not an unknown.
    """
    pm = module_of.get(p)
    if pm is None or pm not in midx:
        return False
    if pm == tgt_mod:
        pp = own_pos(p, tgt_mod, pos_of)
        if pp is None:
            return assume_above
        return tgt_pos is not None and pp < tgt_pos
    return bool(vis >> midx[pm] & 1)


def usable(p: str, *, substrate: str, tgt_mod: str, tgt_pos: int | None, vis: int,
           midx: dict[str, int], module_of: dict[str, str], pos_of: dict[str, tuple[str, int]],
           bank: dict[str, str], tcache: dict[str, tuple[str, ...]],
           assume_above: bool = False) -> bool:
    """The full per-slot condition: rendering exists, its type's constants resolve, and — minted
    only — the witness constant resolves. `substrate` is "minted" or "hypothesis"."""
    ty = bank.get(p)
    if ty is None:
        return False
    if substrate == "minted" and not slot_ok(p, tgt_mod, tgt_pos, vis, midx, module_of, pos_of,
                                             assume_above):
        return False
    # Identifiers whose module is outside the graph are skipped, not failed — the same rule the
    # unfiltered `type_resolvable` column applies, so the two stay comparable.
    return all(slot_ok(q, tgt_mod, tgt_pos, vis, midx, module_of, pos_of, assume_above)
               for q in type_names(ty, module_of, tcache) if module_of[q] in midx)


def load_positions(records_jsonl: Path) -> dict[str, tuple[str, int]]:
    """full_name -> (module, char_start), streamed — the file carries sources and is ~700 MB.

    The module rides along because a position is only comparable within its own file: `own_pos`'s
    prefix fallback must reject a prefix whose record lives elsewhere.
    """
    out: dict[str, tuple[str, int]] = {}
    with records_jsonl.open(encoding="utf-8") as fh:
        for line in fh:
            for d in json.loads(line).get("decls") or ():
                if d.get("full_name") and d.get("char_start") is not None:
                    out[d["full_name"]] = (d["module"], d["char_start"])
    return out


def _dist(xs: list[int]) -> dict[str, float | int]:
    if not xs:
        return {"n": 0}
    s = sorted(xs)
    return {"n": len(s), "mean": round(sum(s) / len(s), 2), "p10": s[len(s) // 10],
            "p50": s[len(s) // 2], "p90": s[(len(s) * 9) // 10], "min": s[0],
            "zero_frac": round(sum(1 for x in s if x == 0) / len(s), 6)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", type=int, default=2000)
    ap.add_argument("--per-tier", type=int, default=24,
                    help="candidates drawn per tier per target")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--transitive-upper", action="store_true",
                    help="treat every import as public — a strict upper bound on visibility")
    ap.add_argument("--simulate-filtered-draw", action="store_true",
                    help="price Option 2: closure-restricted draws + the char_start sibling cut; "
                         "gold residue over the FULL eligible population, fill health over --sample")
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()

    cfg = load_host_config(None)
    root = Path(cfg.data_root)
    ml = Path(cfg.lean.mathlib_root)

    print(f"[1/5] import graph from {ml} …", file=sys.stderr)
    mods, midx, visible = build_graph(ml, upper=args.transitive_upper)
    print(f"      {len(mods)} Mathlib modules", file=sys.stderr)

    print("[2/5] env names …", file=sys.stderr)
    module_of = load_module_of(root / "lean" / "env_names_v1.tsv")

    print("[3/5] targets + hard negatives + bank …", file=sys.stderr)
    targets = load_targets(root / "corpus" / DEPS_DIR / "deps.jsonl")
    hard = json.load((root / "data" / ASSEMBLE_DIR / "hard_negatives.json").open())["lists"]
    bank = load_bank(root / "corpus" / HYPO_DIR / "hypo.jsonl")

    print("[4/5] pools …", file=sys.stderr)
    pools = PremisePools.build(module_of)

    eligible = [t for t in targets if t[1] in midx and t[2]]
    rng = random.Random(args.seed)
    sample = rng.sample(eligible, min(args.sample, len(eligible)))
    print(f"      {len(sample)} sampled of {len(eligible)} eligible", file=sys.stderr)

    print("[5/5] measuring …", file=sys.stderr)
    tiers = ("gold", "sibling", "retrieval_hard", "random")
    wit = {t: [0, 0] for t in tiers}          # [resolvable, drawn]
    typ = {t: [0, 0] for t in tiers}          # [all-idents-resolvable, drawn-with-a-rendering]
    no_render = {t: 0 for t in tiers}
    tcache: dict[str, tuple[str, ...]] = {}

    for name, mod, deps in sample:
        vis = visible[midx[mod]]
        banned = {name, *deps}
        draws = {
            "gold": list(deps),
            "sibling": [x for x in pools.siblings_of(name) if x not in banned][:args.per_tier],
            "retrieval_hard": [x for x in (hard.get(name) or ())
                               if x not in banned][:args.per_tier],
            "random": rng.sample(pools.universe, args.per_tier),
        }
        for tier, names in draws.items():
            for p in names:
                pm = module_of.get(p)
                if pm is None or pm not in midx:
                    continue
                wit[tier][1] += 1
                if vis >> midx[pm] & 1:
                    wit[tier][0] += 1
                ty = bank.get(p)
                if ty is None:
                    no_render[tier] += 1
                    continue
                typ[tier][1] += 1
                if all(vis >> midx[module_of[q]] & 1
                       for q in type_names(ty, module_of, tcache)
                       if module_of[q] in midx):
                    typ[tier][0] += 1

    def frac(pair: list[int]) -> float:
        return round(pair[0] / pair[1], 6) if pair[1] else 0.0

    out = {
        "host": cfg.name,
        "mathlib_rev": cfg.lean.mathlib_rev,
        "n_modules": len(mods),
        "n_premise_universe": len(module_of),
        "n_sampled_targets": len(sample),
        "n_eligible_targets": len(eligible),
        "per_tier_drawn": args.per_tier,
        "seed": args.seed,
        "transitive_upper": args.transitive_upper,
        "tiers": {
            t: {
                "witness_resolvable": frac(wit[t]),
                "witness_n": wit[t][1],
                "type_resolvable": frac(typ[t]),
                "type_n": typ[t][1],
                "no_bank_rendering": no_render[t],
            } for t in tiers},
    }

    # Per-example survival at K=64 under the pre-registered endpoint mixture. Reported as a
    # derivation from the per-tier rates above, never measured directly — a single number here
    # would hide which tier carries it.
    mixture = {"random": 0.10, "sibling": 0.25, "retrieval_hard": 0.65}
    for k_slots in (8, 16, 32, 64):
        surv_w = surv_t = 1.0
        for tier, share in mixture.items():
            n = share * k_slots
            surv_w *= frac(wit[tier]) ** n
            surv_t *= frac(typ[tier]) ** n
        out.setdefault("per_example", {})[f"K={k_slots}"] = {
            "mixture": mixture,
            "all_witnesses_resolve": f"{surv_w:.3e}",
            "all_types_resolve": f"{surv_t:.3e}",
        }

    if args.simulate_filtered_draw:
        print("[6/6] filtered-draw simulation …", file=sys.stderr)
        pos_of = load_positions(root / "corpus" / EXTRACT_DIR / "records.jsonl")

        def ok(p: str, sub: str, tm: str, tp: int | None, vis: int,
               assume_above: bool = False) -> bool:
            return usable(p, substrate=sub, tgt_mod=tm, tgt_pos=tp, vis=vis, midx=midx,
                          module_of=module_of, pos_of=pos_of, bank=bank, tcache=tcache,
                          assume_above=assume_above)

        # ── the gold residue, FULL population: the number the pre-registered bar binds on ────────
        # Two DATASET defects surface here and are counted by name rather than folded in. A gold
        # dep equal to the target itself, or declared strictly below it, is position-impossible:
        # Lean cannot have resolved the proof's identifier to it — `Finset.card_image_le` writes
        # `card_map`, `Finset.card_map` is 38 lines below, so Lean bound `Multiset.card_map` while
        # S3's cheap resolver, reading the module's names as ONE scope, recorded the Finset one
        # (`n_confirmed 0` on that record). The slots built from such deps are real corpus slots
        # (`build.py` has no self/position filter), so they stay inside the usability figures; the
        # counters are what makes the S3-resolver share of the residue attributable.
        n_ex = m_full = h_full = w_only = rendered = 0
        self_dep = below = no_pos = tgt_no_pos = 0
        for name, mod, deps in eligible:
            hit = pos_of.get(name)
            tp = hit[1] if hit is not None and hit[0] == mod else None
            if tp is None:
                tgt_no_pos += 1
            vis = visible[midx[mod]]
            slots = [d for d in deps if module_of.get(d) in midx]   # ambient deps hold no BASE slot
            if not slots:
                continue
            n_ex += 1
            w = all(d != name and slot_ok(d, mod, tp, vis, midx, module_of, pos_of, True)
                    for d in slots)
            r = all(d in bank for d in slots)
            h = all(d != name and ok(d, "hypothesis", mod, tp, vis, True) for d in slots)
            m = all(d != name and ok(d, "minted", mod, tp, vis, True) for d in slots)
            w_only += w
            rendered += r
            h_full += h
            m_full += m
            if name in slots:
                self_dep += 1
            own = [(d, own_pos(d, mod, pos_of)) for d in slots
                   if d != name and module_of[d] == mod]
            if any(p is None for _d, p in own):
                no_pos += 1
            elif tp is not None and any(p >= tp for _d, p in own):
                below += 1

        # ── fill health under the filter, sampled: does the mixture survive the restriction? ────
        pm_count = [0] * len(mods)
        for p, m in module_of.items():
            if m in midx:
                pm_count[midx[m]] += 1
        mixture = {"retrieval_hard": 0.65, "sibling": 0.25, "random": 0.10}
        k_slots = 64
        sib_surv: list[int] = []
        hard_surv: list[int] = []
        vis_premises: list[int] = []
        rand_hit = rand_try = 0
        shares = {t: 0.0 for t in mixture}
        unfillable = 0
        for name, mod, deps in sample:
            hit = pos_of.get(name)
            tp = hit[1] if hit is not None and hit[0] == mod else None
            vis = visible[midx[mod]]
            banned = {name, *deps}
            sib = sum(1 for x in pools.siblings_of(name)
                      if x not in banned and ok(x, "minted", mod, tp, vis))
            hrd = sum(1 for x in (hard.get(name) or ())
                      if x not in banned and ok(x, "minted", mod, tp, vis))
            nvis = sum(pm_count[i] for i in range(len(mods)) if vis >> i & 1)
            for x in rng.sample(pools.universe, 100):
                rand_try += 1
                rand_hit += ok(x, "minted", mod, tp, vis)
            sib_surv.append(sib)
            hard_surv.append(hrd)
            vis_premises.append(nvis)
            n_gold = sum(1 for d in deps if module_of.get(d) in midx)
            n_dist = max(k_slots - n_gold, 0)
            want = {t: int(round(s * n_dist)) for t, s in mixture.items()}
            want["random"] = max(n_dist - want["retrieval_hard"] - want["sibling"], 0)
            take_h = min(want["retrieval_hard"], hrd)
            take_s = min(want["sibling"] + (want["retrieval_hard"] - take_h), sib)
            take_r = n_dist - take_h - take_s        # hardest-first, `_redistribute`'s order
            if take_r > max(nvis - n_gold - take_h - take_s, 0):
                unfillable += 1
                take_r = max(nvis - n_gold - take_h - take_s, 0)
            if n_dist:
                shares["retrieval_hard"] += take_h / n_dist
                shares["sibling"] += take_s / n_dist
                shares["random"] += take_r / n_dist

        def f(x: int) -> float:
            return round(x / n_ex, 6) if n_ex else 0.0

        out["filtered_draw"] = {
            "filter": "minted-usable at selection; distractor slots usable by construction, "
                      "so the per-example residue below is gold-only",
            "gold_per_example": {
                "rule": "own-module gold names with no recoverable position count as ABOVE (the "
                        "proof used them, so their generating command precedes the target); a "
                        "KNOWN at-or-below position and a self-dep count dead — those are "
                        "position-impossible dep records, counted below",
                "n": n_ex,
                "minted_full": f(m_full),
                "hypothesis_full": f(h_full),
                "witness_only": f(w_only),
                "all_rendered": f(rendered),
                "self_dep_examples": self_dep,
                "misresolved_below_dep_examples": below,
                "own_module_dep_no_position_examples": no_pos,
                "target_no_position": tgt_no_pos,
            },
            "distractor_fill": {
                "n_sampled": len(sample),
                "k_slots": k_slots,
                "mixture": mixture,
                "sibling_survivors": _dist(sib_surv),
                "hard_survivors": _dist(hard_surv),
                "hard_list_len": max((len(v) for v in hard.values()), default=0),
                "visible_premises": _dist(vis_premises),
                "random_acceptance_minted": round(rand_hit / rand_try, 6) if rand_try else 0.0,
                "realised_mixture": {t: round(v / len(sample), 4) for t, v in shares.items()},
                "unfillable_examples": unfillable,
            },
        }

    txt = json.dumps(out, indent=2)
    print(txt)
    if args.out:
        args.out.write_text(txt + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
