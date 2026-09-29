"""c3check: reviewer 05's claim-3 definition, over ALL reference-table declarations vs corpus rows only.
Definition: proof refs with first_piece = 0, to a kernel theorem that is itself a corpus row, never
first-piece-named (statement or proof) in the same declaration."""
import sqlite3, pickle, sys
from collections import defaultdict
sys.path.insert(0, "/data/scmd/scratch/v5c-review/tmp/verify_pointers")
import vplib as L
K = pickle.load(open("/data/scmd/scratch/v5c-review/tmp/verify_pointers/kinds_fp0.pkl", "rb"))
rownames = frozenset(L.reader().decls)
rowords = set(int(x) for x in L.reader().decl_ords())
thm_rows = {c for c, v in K.items() if v[0] == "thm" and c in rownames}
thm_all = {c for c, v in K.items() if v[0] == "thm"}
c = sqlite3.connect("file:/data/scmd/shards/corpus_v5c/atlas.sqlite?mode=ro", uri=True)
fp1 = defaultdict(set)
for d, const in c.execute("select decl_ord, const from ref where first_piece=1"):
    fp1[d].add(const)
cnt = defaultdict(int); decls = defaultdict(set)
for d, const, where in c.execute('select decl_ord, const, "where" from ref where first_piece=0'):
    if where != "proof":
        continue
    if const in thm_rows and const not in fp1.get(d, ()):
        cnt["all_decls"] += 1; decls["all_decls"].add(d)
        if d in rowords:
            cnt["row_decls"] += 1; decls["row_decls"].add(d)
    if const in thm_all and const not in fp1.get(d, ()) and d in rowords:
        cnt["row_decls_any_thm"] += 1; decls["row_decls_any_thm"].add(d)
for k in cnt:
    print(k, cnt[k], len(decls[k]), "%.2f%% of 697,393" % (100 * len(decls[k]) / 697393))
