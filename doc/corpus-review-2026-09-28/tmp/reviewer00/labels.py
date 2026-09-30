"""Flag first-piece refs whose source context looks like a label/pattern position. reviewer00 scratch."""
import json, sqlite3, sys, re
i = int(sys.argv[1])
d = json.load(open(f"/data/scmd/scratch/v5c-review/dossiers/row_{i}.json"))
deps = [s["premise"] for s in d["slots"]]
c = sqlite3.connect("file:/data/scmd/shards/corpus_v5c/atlas.sqlite?mode=ro", uri=True)
refs = c.execute('select const, "where", char_start, char_end, first_piece from ref where decl_ord=?', (d["decl_ord"],)).fetchall()
src = {"statement": d["stmt_source"] or "", "proof": d["proof_source"] or ""}
n = 0
for const, w, a, b, fp in sorted(refs, key=lambda r: (r[1], r[2])):
    s = src[w]; before = s[max(0, a-12):a]; after = s[b:b+8]
    sus = (re.search(r"(\|\s*|case\s+|next\s+|with\s+|⟨[^⟩]*,\s*)$", before) and fp == 1) or \
          (re.match(r"\s*(:=|=>)", after) and fp == 1) or (fp == 1 and re.search(r"(rcases|obtain|rintro)[^\n]*$", s[max(0,a-60):a]))
    if sus:
        n += 1
        print(f"{w[:4]} [{a},{b}) fp={fp} {const:50.50s} ...{before!r}[{s[a:b]}]{after!r}")
print("suspicious:", n)
