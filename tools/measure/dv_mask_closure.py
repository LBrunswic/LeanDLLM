"""Q9's numbers (X-083 phase 1): what D6's mask closure would do to the proof's noise units.

D6: an unmasked use of an id implies an unmasked declaration. Only proof-declared ids can have a
masked declaration (entry heads and statement binders are never noised), so the closure touches a
proof position only when it uses an id the PROOF declares. For each sampled train row, numbered by
`scmd.data.view.allocate` (`q5 = stub`, geometry cut), this pass reports, for the two noise modes
`scmd.model.noise.corrupt` draws (per token; per tactic unit, `atomic_units` over the row's spans
with untouched positions as single tokens):

  * the share of proof positions the closure can touch (a use of a proof-declared id, in a unit that
    does not hold its declaration), and per row whether any exists;
  * option (b), reweighting: the share of positions whose marginal mask probability is no longer `t`
    (`a_u > 1`, `1 − (1 − t)^a_u`), and `a_u`'s distribution;
  * option (c), coupling: merge each declaration's unit with every unit using it (union-find); the
    merged units' size (tokens, original units), and how many independent coins a proof keeps.

    python tools/measure/dv_mask_closure.py --view <view> --out <file.json> [--rows 5000]
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))


def _find(par, x):
    while par[x] != x:
        par[x] = par[par[x]]
        x = par[x]
    return x


def units_of(n: int, spans) -> list[int]:
    """Position -> unit index: the row's atomic tactic units, every other position its own unit."""
    from scmd.model.noise import Span, atomic_units
    us, _ = atomic_units([Span(int(a), int(b), 0) for a, b in spans if int(a) < n])
    uid = [-1] * n
    k = 0
    for u in us:
        for p in range(u.start, min(u.end, n)):
            uid[p] = k
        k += 1
    for p in range(n):
        if uid[p] < 0:
            uid[p] = k
            k += 1
    return uid


def closure_stats(dyn, is_decl, decl_of, uid) -> dict:
    """On one proof (local coordinates): per position the units its closure needs; merged units."""
    n = len(dyn)
    nu = max(uid) + 1 if n else 0
    # unit -> units it requires (the units declaring an id any of its positions use)
    req: list[set] = [set() for _ in range(nu)]
    touched = 0
    for p in range(n):
        d = dyn[p]
        if d >= 0 and not is_decl[p] and decl_of[p] >= 0 and uid[decl_of[p]] != uid[p]:
            req[uid[p]].add(uid[decl_of[p]])
            touched += 1
    # a_u: |transitive closure| (including itself)
    memo: dict[int, frozenset] = {}

    def clos(u: int) -> frozenset:
        if u in memo:
            return memo[u]
        memo[u] = frozenset({u})            # guard (requirements point backwards, so acyclic)
        s = {u}
        for v in req[u]:
            s |= clos(v)
        memo[u] = frozenset(s)
        return memo[u]
    a = [len(clos(uid[p])) for p in range(n)]
    par = list(range(nu))
    for u in range(nu):
        for v in req[u]:
            ru, rv = _find(par, u), _find(par, v)
            if ru != rv:
                par[ru] = rv
    roots = Counter(_find(par, u) for u in range(nu))
    size_tok = Counter(_find(par, uid[p]) for p in range(n))
    merged_units = [c for c in roots.values()]
    return {"n": n, "touched": touched, "a": a, "units_before": nu, "units_after": len(roots),
            "merged_tok": [size_tok[r] for r in roots if roots[r] > 1],
            "merged_units": [c for c in merged_units if c > 1],
            "pos_in_merged": sum(size_tok[r] for r in roots if roots[r] > 1)}


def main(argv=None) -> int:
    import numpy as np

    from scmd.data.view.allocate import DvSerializer, assembler_for, tokens_for
    from scmd.data.view.shard2 import Shard2
    from scmd.data.view.spec2 import ViewSpec2
    from scmd.data.view.splits2 import train_rows
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--view", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--artifact", default=str(REPO / "scmd/tok/artifacts/cst2k_v6"))
    ap.add_argument("--rows", type=int, default=5000)
    ap.add_argument("--sample-seed", type=int, default=20261020)
    a = ap.parse_args(argv)
    s = Shard2(a.view)
    vspec = ViewSpec2.from_dict((s.manifest.get("view") or {}).get("spec") or {})
    doc = json.loads((Path(a.view) / "splits.json").read_text(encoding="utf-8"))
    pool = train_rows(doc, s, list(doc.get("splits") or ()))
    ser = DvSerializer(s, tokens_for(s, a.artifact), assembler=assembler_for(s, pool_rows=pool),
                       geometry=(vspec.lt, vspec.lp, vspec.ly), q5="stub")
    rows = random.Random(a.sample_seed).sample(pool, a.rows)
    agg = {m: Counter() for m in ("token", "tactic")}
    lists = {m: {"a": [], "merged_tok": [], "merged_units": [], "units_ratio": []} for m in agg}
    n_rows = 0
    for i in rows:
        x, al = ser.allocate(int(i), seed=1, epoch=0)
        if al.refused:
            continue
        n_rows += 1
        j = al.labels.index("proof")
        o = al.seg_start[j]
        dyn, isd = al.dyn[o:], al.is_decl[o:]
        dof = [d - o if d >= o else -1 for d in al.decl_of[o:]]
        n = len(dyn)
        if not n:
            continue
        sp = s.ex("spans", int(i))
        spans = [(int(sp[k]), int(sp[k + 1])) for k in range(0, len(sp), 2)]
        for mode, uid in (("token", list(range(n))), ("tactic", units_of(n, spans))):
            st = closure_stats(dyn, isd, dof, uid)
            c = agg[mode]
            c["positions"] += n
            c["touched"] += st["touched"]
            c["rows_touched"] += bool(st["touched"])
            c["pos_a_gt_1"] += sum(1 for v in st["a"] if v > 1)
            c["pos_in_merged"] += st["pos_in_merged"]
            c["units_before"] += st["units_before"]
            c["units_after"] += st["units_after"]
            lists[mode]["a"] += [v for v in st["a"] if v > 1]
            lists[mode]["merged_tok"] += st["merged_tok"]
            lists[mode]["merged_units"] += st["merged_units"]
            lists[mode]["units_ratio"].append(st["units_after"] / st["units_before"])

    def q(xs):
        return {"n": len(xs), **({k: float(np.percentile(xs, v)) for k, v in (("p50", 50), ("p90", 90), ("p99", 99))}
                                 | {"max": float(max(xs))} if xs else {})}
    out = {"view": a.view, "rows_sampled": len(rows), "rows_served": n_rows, "load": [1, 0], "q5": "stub",
           "geometry": [vspec.lt, vspec.lp, vspec.ly]}
    for mode, c in agg.items():
        P = c["positions"] or 1
        out[mode] = {"proof_positions": c["positions"],
                     "share_positions_closure_touches": c["touched"] / P,
                     "share_rows_touched": c["rows_touched"] / max(1, n_rows),
                     "option_b_share_positions_weight_not_1_over_t": c["pos_a_gt_1"] / P,
                     "option_b_a_u_when_gt_1": q(lists[mode]["a"]),
                     "option_c_share_positions_in_merged_units": c["pos_in_merged"] / P,
                     "option_c_merged_unit_tokens": q(lists[mode]["merged_tok"]),
                     "option_c_merged_unit_original_units": q(lists[mode]["merged_units"]),
                     "option_c_coins_kept_total": c["units_after"] / max(1, c["units_before"]),
                     "option_c_coins_kept_per_row": q(lists[mode]["units_ratio"])}
    Path(a.out).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
