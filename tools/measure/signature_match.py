"""SIGNATURE MATCH — the DiscrTree-native retrieval experiment the bag-of-terms pass could not do.

    python tools/measure/signature_match.py
    python tools/measure/signature_match.py --limit-premises 20000   # a shakeout

NOT A GATED MEASUREMENT and it ADOPTS NOTHING. Needs Lean (node1 or the laptop); no GPU.

WHY IT EXISTS
-------------
`tools/measure/signature_ranking.py` measured `DiscrTree` keys as a BAG OF BM25 TERMS, and its own
result is bounded by that: a `DiscrTree` is a prefix trie with unification semantics, and flattening
a key path into a term bag discards exactly the structure that makes `exact?` work. That pass found
the typed representation 3.2x WORSE than lexical on its own, and `doc/signature-tokenization.md`
records the caveat that this bounds the ENCODING and is not evidence about typed premise retrieval.

This is the faithful version: build a real `DiscrTree Name` over the premise universe with
`DiscrTree.insert` (`Lean/Meta/DiscrTree/Main.lean:335-337`) and query it with `getMatch`
(`:483-484`), which is the same call `exact?` and `simp` make.

THE METRIC, DECLARED BEFORE THE RUN (WR-20)
-------------------------------------------
A trie returns a SET, not a ranking, so `signature_ranking.py`'s pre-registered
mean-rank-of-true-deps does not apply and is NOT reused. Fixed here, before any number exists:

  * **(a) `gold_in_match_frac`** — over a target's gold dependencies, the fraction present in the
    returned candidate set.
  * **(b) `match_set_size`** — the distribution of |candidates|.

**(a) is only readable against (b).** A retriever that returns the whole universe scores 1.0 on (a)
and is worthless. The comparison anchor, fixed now: BM25's **recall@64 is 0.4095** at `K_MAX = 64`
slots, so the honest like-for-like is (a) restricted to targets whose match set is <= 64 — a set
that would fit in `BASE` as it stands.

TWO QUERIES, BOTH DECLARED, BECAUSE ONE OF THEM ANSWERS THE WRONG QUESTION
-------------------------------------------------------------------------
`getMatch` on a target's CONCLUSION asks *"which single lemma could close this goal"*. That is
`exact?`'s question, not premise selection's: a multi-step proof cites premises that never match the
final goal, so conclusion-only will score low BY CONSTRUCTION and reporting it alone would
misrepresent the method. Both are therefore run and reported separately:

  * `conclusion` — `getMatch` on the target's own conclusion.
  * `telescope`  — the UNION over the conclusion and every binder type, i.e. the shape neighbourhood
    of the whole statement. This is the one that corresponds to "which premises are relevant".

Neither is a ranking, so neither can be swapped for the other after the fact; both are emitted.

COST
----
One `import Mathlib` session. ~100k `insert` calls at `signature_keys.py`'s measured 1,285/s, plus
500 queries. Name lists are passed through FILES rather than command literals — 100,853 names is
~3 MB of source and the REPL takes a JSON payload.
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

#: BM25's recall@64 on the same 500-target population, from `tests/fixtures/signature_ranking.json`.
BM25_RECALL_AT_64 = 0.4095
BM25_RECALL_AT_10 = 0.2356

LEAN_TEMPLATE = r"""
-- HEARTBEATS OFF, and this is not a formality. The default 200,000 is per-COMMAND, and this whole
-- pass — 100k inserts plus 500 telescope queries — is ONE command. At the default it died at
-- `whnf` after 193 of 500 targets and still printed a well-formed result for the prefix that ran,
-- which is exactly the shape of failure that gets published as a measurement. `lean_errors` in the
-- emitted record is the guard that caught it.
set_option maxHeartbeats 0 in
open Lean Meta DiscrTree in
#eval show MetaM Unit from do
  let premises ← IO.FS.lines "{premises}"
  let mut tree : DiscrTree Name := {{}}
  let mut inserted := 0
  let t0 ← IO.monoMsNow
  for s in premises do
    let n := s.toName
    try
      let ci ← getConstInfo n
      let (_, _, concl) ← withReducible <| forallMetaTelescopeReducing ci.type
      tree ← tree.insert concl n
      inserted := inserted + 1
    catch _ => pure ()
  let t1 ← IO.monoMsNow
  IO.println s!"BUILT\t{{inserted}}\t{{t1-t0}}"
  -- One line per target: NAME then its gold dependencies, tab separated. The intersection is
  -- computed HERE rather than by emitting candidate names, because a telescope union over a
  -- 100k-entry tree can be tens of thousands of names and 500 of those would be millions of
  -- lines through the REPL's JSON reply. Counts are all the declared metric needs.
  let jobs ← IO.FS.lines "{targets}"
  for line in jobs do
    let parts := line.splitOn "\t"
    let n := parts.head!.toName
    let gold := (parts.drop 1).map String.toName
    try
      let ci ← getConstInfo n
      let (mvars, _, concl) ← withReducible <| forallMetaTelescopeReducing ci.type
      let cm ← tree.getMatch concl
      let mut cset : Std.HashSet Name := {{}}
      for x in cm do cset := cset.insert x
      let mut tset := cset
      for m in mvars do
        let hm ← tree.getMatch (← inferType m)
        for x in hm do tset := tset.insert x
      let cHit := gold.countP (fun g => cset.contains g)
      let tHit := gold.countP (fun g => tset.contains g)
      IO.println s!"Q\t{{n}}\t{{cset.size}}\t{{tset.size}}\t{{gold.length}}\t{{cHit}}\t{{tHit}}"
    catch _ =>
      IO.println s!"QFAIL\t{{n}}"
"""


def dist(vals: list[int]) -> dict:
    if not vals:
        return {}
    s = sorted(vals)
    n = len(s)

    def p(q: int) -> int:
        return s[min(n - 1, (n * q) // 100)]

    return {"n": n, "mean": round(sum(s) / n, 3), "p50": p(50), "p90": p(90),
            "p99": p(99), "max": s[-1]}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=RawDescriptionHelpFormatter)
    ap.add_argument("--queries", type=int, default=2000)
    ap.add_argument("--sweep-queries", type=int, default=500,
                    help="scored on the SAME first-N targets signature_ranking.py sweeps, so the "
                         "0.4095 recall@64 anchor is a like-for-like")
    ap.add_argument("--limit-premises", type=int, default=0)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    from scmd.common.paths import load_host_config
    from scmd.data.cli import _bm25_queries, _decls_with_deps, _target_texts, premise_universe
    from scmd.lean.corpus import DEPS_DIR, EXTRACT_DIR
    from scmd.lean.repl import LeanPaths, ReplSession

    cfg = load_host_config()
    records = Path(cfg.corpus_root) / EXTRACT_DIR / "records.jsonl"
    deps = Path(cfg.corpus_root) / DEPS_DIR / "deps.jsonl"

    t0 = time.time()
    types, _ = premise_universe(records, deps)
    target_text = _target_texts(records, _decls_with_deps(deps))
    queries = _bm25_queries(deps, target_text, n=args.queries, seed=args.seed)[: args.sweep_queries]
    prem_names = sorted(types)
    if args.limit_premises:
        prem_names = prem_names[: args.limit_premises]
    # Gold is restricted to what is actually IN the index. Otherwise a `--limit-premises` run
    # scores every unreachable dependency as a miss and reads as a failure of the method rather
    # than of the subset — the same population confusion `_bm25_queries` warns about.
    indexed = set(prem_names)
    gold_of = {t: [d for d in ds if d in indexed] for t, _, ds in queries}
    print(f"{len(prem_names)} premises, {len(queries)} targets", file=sys.stderr)

    work = Path(cfg.data_root) / "data" / "signature_keys"
    work.mkdir(parents=True, exist_ok=True)
    pf, tf = work / "match_premises.txt", work / "match_targets.txt"
    pf.write_text("".join(f"{n}\n" for n in prem_names), encoding="utf-8")
    tf.write_text("".join("\t".join([t, *gold_of.get(t, [])]) + "\n" for t, _, _ in queries),
                  encoding="utf-8")

    session = ReplSession(LeanPaths.from_host(cfg))
    rows: dict[str, dict] = {}
    built: dict = {}
    errors: list[str] = []
    qfail: list[str] = []
    try:
        r = session.import_mathlib(timeout_s=cfg.lean.repl_import_timeout_s)
        if not r.ok or session.base_env is None:
            print("import Mathlib failed", file=sys.stderr)
            return 2
        src = LEAN_TEMPLATE.format(premises=pf, targets=tf)
        res = session.run(src, env=session.base_env, timeout_s=7200)
        # A `#eval` that dies mid-loop still returns ok-looking output for the targets it reached.
        # Surfacing the error is the difference between "the method scored X" and "the method
        # scored X on the prefix that ran".
        for m in res.messages:
            if (m.get("severity") or "") == "error":
                errors.append((m.get("data") or "")[:600])
        for m in res.messages:
            for line in (m.get("data") or "").splitlines():
                if line.startswith("BUILT\t"):
                    _, n, ms = line.split("\t")
                    built = {"inserted": int(n), "build_ms": int(ms)}
                elif line.startswith("QFAIL\t"):
                    qfail.append(line.split("\t")[1])
                elif line.startswith("Q\t"):
                    _, name, nc, nt, ng, ch, th = line.split("\t")
                    rows[name] = {"concl_size": int(nc), "tele_size": int(nt),
                                  "n_gold": int(ng), "concl_hits": int(ch), "tele_hits": int(th)}
    finally:
        session.close()
    wall = time.time() - t0

    if not built:
        print("the Lean pass emitted no BUILT line — check the reply", file=sys.stderr)
        for m in res.messages[:3]:
            print((m.get("data") or "")[:800], file=sys.stderr)
        return 2

    def score(kind: str) -> dict:
        size_key, hit_key = f"{kind}_size", f"{kind}_hits"
        hits = gold_total = 0
        sizes, per_target = [], []
        cap_hits = cap_gold = cap_n = 0
        for t, _, _ in queries:
            row = rows.get(t)
            if row is None or not row["n_gold"]:
                continue
            hits += row[hit_key]
            gold_total += row["n_gold"]
            sizes.append(row[size_key])
            per_target.append(row[hit_key] / row["n_gold"])
            # The like-for-like: a candidate set that would FIT in the K_MAX = 64 BASE slots.
            if row[size_key] <= 64:
                cap_n += 1
                cap_hits += row[hit_key]
                cap_gold += row["n_gold"]
        return {
            "n_targets": len(sizes),
            "gold_in_match_frac": round(hits / gold_total, 6) if gold_total else 0.0,
            "gold_in_match_frac_macro": round(sum(per_target) / len(per_target), 6)
            if per_target else 0.0,
            "match_set_size": dist(sizes),
            "at_most_64": {
                "n_targets": cap_n,
                "frac_of_targets": round(cap_n / len(sizes), 6) if sizes else 0.0,
                "gold_in_match_frac": round(cap_hits / cap_gold, 6) if cap_gold else 0.0,
            },
        }

    doc = {
        "population": {
            "premises_offered": len(prem_names),
            "premises_inserted": built["inserted"],
            "targets_offered": len(queries),
            "targets_answered": len(rows),
            "targets_refused": len(qfail),
            "answered_frac": round(len(rows) / max(1, len(queries)), 6),
        },
        "tree_build_ms": built["build_ms"],
        "lean_errors": errors,
        "targets_refused_by_lean": len(qfail),
        "conclusion": score("concl"),
        "telescope": score("tele"),
        "anchor": {
            "bm25_recall_at_64": BM25_RECALL_AT_64,
            "bm25_recall_at_10": BM25_RECALL_AT_10,
            "note": ("BM25's recall@64 on the SAME 500 targets and the same premise universe. "
                     "`at_most_64.gold_in_match_frac` is the comparable cell: both ask what "
                     "fraction of gold is reachable inside a candidate set that fits K_MAX slots."),
        },
        "rule": ("`gold_in_match_frac` is micro-averaged over gold dependencies; the macro variant "
                 "averages per target. Neither is a ranking, so neither may be substituted for "
                 "signature_ranking.py's mean-rank objective. `conclusion` answers exact?'s "
                 "question (which single lemma closes this goal) and will read low on multi-step "
                 "proofs by construction; `telescope` is the premise-selection analogue."),
        "host": socket.gethostname(),
        "wall_s": round(wall, 1),
    }
    out = Path(args.out) if args.out else work / "match.json"
    out.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"\nwrote {out}", file=sys.stderr)
    for k in ("conclusion", "telescope"):
        s = doc[k]
        print(f"  {k:11s} gold_in_match {s['gold_in_match_frac']:.4f}  "
              f"|set| mean {s['match_set_size'].get('mean')} p90 {s['match_set_size'].get('p90')}  "
              f"| <=64: {s['at_most_64']['frac_of_targets']:.3f} of targets, "
              f"gold {s['at_most_64']['gold_in_match_frac']:.4f}", file=sys.stderr)
    print(f"  anchor: BM25 recall@64 = {BM25_RECALL_AT_64}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
