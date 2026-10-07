"""Select the rows of a WIDE shard that a NARROWER geometry would have emitted.

The v5b release exists so that a geometry or tokenizer question can be asked without rebuilding a
corpus: v5b is built wide, and every narrower corpus is a SELECTION over it. That is only worth
anything if the selection is the same thing the narrow build would have produced, so the claim is
stated exactly and tested rather than asserted:

  **A row is emitted by a build at geometry G iff it survives G's three geometry drops** —
  `len(target) > lt`, `len(proof) > ly`, `|deps| > k_max` — because every other drop
  (`n_no_deps`, `n_unrenderable_premise`, `n_self_cite`, `n_below_target`, the sorry screen, the
  `<unk>` refusal, the cross-source loser) reads the records, the deps or the tokenizer and not the
  geometry. `lp` is NOT a drop: it truncates a slot's REST by prefix, so the same row is emitted
  with a shorter slot.

So `select(wide, G) == rows(build at G)` as a SET, and the arrays differ only by that prefix
truncation. `tests/unit/test_data_geometry_filter.py` asserts the first half against two real
builds over the same blocks; `--verify-against` re-checks it here against any narrow shard.

Selection is POSITIONAL, never by name: `decls.txt` carries duplicate names by construction (9 in
mathlib alone) and a `{name: index}` map is wrong here, which is a lesson this project has already
paid for twice. The output binds to `corpus_id` and to `decls.txt`'s sha256, so a selection cannot
be applied to a shard it was not computed over.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

# The ONE definition lives in `scmd.data.atlas`; this was a second literal copy of the same six
# names, which is two rules the moment the sidecar widens. `load_metrics` reshapes by
# `meta["columns"]` and selects by NAME, so a widened sidecar stays readable here.
from scmd.data.atlas import METRICS_U16_COLUMNS as COLUMNS  # noqa: E402


def load_metrics(shard: Path):
    import numpy as np

    meta_path = shard / "metrics.json"
    if not meta_path.is_file():
        raise SystemExit(f"no metrics sidecar at {meta_path}. Run tools/corpus/shard_metrics.py first.")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    raw = np.fromfile(shard / "metrics.u16", dtype="<u2").reshape(-1, len(meta["columns"]))
    return meta, {c: raw[:, i].astype(np.int64) for i, c in enumerate(meta["columns"])}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shard", required=True)
    ap.add_argument("--lt", type=int, default=0, help="target budget (0: the shard's own)")
    ap.add_argument("--ly", type=int, default=0)
    ap.add_argument("--lp", type=int, default=0, help="slot width; truncates, never drops")
    ap.add_argument("--k-max", type=int, default=0)
    ap.add_argument("--min-premises", type=int, default=0, help="extra predicate: |BASE| >= this")
    ap.add_argument("--max-premises", type=int, default=0)
    ap.add_argument("--out", default="", help="default: <shard>/select_<tag>.json + .u32")
    ap.add_argument("--self-check", type=int, default=20000,
                    help="assert the vectorised selection equals scmd.data.shard's over N rows")
    ap.add_argument("--verify-against", default="",
                    help="a shard built AT the target geometry: assert the selection equals its rows")
    args = ap.parse_args()

    import numpy as np

    t0 = time.time()
    shard = Path(args.shard)
    meta, col = load_metrics(shard)
    g = dict(meta["geometry"])
    to = dict(g)
    for k, v in (("lt", args.lt), ("ly", args.ly), ("lp", args.lp), ("k_max", args.k_max)):
        if v:
            to[k] = v
    for k in ("lt", "ly", "k_max", "lp"):
        if to[k] > g[k]:
            raise SystemExit(f"--{k} {to[k]} is WIDER than the shard's {g[k]}: a selection can only "
                             "narrow. Build at the wider geometry instead.")
    # ONE definition of the rule, in `scmd.data.shard`, vectorised here over the same predicate —
    # the loop form is the tested one and this asserts against it on every run under --self-check.
    n = len(col["target_len"])
    keep = np.ones(n, dtype=bool)
    drops: dict[str, int] = {}
    for reason, mask in (("over_lt", col["target_len"] > to["lt"]),
                         ("over_ly", col["proof_len"] > to["ly"]),
                         ("over_kmax", col["n_premises"] > to["k_max"])):
        drops[reason] = int((mask & keep).sum())
        keep &= ~mask
    if args.self_check:
        from scmd.data.shard import geometry_selection
        m = min(n, args.self_check)
        idx_ref, drops_ref, _t = geometry_selection(
            {k: v[:m].tolist() for k, v in col.items()}, g, to)
        got = np.flatnonzero(keep[:m]).tolist()
        if got != idx_ref:
            raise SystemExit(f"self-check FAILED over the first {m} rows: the vectorised selection "
                             f"and `scmd.data.shard.geometry_selection` disagree")
        print(f"  self-check: {m} rows agree with scmd.data.shard.geometry_selection {drops_ref}")
    if args.min_premises:
        m = col["n_premises"] < args.min_premises
        drops["under_min_premises"] = int((m & keep).sum())
        keep &= ~m
    if args.max_premises:
        m = col["n_premises"] > args.max_premises
        drops["over_max_premises"] = int((m & keep).sum())
        keep &= ~m
    idx = np.flatnonzero(keep).astype("<u4")
    budget = to["lp"] - to["name_lp"]
    truncated = int(((col["max_premise_len"] > budget) & keep).sum())

    tag = f"lt{to['lt']}_ly{to['ly']}_lp{to['lp']}_k{to['k_max']}"
    out = Path(args.out) if args.out else shard / f"select_{tag}.json"
    idx.tofile(out.with_suffix(".u32"))
    doc = {"schema": "shard-selection-v1", "corpus_id": meta.get("corpus_id"),
           "decls_sha256": hashlib.sha256((shard / "decls.txt").read_bytes()).hexdigest(),
           "shard": str(shard), "geometry_from": g, "geometry_to": to,
           "n_rows": n, "n_selected": int(idx.size), "frac": round(float(idx.size) / n, 6),
           "drops": drops, "rows_whose_slots_truncate_at_this_lp": truncated,
           "indices": str(out.with_suffix(".u32")), "elapsed_s": round(time.time() - t0, 2)}

    if args.verify_against:
        narrow = Path(args.verify_against)
        nd = [ln for ln in (narrow / "decls.txt").read_text(encoding="utf-8").splitlines() if ln]
        wd = [ln for ln in (shard / "decls.txt").read_text(encoding="utf-8").splitlines() if ln]
        picked = [wd[i] for i in idx.tolist()]
        # Multisets: a name can repeat, so set equality would hide a count difference.
        from collections import Counter
        same = Counter(picked) == Counter(nd)
        doc["verify"] = {"narrow_shard": str(narrow), "n_narrow": len(nd), "n_selected": len(picked),
                         "equal_as_multiset": same,
                         "only_in_selection": sorted((Counter(picked) - Counter(nd)))[:20],
                         "only_in_narrow_build": sorted((Counter(nd) - Counter(picked)))[:20]}
        print(f"  verify vs {narrow.name}: narrow {len(nd)} rows, selection {len(picked)} rows, "
              f"equal={same}")
    out.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    print(f"{doc['n_selected']} of {n} rows ({doc['frac']:.4f}) at {tag}; drops {drops}; "
          f"{truncated} row(s) have a slot this lp truncates -> {out}")
    return 0 if doc.get("verify", {}).get("equal_as_multiset", True) else 1


if __name__ == "__main__":
    raise SystemExit(main())
