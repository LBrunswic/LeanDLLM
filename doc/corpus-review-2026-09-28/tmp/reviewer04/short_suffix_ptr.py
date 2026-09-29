"""Quantify pointers placed by the TEXT fallback on short-suffix deps (e.g. `Valued.v` matched on a
local `v`): per row, proof pointers to a dep whose last component is <= 2 chars, minus the .ilean
proof references (first_piece=1) to that dep. Excess > 0 = pointers with no elaborator reference."""
import json, sqlite3, sys, collections
import numpy as np
sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
from scmd.data.shard import ShardReader
SH = "/data/scmd/shards/corpus_v5c"
want = {}
with open("/data/scmd/data/v5c/deps_ilean_v5c.jsonl", encoding="utf-8") as fh:
    for line in fh:
        rec = json.loads(line)
        mod = rec.get("module") or ""
        for r in rec.get("decls") or ():
            deps = r.get("deps") or ()
            hit = [(j, d) for j, d in enumerate(deps) if "." in d and len(d.rsplit(".", 1)[1]) <= 2]
            if hit:
                want[(str(r.get("module") or mod), r["full_name"])] = hit
print("decl keys with short-suffix deps:", len(want), flush=True)
atlas = json.load(open(f"{SH}/atlas.json")); z = np.load(f"{SH}/atlas.npz")
modtab = atlas["tables"]["module"]; mods = z["module"]
names = open(f"{SH}/decls.txt", encoding="utf-8").read().split("\n")
rd = ShardReader(SH, check_geometry=False); V = rd.manifest.geometry.vocab_size
ords = rd.decl_ords()
c = sqlite3.connect(f"file:{SH}/atlas.sqlite?mode=ro", uri=True)
tot = collections.Counter(); rows_excess = collections.Counter(); examples = collections.defaultdict(list)
n_rows = 0
for i in range(len(ords)):
    key = (modtab[int(mods[i])], names[i])
    hit = want.get(key)
    if not hit:
        continue
    n_rows += 1
    proof = rd.example(i)["proof"]
    for j, d in hit:
        npt = int(np.sum(np.asarray(proof, dtype=np.int64) == V + j))
        nref = c.execute('select count(*) from ref where decl_ord=? and const=? and "where"=? and first_piece=1',
                         (int(ords[i]), d, "proof")).fetchone()[0]
        tot[(d, "ptr")] += npt; tot[(d, "ref")] += nref
        if npt > nref:
            rows_excess[d] += 1
            if len(examples[d]) < 5:
                examples[d].append((i, names[i], npt, nref))
print("rows scanned:", n_rows)
for d, k in rows_excess.most_common(25):
    print(f"{d:40s} rows_with_excess={k:6d} ptr={tot[(d,'ptr')]:6d} ref={tot[(d,'ref')]:6d} eg={examples[d][:3]}")
