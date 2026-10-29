"""Per-row geometry metrics for a shard — the sidecar that makes a corpus filterable.

Every quantity a geometry decision turns on is already implied by the shard's ragged offsets, and
reading them costs one pass over five small `.off` files rather than a pass over the 300 MB of
token arrays. This writes them once, as a columnar `metrics.u16` + a `metrics.json` schema, so any
consumer — a filter, a tokenizer experiment, an architecture screen — can select rows by predicate
without touching the corpus itself or rebuilding it.

Columns, one `uint16` each, in `decls.txt` order:

  target_len        tokens in the TARGET statement (the `lt` budget)
  proof_len         tokens in the proof (the `ly` budget)
  n_premises        BASE slots the row carries (the `k_max` budget)
  max_premise_len   longest slot REST, in tokens (the `lp - name_lp` budget)
  sum_premise_len   every slot REST summed — what packing would cost
  n_spans           tactic spans, 0 when the row carries none

`max_premise_len` is the length AFTER the build's own prefix truncation, which is the honest
figure: it answers "would a narrower `lp` have truncated this row" (`max_premise_len > lp -
name_lp`) and never claims to know how long a premise the build already cut used to be. A row
built at a WIDE `lp` carries untruncated lengths, which is exactly why the wide build is the one
to measure from.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.common.ids import sha256_file                                    # noqa: E402
from scmd.data.atlas import METRICS_U16_COLUMNS as COLUMNS                 # noqa: E402

U16_MAX = 65535
#: The pointer columns are free but need one pass over `proof.u16` rather than over the offsets.
_PTR_COLUMNS = ("n_prem_uses", "n_prem_uses_distinct", "n_gold_unpointed")


def _distinct_slots(off, ids, V, n, np):
    """Distinct pointed-at slots per row of one ragged array (pointers are `>= V`)."""
    isptr = ids >= V
    where = np.flatnonzero(isptr)
    slots = ids[where] - V
    rowof = np.searchsorted(off, where, side="right") - 1
    return where, slots, rowof


def _gold_pointed(r, n, np):
    """Distinct slots pointed at by the proof OR the target, per row (corpus_v5c, ruling 2).

    On a target-pointer shard a slot only the statement names is pointed in the TARGET, so a gold
    slot is unpointed only if neither array points at it. Exactly the proof's own count on every
    older shard, whose target carries no pointer."""
    V = int(r.manifest.geometry.vocab_size)
    rows, slots = [], []
    for arr in ("proof", "target"):
        off = np.asarray(r._o[arr], dtype=np.int64)
        ids = np.asarray(r._a[arr], dtype=np.int64)
        _w, sl, ro = _distinct_slots(off, ids, V, n, np)
        rows.append(ro)
        slots.append(sl)
    ro, sl = np.concatenate(rows), np.concatenate(slots)
    out = np.zeros(n, dtype=np.int64)
    if ro.size:
        order = np.lexsort((sl, ro))
        rs, ss = ro[order], sl[order]
        first = np.ones(rs.size, dtype=bool)
        first[1:] = (rs[1:] != rs[:-1]) | (ss[1:] != ss[:-1])
        np.add.at(out, rs[first], 1)
    return out


def _pointer_columns(r, n, np):
    """`n_prem_uses`, `n_prem_uses_distinct`, `n_gold_unpointed` in one vectorised pass.

    A label `>= vocab_size` is a pointer and decodes to `dep index = t - vocab_size`. The repeated
    and the distinct counts are different questions — a proof citing one premise five times uses it
    five times and supervises one slot — so both ship, and the unpointed count is what is left of
    the gold set after the distinct ones are taken out.
    """
    V = int(r.manifest.geometry.vocab_size)
    off = np.asarray(r._o["proof"], dtype=np.int64)
    ids = np.asarray(r._a["proof"], dtype=np.int64)
    isptr = (ids >= V).astype(np.int64)
    cs = np.concatenate(([0], np.cumsum(isptr)))
    uses = cs[off[1:]] - cs[off[:-1]]
    # Distinct is not vectorisable by a cumulative sum, but only the pointer positions matter and
    # they are ~1% of the stream, so the loop runs over those rather than over every token.
    where = np.flatnonzero(isptr)
    slots = ids[where] - V
    rowof = np.searchsorted(off, where, side="right") - 1
    distinct = np.zeros(n, dtype=np.int64)
    if where.size:
        order = np.lexsort((slots, rowof))
        rs, ss = rowof[order], slots[order]
        first = np.ones(rs.size, dtype=bool)
        first[1:] = (rs[1:] != rs[:-1]) | (ss[1:] != ss[:-1])
        np.add.at(distinct, rs[first], 1)
    return uses, distinct


def _load_atlas(d, np, json, Path):
    """The per-declaration atlas, plus its tables. Refuses a pairing it cannot justify."""
    d = Path(d)
    z = np.load(d / "atlas.npz")
    cols = {k: z[k] for k in z.files}
    names = (d / "names.txt").read_text(encoding="utf-8").splitlines()
    tabs = json.loads((d / "tables.json").read_text(encoding="utf-8"))
    meta = json.loads((d / "META.json").read_text(encoding="utf-8"))
    return cols, names, tabs, meta


def _write_refs(con, occ_path, acols, anames, atabs) -> tuple[int, int]:
    """The `ref` table: `(module, full_name)` -> `decl_ord` through the atlas's own columns (unique
    within a module's environment), then every proof and statement reference of that declaration.
    A line whose declaration the atlas does not hold is counted, not guessed at."""
    from scmd.data.corpus_db import write_ref_table
    modtab = atabs.get("module") or []
    key = {}
    for i, nm in enumerate(anames):
        mi = int(acols["module"][i])
        key[(modtab[mi] if 0 <= mi < len(modtab) else "", nm)] = int(acols["decl_ord"][i])
    miss = [0]

    def rows():
        with occ_path.open(encoding="utf-8") as fh:
            for line in fh:
                r = json.loads(line)
                d = key.get((r["mod"], r["n"]))
                if d is None:
                    miss[0] += 1
                    continue
                skip = set(r.get("proof_cont") or ()) | set(r.get("proof_label") or ())
                for i, (a, b, c) in enumerate(r.get("refs") or ()):
                    yield (d, c, "proof", int(a), int(b), int(i not in skip), "ilean")
                s_skip = set(r.get("stmt_cont") or ())
                # statement refs in RAW stmt_source coordinates, with their own first-piece flags
                for i, (a, b, c) in enumerate(r.get("stmt_refs_raw") or ()):
                    yield (d, c, "statement", int(a), int(b), int(i not in s_skip), "ilean")

    n = write_ref_table(con, rows())
    return n, miss[0]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shard", required=True, help="shard directory (manifest.json and the arrays)")
    ap.add_argument("--out", default="", help="default: <shard>/metrics.u16 + metrics.json")
    ap.add_argument("--atlas", default="",
                    help="a corpus_atlas.py output directory; joins its per-DECLARATION columns "
                         "onto this shard's rows and writes atlas.npz + atlas.json beside the "
                         "sidecar. Without it only the free shard-derived columns are written.")
    ap.add_argument("--join", default="exact", choices=("exact", "name"),
                    help="`exact` uses the shard's own `prov` ordinals and refuses without them; "
                         "`name` is the NAMED DEGRADATION for a pre-prov shard and is wrong on "
                         "every duplicated name (995 of them over 3,100 rows on corpus_v5b)")
    ap.add_argument("--literal-counts", default="",
                    help="`cited_outside_base.py --row-counts` output (.npy, one uint16 per shard "
                         "row): joined as `n_literal_outside_base`. Without it the column is -1")
    ap.add_argument("--refs", default="",
                    help="occurrences.jsonl (tools/corpus/ilean_occurrences.py): with --export "
                         "sqlite, write the documented `ref` table — every resolved reference, keyed "
                         "by decl_ord (corpus_v5c, Article 12)")
    ap.add_argument("--export", default="none", choices=("none", "sqlite", "csv"),
                    help="ad-hoc query surface beside the arrays")
    args = ap.parse_args()

    import numpy as np

    from scmd.data.shard import ShardReader

    t0 = time.time()
    shard = Path(args.shard)
    # `check_geometry=False` ON PURPOSE, and it is safe for exactly this reader: every slice here
    # is OFFSET-driven (`.off` files), so nothing in this tool reads the checkout's LP/LT/LY. The
    # guard exists for a consumer that ASSEMBLES at the constants — S6 moved `Lp` 32 -> 64 and a
    # reader took 32 tokens of a 64-token slot — and that consumer is the training path, which
    # constructs its own reader and still gets the refusal. A wide shard has to be measurable by
    # the checkout that built it or the v5b release cannot exist.
    r = ShardReader(shard, check_geometry=False)
    n = len(r)
    off = {k: np.asarray(r._o[k], dtype=np.int64)
           for k in ("target", "proof", "premise", "premise_len")}
    cols = {c: np.zeros(n, dtype=np.uint16) for c in COLUMNS}
    cols["target_len"][:] = np.minimum(np.diff(off["target"]), U16_MAX)
    cols["proof_len"][:] = np.minimum(np.diff(off["proof"]), U16_MAX)
    cols["n_premises"][:] = np.minimum(np.diff(off["premise_len"]), U16_MAX)
    cols["sum_premise_len"][:] = np.minimum(np.diff(off["premise"]), U16_MAX)
    lens = np.asarray(r._a["premise_len"], dtype=np.int64)
    starts, ends = off["premise_len"][:-1], off["premise_len"][1:]
    # np.maximum.reduceat skips empty groups, so the rows with no premise are filled explicitly
    nonempty = ends > starts
    if nonempty.any():
        red = np.maximum.reduceat(lens, starts[nonempty])
        cols["max_premise_len"][nonempty] = np.minimum(red, U16_MAX)
    if r.has_spans:
        so = np.asarray(r._o["spans"], dtype=np.int64)
        cols["n_spans"][:] = np.minimum(np.diff(so) // 2, U16_MAX)

    uses, distinct = _pointer_columns(r, n, np)
    cols["n_prem_uses"][:] = np.minimum(uses, U16_MAX)
    cols["n_prem_uses_distinct"][:] = np.minimum(distinct, U16_MAX)
    # unpointed = gold slots neither the proof nor the target points at (`_gold_pointed`)
    cols["n_gold_unpointed"][:] = np.minimum(
        np.maximum(np.diff(off["premise_len"]) - _gold_pointed(r, n, np), 0), U16_MAX)

    out = Path(args.out) if args.out else shard / "metrics.u16"
    np.stack([cols[c] for c in COLUMNS], axis=1).astype("<u2").tofile(out)
    man = json.loads((shard / "manifest.json").read_text(encoding="utf-8"))
    decls_sha = sha256_file(shard / "decls.txt")
    geom = man.get("geometry") or {}
    meta = {"schema": "shard-metrics-v2", "columns": list(COLUMNS), "dtype": "<u2", "n_rows": n,
            "order": "decls.txt", "corpus_id": man.get("corpus_id"),
            "decls_sha256": decls_sha,
            "geometry": geom, "shard": str(shard),
            "truncated_at": {"premise_rest": geom.get("lp", 0) - geom.get("name_lp", 0)},
            "atlas": "atlas.npz" if args.atlas else None,
            "elapsed_s": round(time.time() - t0, 1)}
    (out.with_suffix(".json")).write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    pct = {c: [int(np.percentile(cols[c], q)) for q in (50, 90, 99, 100)] for c in COLUMNS}
    print(f"{n} rows -> {out} ({out.stat().st_size / 1e6:.1f} MB), {meta['elapsed_s']}s")
    for c in COLUMNS:
        print(f"  {c:22} p50 {pct[c][0]:6} p90 {pct[c][1]:6} p99 {pct[c][2]:6} max {pct[c][3]:6}")

    if not args.atlas:
        return 0

    # ── the join ──────────────────────────────────────────────────────────────────────────────
    acols, anames, atabs, ameta = _load_atlas(args.atlas, np, json, Path)
    want = man.get("extra", {}).get("records_sha")
    got = (ameta.get("records") or {}).get("sha256")
    if want and got and not str(got).startswith(str(want)[:16]) \
            and not str(want).startswith(str(got)[:16]):
        raise SystemExit(
            f"REFUSED: this atlas was written over records {got[:16]} and the shard was built from "
            f"{want[:16]}. They are different files, so no row correspondence between them means "
            "anything. Re-run corpus_atlas.py over the shard's own records.jsonl.")

    join_mode = np.full(n, -1, dtype=np.int8)
    src = np.full(n, -1, dtype=np.int64)
    if args.join == "exact":
        ords = r.decl_ords()
        if ords is None:
            raise SystemExit(
                "REFUSED: --join exact needs the shard's `prov` array and this shard has none. "
                "Rebuild it with a build that emits declaration ordinals, or pass --join name and "
                "accept that every duplicated name is attributed to its FIRST declaration.")
        adecl = acols["decl_ord"]
        pos = np.full(int(adecl.max()) + 2, -1, dtype=np.int64)
        pos[adecl] = np.arange(len(adecl), dtype=np.int64)
        inb = ords < pos.size
        src[inb] = pos[ords[inb]]
        join_mode[src >= 0] = 0
    else:
        by_name: dict[str, list[int]] = {}
        for i, nm in enumerate(anames):
            by_name.setdefault(nm, []).append(i)
        for i, nm in enumerate(r.decls):
            hit = by_name.get(nm)
            if not hit:
                continue
            src[i] = hit[0]
            join_mode[i] = 1 if len(hit) == 1 else 2

    # THE WITNESS. A join that cannot be checked is a guess: every joined row must carry the name
    # `decls.txt` carries at that position, and it is free to check all of them.
    ok = src >= 0
    mism = int(sum(1 for i in np.flatnonzero(ok) if anames[int(src[i])] != r.decls[i]))
    n_unjoined = int((~ok).sum())

    joined = {}
    for name in acols:
        if name == "decl_ord":
            continue
        a = acols[name]
        v = np.full(n, -1, dtype=a.dtype if a.dtype.kind == "i" else np.int64)
        v[ok] = a[src[ok]]
        joined[name] = v
    joined["join_mode"] = join_mode
    joined["atlas_row"] = src
    # corpus_v5c: the shard-level audit, computed by a tool that needs a name table and the
    # tokenizer (which this one does not), so it arrives as an input. -1, never 0, when absent.
    lit = np.full(n, -1, dtype=np.int64)
    if args.literal_counts:
        lc = np.load(args.literal_counts)
        if lc.shape != (n,):
            raise SystemExit(f"REFUSED: --literal-counts has shape {lc.shape}, the shard {n} rows")
        lit[:] = lc.astype(np.int64)
    joined["n_literal_outside_base"] = lit
    for c in COLUMNS:
        joined[c] = cols[c].astype(np.int64)

    # Duplicate-name diagnostics travel as columns: the 3,100 rows are a STRATUM, not noise.
    seen: dict[str, int] = {}
    rank = np.zeros(n, dtype=np.int32)
    for i, nm in enumerate(r.decls):
        rank[i] = seen.get(nm, 0)
        seen[nm] = rank[i] + 1
    total = {nm: c for nm, c in seen.items()}
    joined["row_dup_rank"] = rank
    joined["n_rows_same_name"] = np.asarray([total[nm] for nm in r.decls], dtype=np.int32)

    # The splits, so a composition study cannot accidentally read across the hold-out.
    sp = shard / "splits.json"
    if sp.is_file():
        asg = (json.loads(sp.read_text(encoding="utf-8")) or {}).get("assignment") or {}
        for s_name in ("file", "temporal", "novel_premises"):
            v = np.full(n, -1, dtype=np.int8)
            for i, nm in enumerate(r.decls):
                a = asg.get(nm)
                if a and s_name in a:
                    v[i] = 0 if a[s_name] == "train" else 1
            joined[f"split_{s_name}"] = v

    aout = out.parent / "atlas.npz"
    np.savez_compressed(aout, **joined)
    ajson = {
        "schema": "shard-atlas-v1", "atlas_version": ameta.get("atlas_version"),
        "n_rows": n, "order": "decls.txt", "corpus_id": man.get("corpus_id"),
        "decls_sha256": decls_sha, "records_sha": want, "deps_sha": man.get("extra", {}).get("deps_sha"),
        "geometry": geom, "k_max_at_build": geom.get("k_max"),
        "join": {"mode": args.join, "n_exact": int((join_mode == 0).sum()),
                 "n_name_unique": int((join_mode == 1).sum()),
                 "n_name_ambiguous": int((join_mode == 2).sum()),
                 "n_unjoined": n_unjoined, "name_witness_mismatches": mism},
        "columns": sorted(joined),
        "tables": {k: v for k, v in atabs.items() if k != "columns"},
        # NOT A COLUMN, DELIBERATELY. There is no complexity metric in this project, and a weighting
        # invented here would be a threshold fitted to the corpus it then describes. The components
        # ship; whoever needs an index combines them and says which combination they chose.
        "complexity_index": None,
        # Also not a column: the assembled BASE is `k_max` slots of which `n_premises` are gold, and
        # distractors are drawn per EPOCH and never stored. Its size is a property of the run.
        "absent": {"n_base_assembled": "assembly-time, not row-time — distractors are drawn per "
                                       "epoch; the assembled BASE size is the run's k_max"},
        "elapsed_s": round(time.time() - t0, 1)}
    (out.parent / "atlas.json").write_text(json.dumps(ajson, indent=1) + "\n", encoding="utf-8")
    print(f"join: mode={args.join} exact={ajson['join']['n_exact']} "
          f"name_unique={ajson['join']['n_name_unique']} "
          f"ambiguous={ajson['join']['n_name_ambiguous']} unjoined={n_unjoined} "
          f"name-witness mismatches={mism}")
    if mism:
        raise SystemExit(f"REFUSED: {mism} joined rows carry a different name than decls.txt. The "
                         "atlas and the shard are not the pair they claim to be.")
    print(f"{n} rows x {len(joined)} columns -> {aout} ({aout.stat().st_size / 1e6:.1f} MB)")

    if args.export == "sqlite":
        import sqlite3
        dbp = out.parent / "atlas.sqlite"
        if dbp.exists():
            dbp.unlink()
        names_of = {k: atabs.get(k) for k in ("library", "module", "keyword", "theory", "topic",
                                              "subject", "solution_key")}
        con = sqlite3.connect(dbp)
        keys = sorted(joined)
        con.execute("CREATE TABLE rows (row INTEGER PRIMARY KEY, decl TEXT, "
                    + ", ".join(f'"{k}" INTEGER' for k in keys)
                    + ", " + ", ".join(f'"{k}_s" TEXT' for k in names_of if names_of[k]) + ")")
        cl = [joined[k] for k in keys]
        strs = [(k, names_of[k]) for k in names_of if names_of[k]]
        con.executemany(
            f"INSERT INTO rows VALUES ({', '.join('?' * (2 + len(keys) + len(strs)))})",
            ((i, r.decls[i], *[int(c[i]) for c in cl],
              *[(tab[int(joined[k][i])] if 0 <= int(joined[k][i]) < len(tab) else None)
                for k, tab in strs])
             for i in range(n)))
        for k in ("role", "subject", "library", "is_standalone", "split_file"):
            if k in keys:
                con.execute(f'CREATE INDEX ix_{k} ON rows("{k}")')
        con.commit()
        # The file documents itself: every column, code, dictionary and the provenance, as tables
        # (`scmd.data.corpus_db`). A column the module does not document is refused there.
        from scmd.data.corpus_db import write_doc_tables
        import subprocess
        here = Path(__file__).resolve().parent
        head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                              cwd=here).stdout.strip()
        dirty = bool(subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"],
                                    capture_output=True, text=True, cwd=here).stdout.strip())
        write_doc_tables(
            con, columns=[(r_[1], r_[2]) for r_ in con.execute("PRAGMA table_info(rows)")],
            tables={k: v for k, v in names_of.items() if v},
            meta={"schema": ajson["schema"], "atlas_version": ajson["atlas_version"],
                  "n_rows": n, "corpus_id": ajson["corpus_id"],
                  "tokenizer_id": man.get("tokenizer_id"), "geometry": geom,
                  "decls_sha256": decls_sha, "records_sha": want, "deps_sha": ajson["deps_sha"],
                  "join": ajson["join"], "shard": str(shard), "atlas_dir": str(args.atlas),
                  "splits": "splits.json" if (shard / "splits.json").is_file() else None,
                  "complexity_index": None, "absent": ajson["absent"],
                  "written_by": "tools/corpus/shard_metrics.py", "git_head": head or None, "git_dirty": dirty,
                  "exported_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
        if args.refs:
            n_ref, n_miss = _write_refs(con, Path(args.refs), acols, anames, atabs)
            print(f"ref: {n_ref} references; {n_miss} occurrences lines with no atlas row",
                  flush=True)
        con.close()
        print(f"export: {dbp} ({dbp.stat().st_size / 1e6:.1f} MB)")
    elif args.export == "csv":
        import gzip
        keys = sorted(joined)
        cp = out.parent / "atlas.csv.gz"
        with gzip.open(cp, "wt", encoding="utf-8") as fh:
            fh.write("row,decl," + ",".join(keys) + "\n")
            for i in range(n):
                fh.write(f'{i},"{r.decls[i]}",'
                         + ",".join(str(int(joined[k][i])) for k in keys) + "\n")
        print(f"export: {cp} ({cp.stat().st_size / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
