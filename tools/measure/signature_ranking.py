"""SIGNATURE RANKING — does a TYPED premise representation rank better than the lexical one?

    python tools/measure/signature_ranking.py --emit-query-names /tmp/q.txt   # step 1
    python tools/measure/signature_keys.py --names-file /tmp/q.txt \
        --out /tmp/qk.json --rows-out /tmp/qkeys.jsonl                        # step 2 (needs Lean)
    python tools/measure/signature_ranking.py --query-keys /tmp/qkeys.jsonl   # step 3

NOT A GATED MEASUREMENT and it ADOPTS NOTHING. No Lean in step 3, no GPU.

WHY IT EXISTS
-------------
GAP-M2-002 (`reports/gaps/S17.json`, `open-escalated-to-S17`): BM25's `k1`/`b` sweep has no interior
optimum, and — the part that matters here — **the gold<->hard-negative gap is NEGATIVE**, -21.8217
(gold premises score 32.6674 against 54.4892 for the top-16 hard negatives, over 1,920 targets,
`reports/S7-M2-dataset.json:98-99`). The hard negatives are lexically CLOSER to the target than the
gold premises are. That is exactly the condition under which a typed signal should help and a
lexical one cannot, and the ledger's fix clause names only two repairs — re-decide against verified
pass@1, and sample false-negatives per `k1` — neither of which is this.

THE PRE-REGISTERED RULE (written before the run; WR-20)
-------------------------------------------------------
`plan/P3-dataset/caveats.md:85`: *"Picking `recall@10` after seeing it disagree is the move WR-20
refuses."* So, fixed in advance:

  * **Primary objective: mean-rank-of-true-deps**, over the first 500 sampled targets against the
    100,853-document premise universe, through `bm25.ranks_of` unchanged (1-based, ties broken
    PESSIMISTICALLY). This is the objective the plan pre-registered and the only one available
    before a model exists.
  * **Report-only beside it:** recall@10, recall@64, and `discriminability` at `hard_k=16, seed=0`
    over the full 1,920-target arm.
  * **Three arms, all decided in advance:** `lexical` (the control), `signature`, `hybrid`
    (lexical terms UNION signature terms). The hybrid is declared up front precisely because a
    hybrid that wins is the likeliest outcome and the least useful one to discover afterwards.
  * **The control licenses everything else.** The `lexical` arm must reproduce the committed
    mean rank 8698.15 and gap -21.8217. If it does not, the harness moved and no arm is comparable.
  * **This decides nothing.** `_hard_lists`' cache key stays `target_text_v2` and the shipped
    `k1=20, b=1.0` is untouched. The re-decision against verified pass@1 remains owed.

WHY THE COMPARISON IS ATTRIBUTABLE
----------------------------------
`Bm25Index` takes a `terms` callable — the document representation — and `sweep`,
`discriminability`, `score_all` and `ranks_of` all run unmodified across the arms. The query side
routes through `index.terms_fn` so a query is always tokenised the way its own index was. So a
difference between arms is the representation and nothing else: same estimator, same tie policy,
same population, same 50-cell grid.

THE MODEL VIEW (`--modelview`), PRE-REGISTERED 2026-08-17 BEFORE THE RUN
-----------------------------------------------------------------------
The full-name results above are ALREADY KNOWN (lexical 8698.15, hybrid-full 7532.51) and are stated
here so this second comparison cannot be presented as if it were the first look.

**The model never sees a real premise name.** `opaque_names` is the DEFAULT since S8b
(`scmd/data/names.py:9`, `config/gates.toml:1648`); slot names are drawn from a 65,536-name
randomised pool and assigned by slot POSITION after the shuffle (`assemble.py:236-253`); and the
shard's `premise` array is REST-ONLY (verified by decoding corpus_v2 — every slot begins at the
space that preceded the deleted name; `decls.txt` is targets-only).

But `bm25.py`'s own module docstring says the documents are `name : type`, *"the exact slot text …
and the shard carries, name included"*, and *"it is evidence the model has too"*. Measured over
20,000 declarations, the name is **15.88% of term occurrences and 21.66% of distinct terms** — the
higher share being distinct terms because `statement_terms` explodes `Nat.succ_le_iff` into whole +
components + fragments, which are high-idf by construction. So the tier ranks with a fifth of its
vocabulary that the model is structurally denied, and it is the rare, discriminative fifth.

Arms, all declared before running, primary objective unchanged (mean-rank-of-true-deps, 500 targets
x 100,853 documents, `ranks_of` untouched):

  * `lexical`            — the control. Must reproduce 8698.15 / -21.8217.
  * `lexical_rest`       — documents = `premise_rest`, what the shard carries.
  * `lexical_slot`       — documents = randomised pool name + rest, the literal slot text.
  * `signature_d8`       — keys alone at the depth that would ship.
  * `hybrid_rest_d8`     — rest UNION keys.
  * `hybrid_slot_d8`     — slot text UNION keys.

The question: **how much of the lexical arm's advantage is the real name, and does the typed
channel recover more of it in the model's view than it recovered in the full view?**

Declared direction, fixed now: if `lexical_rest` degrades materially from 8698.15 and
`hybrid_rest_d8` recovers most of that degradation, the channel is worth building. If
`lexical_rest` barely moves, the name was never load-bearing here and the previously measured 13.4%
stands as the whole case — no stronger claim is available from this pass.

Queries are NOT stripped. The target's own real name does reach the model
(`build.target_text` -> `render_premise(SOURCE)`), so stripping it would model a corpus that does
not exist. The asymmetry is the finding, not a flaw in the setup.

WHY QUERY KEYS ARE A SEPARATE STEP
----------------------------------
The documents are the cited-premise universe; the queries are TARGETS, a different population
(`_bm25_queries`' docstring is explicit that conflating them cost the tier 58% of its coverage
once). Targets need their own `mkPath` extraction, which needs Lean — hence the three-step
invocation above. `--emit-query-names` writes exactly the sampled target list so step 2 extracts
neither more nor less.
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

#: The committed corpus_v2 figures every arm is compared against. corpus_v3 is declared a DIFFERENT
#: TASK ("every v2-keyed figure incomparable", `plan/plan.md`'s P10 row), so running this on v3
#: would compare nothing.
CONTROL_MEAN_RANK = 8698.15
CONTROL_GAP = -21.8217

#: How deep a prefix of the key path each document contributes. 8 is the encoding
#: `tools/measure/signature_tokens.py` measures at 14.50 tokens and a 0.9646 citation-weighted fit
#: in existing slot pad — i.e. the one that would be free to ship. Swept anyway, since ranking and
#: token cost are different objectives and nothing says they peak together.
DEPTHS = (4, 8, 16, 32, 0)          # 0 = the whole path


def sig_terms_factory(depth: int):
    """Key atoms as BM25 terms, positional prefix kept.

    A `const` atom carries its arity (`Eq/3`), so `Eq` applied to three arguments and `Eq` applied
    to two are different terms — which is the distinction `Key.arity` exists to make
    (`DiscrTree/Main.lean`: "Distinguish partial applications `f a`, `f a b`, and `f a b c`").

    `star` is DROPPED. It is 65.3% of every path and carries no identity: keeping it would give
    every document the same 2-in-3 majority term, which is a stopword in the one corpus that
    `references/notes/meng2009relevance.md` and this project's own `premise_frequency` fixture both
    say has none.

    Each atom is also emitted with its DEPTH (`3:Eq/3`), because a discrimination tree matches by
    descending from the root and a head symbol at depth 0 is a different fact from the same symbol
    buried at depth 20. The bare atom is kept alongside, at a different idf, exactly as
    `statement_terms` keeps a dotted name whole AND split.
    """
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from signature_keys import KINDS, split_keys

    def terms(text: str) -> list[str]:
        out: list[str] = []
        atoms = split_keys(text or "")
        if depth:
            atoms = atoms[:depth]
        for i, a in enumerate(atoms):
            if a == "*":
                continue
            kind = KINDS.get(a)
            tok = kind if kind else a
            out.append(tok)
            out.append(f"{i}:{tok}")
        return out
    return terms


#: The depth the maintainer selected for the channel (14.50 tokens, 0.9646 citation-weighted fit in
#: existing slot pad). Not the ranking argmin — ranking improved monotonically with depth — so the
#: model-view arms are run at the depth that would actually SHIP, not the one that scores best.
MODELVIEW_DEPTH = 8

#: Filled by `_model_view_docs` so the emitted record says which pool the slot arm used. Empty in
#: the full-name arm set, where no pool is built.
_POOL_STATS: dict = {}


def _model_view_docs(cfg, types, args):
    """The two documents the model could actually be ranking with.

    `rest`  — `premise_rest(...)`, i.e. exactly what the shard's `premise` array carries. Verified
              by decoding corpus_v2: every slot begins at the space that preceded the deleted name.
    `slot`  — a randomised pool name prepended, i.e. the literal text assembly hands the encoder.

    The two differ by more than length normalisation, and that is the point. Pool names are composed
    from `names.VOCAB` — the 245 most-cited lowercase fragments of mathlib's own cited names — so a
    drawn name like `add_le_comm'` carries REAL mathlib words that will spuriously match a query
    mentioning `add` or `le`. The randomised name is therefore not neutral noise in a lexical
    retriever; it is a random draw from the query's own vocabulary. Whether that helps, hurts, or
    cancels is measured rather than argued.

    One name per premise, assigned by sorted position under the pool's own seed. In the corpus a
    premise draws a fresh name per EXAMPLE (`names_for` is pure in `(corpus_seed, example_id)`), so
    no fixed assignment is faithful; a stable one is the generous choice, because it gives the name
    more consistency across the collection than the corpus ever does.
    """
    from scmd.data.cli import _name_pool
    from scmd.data.premise import SOURCE, premise_rest
    from scmd.tok.pure import PureTokenizer

    tok = PureTokenizer.from_artifact("ms16k")
    pool, table = _name_pool(cfg, tok, seed=args.seed)
    print(f"name pool: {len(pool)} names, banned against {len(table)} public names",
          file=sys.stderr)

    rest, slot = {}, {}
    for i, (n, (pp, src)) in enumerate(sorted(types.items())):
        r = premise_rest(n, pp, style=SOURCE, stmt_source=src)
        rest[n] = r
        slot[n] = pool.names[i % len(pool.names)] + r
    _POOL_STATS.update({"pool_size": len(pool), "public_names_banned": len(table),
                        "morphology": pool.morphology()})
    return rest, slot, _POOL_STATS


def hybrid_factory(depth: int):
    """Lexical terms plus signature terms, on a document that carries both, `\\x00`-separated."""
    from scmd.data.bm25 import statement_terms
    sig = sig_terms_factory(depth)

    def terms(text: str) -> list[str]:
        lex, _, keys = (text or "").partition("\x00")
        return statement_terms(lex) + sig(keys)
    return terms


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=RawDescriptionHelpFormatter)
    ap.add_argument("--emit-query-names", default="",
                    help="write the sampled target names and exit (step 1)")
    ap.add_argument("--query-keys", default="", help="signature_keys.py output for the targets")
    ap.add_argument("--premise-keys", default="")
    ap.add_argument("--queries", type=int, default=2000)
    ap.add_argument("--sweep-queries", type=int, default=500)
    ap.add_argument("--hard-k", type=int, default=16)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--modelview", action="store_true",
                    help="run the MODEL-VIEW arm set instead of the full-name one (see the "
                         "MODEL VIEW section of this docstring)")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    from scmd.common.paths import load_host_config
    from scmd.data.bm25 import (Bm25Params, best_cell, build_index, discriminability,
                                statement_terms, sweep)
    from scmd.data.cli import (_bm25_queries, _decls_with_deps, _target_texts, premise_universe)
    from scmd.data.premise import SOURCE, render_premise
    from scmd.lean.corpus import DEPS_DIR, EXTRACT_DIR

    cfg = load_host_config()
    records = Path(cfg.corpus_root) / EXTRACT_DIR / "records.jsonl"
    deps = Path(cfg.corpus_root) / DEPS_DIR / "deps.jsonl"

    t0 = time.time()
    types, cited = premise_universe(records, deps)
    premise_text = {n: render_premise(n, pp, style=SOURCE, stmt_source=src)
                    for n, (pp, src) in types.items()}
    target_text = _target_texts(records, _decls_with_deps(deps))
    queries = _bm25_queries(deps, target_text, n=args.queries, seed=args.seed)
    print(f"{len(premise_text)} documents, {len(queries)} queries", file=sys.stderr)

    if args.emit_query_names:
        Path(args.emit_query_names).write_text(
            "".join(f"{t}\n" for t, _, _ in queries), encoding="utf-8")
        print(f"wrote {len(queries)} target names to {args.emit_query_names}", file=sys.stderr)
        return 0

    pk = Path(args.premise_keys) if args.premise_keys else (
        Path(cfg.data_root) / "data" / "signature_keys" / "keys.jsonl")
    qk = Path(args.query_keys) if args.query_keys else (
        Path(cfg.data_root) / "data" / "signature_keys" / "query_keys.jsonl")
    for p in (pk, qk):
        if not p.exists():
            print(f"missing {p} — see this script's docstring for the three steps", file=sys.stderr)
            return 2

    def load(p: Path) -> dict[str, str]:
        out = {}
        with p.open(encoding="utf-8") as fh:
            for line in fh:
                r = json.loads(line)
                out[r["name"]] = r["keys"]
        return out

    prem_keys, query_keys = load(pk), load(qk)
    print(f"{len(prem_keys)} premise key paths, {len(query_keys)} query key paths",
          file=sys.stderr)

    def run(label: str, docs: dict[str, str], qs: list, terms) -> dict:
        ix = build_index(docs, terms=terms)
        cells = sweep(ix, qs[: args.sweep_queries])
        best = best_cell(cells)
        p = Bm25Params(k1=best.k1, b=best.b)
        d = discriminability(ix, qs, params=p, hard_k=args.hard_k, seed=args.seed)
        bd = best.as_dict(n_docs=ix.n_docs)
        row = {
            "index": ix.as_dict(),
            "best": bd,
            "grid": {f"{c.k1}/{c.b}": round(c.mean_rank, 2) for c in cells},
            "discriminability": d.as_dict(),
        }
        print(f"  {label:10s} mean_rank {best.mean_rank:9.2f} @k1={best.k1},b={best.b}  "
              f"r@10 {bd['recall_at_10']:.4f} r@64 {bd['recall_at_64']:.4f}  "
              f"gap {d.gap:+.4f}", file=sys.stderr)
        return row

    # Arm 1: the CONTROL, in BOTH arm sets. Same inputs, same code path as the committed pass —
    # it is what licenses reading anything else, so it is never skipped.
    arms = {"lexical": run("lexical", premise_text, queries, statement_terms)}

    # Only documents/queries that HAVE a key path can be ranked typed. The population is reported
    # rather than silently intersected — a smaller universe makes every rank smaller.
    sig_docs = {n: prem_keys[n] for n in premise_text if n in prem_keys}
    sig_queries = [(t, query_keys[t], d) for t, _, d in queries if t in query_keys]

    if not args.modelview:
        hyb_docs = {n: premise_text[n] + "\x00" + prem_keys.get(n, "") for n in premise_text}
        hyb_queries = [(t, txt + "\x00" + query_keys.get(t, ""), d) for t, txt, d in queries]
        for depth in DEPTHS:
            arms[f"signature_d{depth}"] = run(f"sig d{depth}", sig_docs, sig_queries,
                                              sig_terms_factory(depth))
            arms[f"hybrid_d{depth}"] = run(f"hyb d{depth}", hyb_docs, hyb_queries,
                                           hybrid_factory(depth))
    else:
        rest_text, slot_text, pool_stats = _model_view_docs(cfg, types, args)
        arms["lexical_rest"] = run("lex rest", rest_text, queries, statement_terms)
        arms["lexical_slot"] = run("lex slot", slot_text, queries, statement_terms)
        arms[f"signature_d{MODELVIEW_DEPTH}"] = run(
            f"sig d{MODELVIEW_DEPTH}", sig_docs, sig_queries, sig_terms_factory(MODELVIEW_DEPTH))
        for label, base in (("rest", rest_text), ("slot", slot_text)):
            docs = {n: base[n] + "\x00" + prem_keys.get(n, "") for n in base}
            qs = [(t, txt + "\x00" + query_keys.get(t, ""), d) for t, txt, d in queries]
            arms[f"hybrid_{label}_d{MODELVIEW_DEPTH}"] = run(
                f"hyb {label}", docs, qs, hybrid_factory(MODELVIEW_DEPTH))

    ctl = arms["lexical"]["best"]
    doc = {
        "populations": {
            "premise_documents": len(premise_text),
            "premise_documents_with_keys": len(sig_docs),
            "queries": len(queries),
            "queries_with_keys": len(sig_queries),
            "sweep_queries": min(args.sweep_queries, len(queries)),
            "note": ("the signature arm ranks a SMALLER universe (only premises with a key path), "
                     "which makes its ranks smaller for a reason that has nothing to do with the "
                     "representation. The hybrid arm keeps the full universe and is the fair "
                     "like-for-like against the control."),
        },
        "control_check": {
            "committed_mean_rank": CONTROL_MEAN_RANK,
            "measured_mean_rank": ctl["mean_rank"],
            "committed_gap": CONTROL_GAP,
            "measured_gap": arms["lexical"]["discriminability"]["gap"],
            "reproduces": (abs(ctl["mean_rank"] - CONTROL_MEAN_RANK) < 1.0
                           and abs(arms["lexical"]["discriminability"]["gap"] - CONTROL_GAP) < 0.01),
        },
        "arms": arms,
        "name_pool": _POOL_STATS,
        "rule": ("Primary objective is mean-rank-of-true-deps at the swept argmin; recall@10/@64 "
                 "and the discriminability gap are report-only. Pre-registered in this script's "
                 "docstring before the run (WR-20). Adopts nothing: the shipped k1=20,b=1.0 and "
                 "_hard_lists' target_text_v2 cache key are untouched."),
        "host": socket.gethostname(),
        "seed": args.seed,
        "wall_s": round(time.time() - t0, 1),
    }
    out = Path(args.out) if args.out else (
        Path(cfg.data_root) / "data" / "signature_keys"
        / ("ranking_modelview.json" if args.modelview else "ranking.json"))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"\nwrote {out}  control reproduces: {doc['control_check']['reproduces']}",
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
