"""Which premises render to an EMPTY slot (0 tokens) in corpus_v5c, and how many rows cite each."""
import json, collections
import numpy as np
SH = "/data/scmd/shards/corpus_v5c"
L = np.memmap(f"{SH}/premise_len.u16", dtype=np.uint16, mode="r")
O = np.fromfile(f"{SH}/premise_len.off", dtype=np.int64)
row_of = np.repeat(np.arange(len(O) - 1), np.diff(O))
zi = np.flatnonzero(L == 0)
need = collections.defaultdict(list)
for k in zi:
    r = int(row_of[k]); need[r].append(int(k - O[r]))
atlas = json.load(open(f"{SH}/atlas.json")); z = np.load(f"{SH}/atlas.npz")
modtab = atlas["tables"]["module"]; mods = z["module"]
names = open(f"{SH}/decls.txt", encoding="utf-8").read().split("\n")
key2row = {(modtab[int(mods[r])], names[r]): r for r in need}
cnt = collections.Counter()
with open("/data/scmd/data/v5c/deps_ilean_v5c.jsonl", encoding="utf-8") as fh:
    for line in fh:
        rec = json.loads(line); mod = rec.get("module") or ""
        for d in rec.get("decls") or ():
            k = (str(d.get("module") or mod), d["full_name"])
            r = key2row.get(k)
            if r is None: continue
            deps = d.get("deps") or []
            for j in need[r]:
                cnt[deps[j] if j < len(deps) else "?"] += 1
print("distinct premises rendering empty:", len(cnt), "total empty slots:", sum(cnt.values()))
for n, c in cnt.most_common(40): print(f"{c:7d}  {n}")
