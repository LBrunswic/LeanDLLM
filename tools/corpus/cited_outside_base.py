"""Audit a shard: premise-universe names its gold proofs still WRITE, rather than point at.

    python tools/corpus/cited_outside_base.py --shard DIR --names T \
        [--prefixes Mathlib.,P2M.,Definitions.,Theorems.] [--deps D] [--sample 20000] \
        [--workers 16] [--out audit.json] [--row-counts counts.npy]

What the model is actually shown: every pointer is replaced by a sentinel, the rest of the proof is
decoded with the tokenizer the shard was built with, and each remaining identifier is resolved in
the row's namespace (`scmd.data.premise_audit.literal_outside_base`). Any shard — v2, v5b, v5c — and
no Lean. The row's library, role, module and `file`-split side come from the shard's own
`atlas.sqlite` when it has one; without it the audit runs coarser (no private class, one group).

`--deps` splits the findings into "no slot at all" and "a slot exists but this occurrence was left
unpointed" (a label-builder matter, not BASE). `--row-counts` writes one uint16 per shard row — the
number of distinct outside-BASE names — for the shard database's `n_literal_outside_base` column.

2026-09-25, node1, whole v5b (prototype of this instrument): 10.0% of rows name a premise outside
BASE by exact full name; the record-level re-resolution, which sees names written under namespaces
and `open`s, puts it at 22.5%. This one is the LOWER bound, and every summary says so.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import random
import sqlite3
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.data import premise_audit as pa        # noqa: E402
from scmd.data.shard import ShardReader          # noqa: E402
from scmd.lean.ambient import NameUniverse       # noqa: E402

_G: dict = {}


def load_context(shard: Path, atlas: Path | None, deps: Path | None, n: int, *,
                 by_name: bool = False, records: Path | None = None,
                 reader: ShardReader | None = None) -> list[pa.RowContext]:
    """One `RowContext` per shard row, positionally — `decls.txt` repeats names, so never by name.

    `by_name` is the NAMED DEGRADATION for a shard with no atlas of its own (a mini build): the
    context is borrowed from another shard's atlas by declaration name, first row wins. Wrong on a
    duplicated name (0.5% of v5b's rows), which is why it is a flag and never a default.

    `records` makes the MODULE exact without an atlas: each row's `decl_ord` (the shard's `prov`)
    is joined to `records.jsonl`, and the module found there overrides the atlas's. A shard built
    with `--deps-by-module` (its manifest says so) then reads each row's OWN deps record, keyed
    (module, name), which is how the build chose its BASE."""
    mods = [""] * n
    groups = ["ALL"] * n
    splits = [-1] * n
    names = (shard / "decls.txt").read_text(encoding="utf-8").split("\n")
    if atlas is not None and atlas.is_file():
        db = sqlite3.connect(f"file:{atlas}?mode=ro", uri=True)
        q = db.execute("SELECT row, decl, library_s, role, module_s, split_file FROM rows")
        if by_name:
            ctx: dict[str, tuple] = {}
            for _row, decl, lib, role, mod, sf in q:
                ctx.setdefault(decl, (mod or "", f"{lib}/{role}"))
            for i in range(n):
                if names[i] in ctx:
                    mods[i], groups[i] = ctx[names[i]]
            if (shard / "splits.json").is_file():
                asg = (json.loads((shard / "splits.json").read_text(encoding="utf-8")) or {}
                       ).get("assignment") or {}
                for i in range(n):
                    a = (asg.get(names[i]) or {}).get("file")
                    splits[i] = -1 if a is None else (0 if a == "train" else 1)
        else:
            for row, _decl, lib, role, mod, sf in q:
                if 0 <= row < n:
                    mods[row], groups[row], splits[row] = mod or "", f"{lib}/{role}", int(sf)
    if records is not None:
        from scmd.tok.corpus import iter_blocks
        ords = reader.decl_ords() if reader is not None else None
        if ords is None:
            raise SystemExit("--records joins rows through `prov`, and this shard carries none")
        row_of = {int(o): i for i, o in enumerate(ords)}
        for d in iter_blocks(records, with_ord=True):
            i = row_of.get(int(d["_decl_ord"]))
            if i is not None:
                mods[i] = str(d.get("module") or "")
    by_module = bool(reader is not None and
                     (reader.manifest.extra or {}).get("deps_by_module"))
    if by_module and records is None and not (atlas is not None and atlas.is_file() and not by_name):
        raise SystemExit("this shard was built --deps-by-module: give --records (or its own atlas) "
                         "so each row's module, and so its deps record, is exact")
    deps_of: dict[str, tuple[str, ...]] = {}
    deps_by_key: dict[tuple[str, str], tuple[str, ...]] = {}
    if deps is not None:
        from scmd.tok.corpus import load_deps, load_deps_by_module
        if by_module:
            deps_by_key = load_deps_by_module(deps)     # the build's own keying (corpus_v5c)
        else:
            deps_of = load_deps(deps)     # the build's own reader: name-keyed, last wins
    return [pa.RowContext(module=mods[i], group=groups[i], split_file=splits[i],
                          deps=(deps_by_key.get((mods[i], names[i]), ()) if by_module
                                else deps_of.get(names[i], ()))) for i in range(n)]


def _work(rows: list[int]) -> list[tuple[int, int, list]]:
    r, tok, u, ctx = _G["reader"], _G["tok"], _G["u"], _G["ctx"]
    out = []
    for i in rows:
        n_ptr, f = pa.audit_row(r, i, tok, u, ctx[i])
        t_ptr, tf = pa.audit_target(r, i, tok, u, ctx[i])
        out.append((i, n_ptr, f, t_ptr, tf))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shard", type=Path, required=True)
    ap.add_argument("--names", type=Path, required=True, help="env-names TSV (name, module, flags)")
    ap.add_argument("--prefixes", default="Mathlib.",
                    help="the premise boundary to audit against; v5: Mathlib.,P2M.,Definitions.,Theorems.")
    ap.add_argument("--atlas", type=Path, help="default: <shard>/atlas.sqlite when present")
    ap.add_argument("--deps", type=Path, help="the deps.jsonl the shard was built from")
    ap.add_argument("--records", type=Path,
                    help="records.jsonl the shard was built from: each row's module is read through "
                         "its decl_ord (exact on duplicated names; needed for a --deps-by-module "
                         "shard without an atlas of its own)")
    ap.add_argument("--atlas-by-name", action="store_true",
                    help="borrow --atlas's context by declaration NAME (a mini build has no atlas "
                         "of its own; wrong on duplicated names, so never the default)")
    ap.add_argument("--refused", type=Path,
                    help="deps_patch.py's `<out>.refused.jsonl`: count rows that still spell a "
                         "constant the patch REFUSED (the residual a patch cannot remove)")
    ap.add_argument("--sample", type=int, default=0, help="audit a seeded draw of N rows (0 = all)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--workers", type=int, default=min(16, os.cpu_count() or 1))
    ap.add_argument("--out", type=Path)
    ap.add_argument("--row-counts", type=Path, help="write per-row distinct outside-BASE counts (.npy)")
    a = ap.parse_args()
    t0 = time.time()
    prefixes = tuple(p if p.endswith(".") else p + "." for p in a.prefixes.split(",") if p)
    reader = ShardReader(a.shard, check_geometry=False)
    from scmd.tok.pure import PureTokenizer
    key = pa.tokenizer_key_for(reader.manifest.tokenizer_id)
    _G.update(reader=reader, tok=PureTokenizer.from_artifact(key),
              u=NameUniverse.load(a.names, premise_prefixes=prefixes))
    n = len(reader)
    atlas = a.atlas or (a.shard / "atlas.sqlite")
    _G["ctx"] = load_context(a.shard, atlas, a.deps, n, by_name=a.atlas_by_name,
                             records=a.records, reader=reader)
    rows = list(range(n))
    if a.sample and a.sample < n:
        rows = sorted(random.Random(a.seed).sample(rows, a.sample))
    chunks = [rows[j:j + 1000] for j in range(0, len(rows), 1000)]
    audit = pa.ShardAudit()
    refused: dict[str, set[str]] = {}
    if a.refused:
        with a.refused.open(encoding="utf-8") as fh:
            for line in fh:
                r = json.loads(line)
                refused.setdefault(r["n"], set()).update(r["refused"])
    n_rows_refused = 0
    counts = None
    if a.row_counts:
        import numpy as np
        counts = np.zeros(n, dtype=np.uint16)
    with mp.get_context("fork").Pool(a.workers) as pool:
        for res in pool.imap_unordered(_work, chunks):
            for i, n_ptr, f, t_ptr, tf in res:
                audit.add(_G["ctx"][i], n_ptr, f)
                audit.add_target(_G["ctx"][i], t_ptr, tf)
                if refused:
                    mine = refused.get(reader.decls[i], set())
                    hit = {x.name for x in f if not x.in_base and x.name in mine}
                    n_rows_refused += bool(hit)
                if counts is not None:
                    counts[i] = min(65535, len({x.name for x in f if not x.in_base}))
    summ = {"shard": str(a.shard), "corpus_id": reader.manifest.corpus_id, "tokenizer": key,
            "prefixes": list(prefixes), "names": str(a.names), "deps": str(a.deps or ""),
            "atlas": str(atlas) if atlas.is_file() else "", "n_rows": n, "n_audited": len(rows),
            "sample_seed": a.seed if a.sample else None, **audit.summary(),
            "rows_spelling_a_refused_constant": n_rows_refused if a.refused else None,
            "elapsed_s": round(time.time() - t0, 1)}
    if a.out:
        a.out.write_text(json.dumps(summ, indent=1, ensure_ascii=False))
    if counts is not None:
        import numpy as np
        np.save(a.row_counts, counts)
    for g, c in sorted(summ["groups"].items()):
        print(f"{g:24s} rows={c['rows']:7d} outside={c['frac_rows_outside']:.3f} "
              f"flt_boundary={c['frac_rows_flt_boundary']:.3f} "
              f"in_base_unpointed={c['frac_rows_in_base_unpointed']:.3f} "
              f"target_outside={c['frac_rows_target_outside']:.3f} "
              f"target_unpointed={c['frac_rows_target_in_base_unpointed']:.3f} "
              + " ".join(f"{k[5:]}={v:.3f}" for k, v in sorted(c.items()) if k.startswith("frac_rows:")))
    print("test exposure:", summ["test_exposure"])
    if a.refused:
        print("rows spelling a patch-refused constant:", n_rows_refused)
    return 0


if __name__ == "__main__":
    sys.exit(main())
