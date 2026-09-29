"""Print, for a dossier row, the .ilean references of its declaration with the source text they cover.

usage: python refs.py <row> [<row> ...]
Read-only: opens atlas.sqlite in ro mode and reads the dossier json.
"""
import json
import sqlite3
import sys

DOSS = "/data/scmd/scratch/v5c-review/dossiers"
DB = "file:/data/scmd/shards/corpus_v5c/atlas.sqlite?mode=ro"

c = sqlite3.connect(DB, uri=True)
for arg in sys.argv[1:]:
    d = json.load(open(f"{DOSS}/row_{arg}.json"))
    deps = [s["premise"] for s in d["slots"]]
    stmt = d["stmt_source"] or ""
    prf = d["proof_source"] or ""
    print(f"=== row {arg} {d['decl']} decl_ord={d['decl_ord']}")
    rows = list(c.execute('select const, "where", char_start, char_end, first_piece, source from ref '
                          'where decl_ord=? order by "where" desc, char_start', (d["decl_ord"],)))
    for const, where, s0, e0, fp, src in rows:
        text = (stmt if where == "statement" else prf)[s0:e0]
        slot = deps.index(const) if const in deps else None
        print(f"  {where:9s} [{s0:5d},{e0:5d}) fp={fp} {src:5s} {text!r:40s} -> {const}"
              f"   {'slot ' + str(slot) if slot is not None else 'NOT IN BASE'}")
    print(f"  ({len(rows)} refs)")
