"""Rebuild the expected target from stmt_source + .ilean first-piece statement refs to deps, and diff
it against the dossier's target model view (pointers normalised to ⟦P⟧)."""
import json, re, sqlite3, sys, difflib
sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
from scmd.data.premise import from_source_with_map
row = int(sys.argv[1])
d = json.load(open(f"/data/scmd/scratch/v5c-review/dossiers/row_{row}.json"))
deps = [s["premise"] for s in d["slots"]]
st = d["stmt_source"]
text, m = from_source_with_map(d["decl"], st)
c = sqlite3.connect("file:/data/scmd/shards/corpus_v5c/atlas.sqlite?mode=ro", uri=True)
refs = c.execute('select const, char_start, char_end from ref where decl_ord=? and "where"="statement" and first_piece=1 order by char_start desc', (d["decl_ord"],)).fetchall()
t = text
for const, s, e in refs:
    if const not in deps: continue
    a, b = m[s], m[e - 1] + 1 if m[e - 1] >= 0 else -1
    if a < 0 or b < 0: print("unmapped ref", const, s, e); continue
    if t.startswith("_root_.", a): a += len("_root_.")
    t = t[:a] + "⟦P⟧" + t[b:]
view = re.sub(r"⟦P\d+⟧", "⟦P⟧", d["target_model_view"])
print("IDENTICAL" if t == view else "DIFFERENT")
if t != view:
    for l in difflib.unified_diff(t.split(" "), view.split(" "), lineterm="", n=2): print(l)
