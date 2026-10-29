"""For one dossier row: every .ilean reference (atlas.sqlite `ref`) with its written text, the
first-piece flag, and whether the constant is a BASE slot. Read-only."""
import json
import sqlite3
import sys

row = int(sys.argv[1])
d = json.load(open(f"/data/scmd/scratch/v5c-review/dossiers/row_{row}.json"))
deps = [s["premise"] for s in d["slots"]]
idx = {n: j for j, n in enumerate(deps)}
c = sqlite3.connect("file:/data/scmd/shards/corpus_v5c/atlas.sqlite?mode=ro", uri=True)
refs = list(c.execute('select const,"where",char_start,char_end,first_piece,source from ref '
                      'where decl_ord=? order by "where" desc, char_start', (d["decl_ord"],)))
src = {"statement": d["stmt_source"] or "", "proof": d["proof_source"] or ""}
print(f"row {row} decl_ord {d['decl_ord']} {d['decl']}  n_refs {len(refs)}  n_deps {len(deps)}")
outside_first, field = [], []
for const, where, s, e, fp, source in refs:
    txt = src[where][s:e]
    j = idx.get(const)
    tag = f"P{j}" if j is not None else "--"
    print(f"  {where[:4]} [{s:5d},{e:5d}) fp={fp} {tag:>4} {const:60s} written={txt!r}")
    if j is None and fp:
        outside_first.append((where, const, txt))
    if not fp:
        field.append((where, const, txt, j))
print("FIRST-PIECE refs NOT in BASE:", outside_first)
print("NON-first-piece refs (field notation / labels):", [(w, cst, t, ('P%d' % j if j is not None else '--')) for w, cst, t, j in field])
referenced = {r[0] for r in refs}
print("deps never referenced by any .ilean ref:", [n for n in deps if n not in referenced])
