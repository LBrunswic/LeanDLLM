"""s03b — corpus_v5c: each matched row's gold deps list (= its BASE gold slots, in order), and the slots
the target / proof point at, from the verify_pointers per-row join (rows/chunk_*.pkl, the build's
(module, full_name) key into deps_ilean_v5c.jsonl) and the shard's pointer ids.
Writes out/v5c_deps.pkl {v5c_row: (deps, target_pointed_slot_set, proof_pointed_slot_set)}."""
import json, pickle, sys
from pathlib import Path
import numpy as np
OUT = Path("/data/scmd/scratch/v5d/ml-review/lanes/before-after/out")
VP = Path("/data/scmd/scratch/v5c-review/tmp/verify_pointers/rows")
SH = Path("/data/scmd/shards/corpus_v5c")
V = 16384
pairs = {int(l.split("\t")[0]) for l in list(open(OUT / "pairs.tsv"))[1:]}
ta = np.memmap(SH / "target.u16", dtype=np.uint16, mode="r"); to = np.fromfile(SH / "target.off", dtype=np.int64)
pa = np.memmap(SH / "proof.u16", dtype=np.uint16, mode="r"); po = np.fromfile(SH / "proof.off", dtype=np.int64)
meta = json.load(open(VP / "prep_meta.json"))
out = {}
for k in range(meta["nchunk"]):
    if not any(meta["bounds"][k] <= r < meta["bounds"][k + 1] for r in pairs):
        continue
    for rec in pickle.load(open(VP / f"chunk_{k:02d}.pkl", "rb")):
        r = rec["row"]
        if r in pairs:
            t = np.asarray(ta[to[r]:to[r + 1]]).astype(np.int64)
            p = np.asarray(pa[po[r]:po[r + 1]]).astype(np.int64)
            out[r] = (list(rec["deps"] or ()), sorted(set((t[t >= V] - V).tolist())),
                      sorted(set((p[p >= V] - V).tolist())))
pickle.dump(out, open(OUT / "v5c_deps.pkl", "wb"))
print(len(out))
