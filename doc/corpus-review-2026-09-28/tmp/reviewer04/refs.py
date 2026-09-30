"""Print the .ilean refs (atlas.sqlite ref table) for a dossier row, with source snippets."""
import json, sqlite3, sys
row = int(sys.argv[1])
d = json.load(open(f"/data/scmd/scratch/v5c-review/dossiers/row_{row}.json"))
ordv = d["decl_ord"]
c = sqlite3.connect("file:/data/scmd/shards/corpus_v5c/atlas.sqlite?mode=ro", uri=True)
st, pr = d["stmt_source"] or "", d["proof_source"] or ""
deps = [s["premise"] for s in d["slots"]]
print("decl_ord", ordv, "deps:", len(deps))
rows = list(c.execute('select const, "where", char_start, char_end, first_piece, source from ref where decl_ord=? order by "where" desc, char_start', (ordv,)))
for const, w, s, e, fp, src in rows:
    txt = (st if w == "statement" else pr)[s:e]
    inb = deps.index(const) if const in deps else None
    print(f"{w[:4]} {s:5d}-{e:5d} fp={fp} {src:6s} slot={inb!s:4s} {const:70s} written={txt!r}")
print("n refs", len(rows))
