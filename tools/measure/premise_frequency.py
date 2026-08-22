"""PREMISE CITATION FREQUENCY: the head-and-tail shape of what mathlib proofs actually cite.

    python tools/measure/premise_frequency.py               # ~30 s, CPU only, no Lean
    python tools/measure/premise_frequency.py --top 200 --out /tmp/freq.json

NOT A GATED MEASUREMENT. It reads S3's `deps.jsonl` and the shard's `decls.txt`; no GPU, no REPL.

WHY IT EXISTS. Three live decisions turn on this distribution and none of them has ever seen it.

  * **`K_MAX = 64`** — the number of `BASE` slots. GAP-M2-011's `k_freq_maxdev` is RED because
    sufficiency raises `K` for 3,006 rows, and GAP-M2-012's `tier_mix_maxdev` is RED because the
    `sibling` pool cannot be filled. Both are questions about how citation mass is distributed and
    both were argued from the corpus's *drop counts* rather than from its shape.
  * **The distractor pools.** `retrieval-hard` draws from a BM25 ranking whose `k1`/`b` sweep has no
    interior optimum (GAP-M2-002), and the reason given is that Lean has no stopwords and no
    synonyms. A citation-frequency head is the direct evidence for that claim: a premise cited
    thousands of times is this corpus's equivalent of a stopword, and whether one exists is
    measurable rather than arguable.
  * **GAP-M2-001's 65 residual premises**, which have no fix text, no composition and no owner.
    Whether they matter depends entirely on whether they sit in the head or the tail.

It also answers `references/lean/OPEN.md` **L-3** — the composition of the 9,328 typeless premises —
for the half that needs no Lean: their citation share, and whether the typeless population is drawn
from the same distribution as the rest.

WHAT A "CITATION" IS HERE. One occurrence of a premise in one theorem's resolved dep list, counted
once per theorem: a premise a proof names three times is one citation, because that is the unit
`BASE` presents and the unit `k_freq` is defined over. The alternative — raw occurrences — measures
proof style rather than premise demand.
"""

from __future__ import annotations

import argparse
import collections
import json
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

#: Where the head is cut for the reported shares. Chosen to bracket `K_MAX = 64` from both sides.
HEAD_CUTS: tuple[int, ...] = (1, 10, 64, 100, 1000, 10000)


def _gini(counts: list[int]) -> float:
    """Concentration on [0, 1]. 0 is every premise cited equally; 1 is one premise cited always.

    Reported because "is there a head" is exactly a concentration question, and a single number
    makes two corpora comparable where a percentile table does not.
    """
    if not counts:
        return float("nan")
    xs = sorted(counts)
    n = len(xs)
    total = sum(xs)
    if total == 0:
        return float("nan")
    cum = sum((i + 1) * x for i, x in enumerate(xs))
    return (2.0 * cum) / (n * total) - (n + 1.0) / n


def main() -> int:
    from scmd.common.paths import load_host_config
    from scmd.data.cli import _corpus_inputs                # noqa: PLC2701
    from scmd.data.shard import ShardReader
    from scmd.tok.corpus import load_deps

    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shard", default="corpus_v2")
    ap.add_argument("--top", type=int, default=50, help="how many head names to record by name")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    t0 = time.time()
    cfg = load_host_config()
    # A11: the SHARD names its own inputs. Passing it is what stops this pass reading
    # corpus_v2's artifacts under another shard, exit 0, with the error invisible in the
    # headline figures (`doc/corpus-review-2026-08-19.md` §8, five instruments).
    _c, _records, deps_path = _corpus_inputs(
        argparse.Namespace(host=cfg.name, records="", deps="", shard=args.shard))
    deps = load_deps(deps_path)
    reader = ShardReader(cfg.shard_root / args.shard)

    # THE CITING POPULATION IS THE SHARD'S ROWS, not every declaration `deps.jsonl` carries. A
    # premise cited only by a theorem the build dropped is not demand this corpus places on `BASE`,
    # and counting it would inflate the tail with rows no model ever sees.
    in_shard = set(reader.decls)
    freq: collections.Counter[str] = collections.Counter()
    n_citing, n_zero = 0, 0
    per_theorem: list[int] = []
    for name in reader.decls:
        d = deps.get(name)
        if d is None:
            continue
        uniq = set(d)
        per_theorem.append(len(uniq))
        if uniq:
            n_citing += 1
            freq.update(uniq)
        else:
            n_zero += 1

    counts = sorted(freq.values(), reverse=True)
    total_citations = sum(counts)
    n_premises = len(counts)
    ranked = freq.most_common()

    def _share(k: int) -> float:
        return sum(counts[:k]) / total_citations if total_citations else float("nan")

    def _cited_at_most(k: int) -> int:
        return sum(1 for c in counts if c <= k)

    doc: dict[str, Any] = {
        "shard": args.shard,
        "corpus_id": reader.manifest.corpus_id,
        "population": {
            "shard_rows": len(reader.decls),
            "rows_with_a_deps_record": len(per_theorem),
            "rows_with_no_deps_record": len(reader.decls) - len(per_theorem),
            "citing_rows": n_citing,
            "zero_dep_rows": n_zero,
            "distinct_premises_cited": n_premises,
            "total_citations": total_citations,
        },
        "concentration": {
            "gini": _gini(counts),
            "head_share": {f"top_{k}": _share(k) for k in HEAD_CUTS if k <= n_premises},
            "cited_once_only": _cited_at_most(1),
            "cited_at_most_2": _cited_at_most(2),
            "cited_at_most_5": _cited_at_most(5),
            "frac_cited_once_only": _cited_at_most(1) / n_premises if n_premises else float("nan"),
            "max_citations": counts[0] if counts else 0,
        },
        "per_theorem_deps": {
            "n": len(per_theorem),
            "mean": sum(per_theorem) / len(per_theorem) if per_theorem else 0.0,
            "max": max(per_theorem) if per_theorem else 0,
            "over_k_max": sum(1 for x in per_theorem if x > reader.manifest.geometry.k_max),
            "k_max": reader.manifest.geometry.k_max,
        },
        "head": [{"name": n, "citations": c} for n, c in ranked[:args.top]],
        "rule": "one citation = one (theorem, premise) pair over the SHARD's rows; a premise named "
                "three times by one proof counts once, which is the unit BASE presents",
        "host": cfg.name,
        "wall_s": round(time.time() - t0, 2),
    }

    dest = Path(args.out) if args.out else (
        Path(cfg.data_root) / "data" / "premise_frequency" / f"{args.shard}.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    p, c = doc["population"], doc["concentration"]
    print(f"{args.shard}: {p['distinct_premises_cited']:,} distinct premises, "
          f"{p['total_citations']:,} citations over {p['citing_rows']:,} citing rows",
          file=sys.stderr)
    print(f"  gini {c['gini']:.4f} · top-64 hold {100 * c['head_share']['top_64']:.2f}% of all "
          f"citations · top-1000 {100 * c['head_share'].get('top_1000', float('nan')):.2f}%",
          file=sys.stderr)
    print(f"  {c['cited_once_only']:,} premises ({100 * c['frac_cited_once_only']:.2f}%) are cited "
          f"EXACTLY ONCE · most-cited {c['max_citations']:,}", file=sys.stderr)
    print("  head: " + " · ".join(f"{h['name']} {h['citations']:,}" for h in doc["head"][:5]),
          file=sys.stderr)
    print(f"wrote {dest} in {doc['wall_s']}s", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
