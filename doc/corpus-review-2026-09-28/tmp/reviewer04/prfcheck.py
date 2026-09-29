"""Rebuild the expected proof from proof_source + .ilean first-piece proof refs to deps; diff against the
dossier's proof model view (pointers normalised)."""
import json, re, sqlite3, sys, difflib
row = int(sys.argv[1])
d = json.load(open(f"/data/scmd/scratch/v5c-review/dossiers/row_{row}.json"))
deps = [s["premise"] for s in d["slots"]]
pr = d["proof_source"]
c = sqlite3.connect("file:/data/scmd/shards/corpus_v5c/atlas.sqlite?mode=ro", uri=True)
refs = c.execute('select const, char_start, char_end from ref where decl_ord=? and "where"="proof" and first_piece=1 order by char_start desc', (d["decl_ord"],)).fetchall()
t = pr; done = set()
for const, s, e in refs:
    if const not in deps or (s, e) in done: continue
    if t[s:s+1] == "@": continue  # the @-form duplicate; the _root_ form at s+1 is handled
    if t.startswith("_root_.", s): s += len("_root_.")
    t = t[:s] + "⟦P⟧" + t[e:]; done.add((s, e))
view = re.sub(r"⟦P\d+⟧", "⟦P⟧", d["proof_model_view"])
print("IDENTICAL" if t == view else "DIFFERENT")
if t != view:
    for l in difflib.unified_diff(t.split("\n"), view.split("\n"), lineterm="", n=0): print(l)
