"""For a dossier row: list its .ilean refs with the source text they cover, and whether in deps. reviewer00."""
import json, sqlite3, sys
i = int(sys.argv[1])
d = json.load(open(f"/data/scmd/scratch/v5c-review/dossiers/row_{i}.json"))
deps = [s["premise"] for s in d["slots"]]
c = sqlite3.connect("file:/data/scmd/shards/corpus_v5c/atlas.sqlite?mode=ro", uri=True)
rows = c.execute('select const, "where", char_start, char_end, first_piece, source from ref where decl_ord=? order by "where" desc, char_start', (d["decl_ord"],)).fetchall()
src = {"statement": d["stmt_source"] or "", "proof": d["proof_source"] or ""}
print(f"row {i} {d['decl']} ord {d['decl_ord']} deps {len(deps)} refs {len(rows)}")
seen = set()
for const, w, a, b, fp, so in rows:
    txt = src[w][a:b]
    j = deps.index(const) if const in deps else None
    seen.add(const)
    print(f"  {w[:4]} [{a:5d},{b:5d}) fp={fp} {'slot '+str(j) if j is not None else 'NOT-IN-BASE':12s} {const:60s} src={txt!r}")
extra = [(j, n) for j, n in enumerate(deps) if n not in seen]
print("deps with no ref row:", extra)
