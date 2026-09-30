"""How many of the build's 47,040 cross-library near-duplicate statement pairs are a Theorems shim and
its OWN P2M solution (the same statement twice by construction)? Uses the build's own `target_text`,
`shingles`, `jaccard` and threshold, on the build's own name-keyed statement map (last block wins)."""
import json, pickle, sys
import numpy as np
sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
from scmd.data.build import target_text  # noqa: E402
from scmd.data.splits import jaccard, shingles  # noqa: E402
from scmd.data.shard import ShardReader  # noqa: E402

SH = "/data/scmd/shards/corpus_v5c"
r = ShardReader(SH, check_geometry=False)
names_emitted = set(r.decls)
at = json.load(open(f"{SH}/atlas.json")); z = np.load(f"{SH}/atlas.npz")
keys = at["tables"]["solution_key"]
shim_names, sol_names = {}, {}
for i in np.where(z["role"] == 3)[0].tolist():
    shim_names[r.decls[i]] = keys[int(z["solution_key"][i])]
for i in np.where(z["role"] == 1)[0].tolist():
    sol_names[keys[int(z["solution_key"][i])]] = r.decls[i]
want = set(shim_names) | set(sol_names.values())
stmt = {}
with open("/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl", encoding="utf-8") as fh:
    for line in fh:
        for d in json.loads(line).get("decls") or ():
            n = d.get("full_name")
            if n in want and d.get("is_thm") and d.get("proof_source"):
                stmt[n] = target_text(d)          # name-keyed, last wins: the build's own map
pairs = 0; ge = 0
for s, k in shim_names.items():
    sol = sol_names.get(k)
    if sol is None or s not in stmt or sol not in stmt:
        continue
    pairs += 1
    if jaccard(shingles(stmt[s]), shingles(stmt[sol])) >= 0.9:
        ge += 1
out = {"shim_solution_pairs_emitted": pairs, "pairs_with_jaccard_ge_0.9": ge,
       "build_cross_library_dup_count": 47040, "share_of_build_count": round(ge / 47040, 4)}
json.dump(out, open("/data/scmd/scratch/v5c-review/tmp/provenance/p9_shim_dups.json", "w"), indent=1)
print(json.dumps(out, indent=1))
