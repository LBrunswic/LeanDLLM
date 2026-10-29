"""T1 — full-corpus array census of corpus_v5c's token streams. Analysis, not evidence.

    cd ~/LeanDLLM/.claude/worktrees/v5c && PYTHONPATH=$PWD PYTHONNOUSERSITE=1 OMP_NUM_THREADS=4 \
      nice -n 10 ~/miniconda3/envs/scmd/bin/python /data/scmd/scratch/v5c-review/tmp/tokenization/t1_arrays.py

Reads only the shard's own arrays (memmapped) and atlas.npz; seconds. Writes t1_arrays.json beside
itself. Every count is over the EMITTED rows of corpus_id d8edcd7502f2560e.
"""
import json, sys, time
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path.cwd()))
from scmd.data.shard import ShardReader
from scmd.tok.pure import PureTokenizer
from scmd.common.schemas import UNK_ID

T0 = time.time()
SHARD = Path("/data/scmd/shards/corpus_v5c")
OUT = Path("/data/scmd/scratch/v5c-review/tmp/tokenization")
r = ShardReader(SHARD, check_geometry=False)
g = r.manifest.geometry
V, LT, LY, LP, NLP = g.vocab_size, g.lt, g.ly, g.lp, g.name_lp
REST = LP - NLP
assert r.manifest.corpus_id.startswith("d8edcd7502f2560e")
tok = PureTokenizer.from_artifact("ms16k")
inv = tok._inv
z = np.load(SHARD / "atlas.npz")
atlas = json.load(open(SHARD / "atlas.json"))
role = z["role"].astype(np.int64)
lib = z["library"].astype(np.int64)
ROLE = {1: "solution", 2: "solution_helper", 3: "theorem_shim", 4: "definition_support", 5: "library"}
LIBT = atlas["tables"]["library"]
n = len(r)
out = {"corpus_id": r.manifest.corpus_id, "n_rows": n, "geometry": {"lt": LT, "ly": LY, "lp": LP,
       "name_lp": NLP, "rest_cap": REST, "V": V}}

def lens(key):
    o = r._o[key]
    return np.diff(o)

tl, pl = lens("target"), lens("proof")
nslot = lens("premise_len")
plen_all = np.asarray(r._a["premise_len"], dtype=np.int64)  # one entry per slot
slot_row = np.repeat(np.arange(n), nslot)

# ---- per-stream id census (chunked bincount over u16) -------------------------------------------
def census(arr):
    cnt = np.zeros(1 << 16, dtype=np.int64)
    a = np.asarray(arr)
    for s in range(0, a.size, 50_000_000):
        cnt += np.bincount(a[s:s + 50_000_000], minlength=1 << 16)
    return cnt

layout_ids = np.array([i for i, t in enumerate(inv) if "↵" in t], dtype=np.int64)
cnts = {}
for key in ("target", "proof", "premise"):
    c = census(r._a[key])
    cnts[key] = c
    tot = int(c.sum())
    out[f"stream_{key}"] = {
        "tokens": tot,
        "pointer_tokens": int(c[V:].sum()),
        "pointer_share": round(float(c[V:].sum()) / tot, 6),
        "max_pointer_slot": int(np.flatnonzero(c[V:])[-1]) if c[V:].any() else None,
        "unk": int(c[UNK_ID]),
        "special_0_6": {str(i): int(c[i]) for i in range(7)},
        "layout_marker_tokens": int(c[layout_ids].sum()),
        "layout_share": round(float(c[layout_ids].sum()) / tot, 6),
        "distinct_vocab_ids_used": int((c[:V] > 0).sum()),
    }
allc = cnts["target"][:V] + cnts["proof"][:V] + cnts["premise"][:V]
out["vocab"] = {
    "V": V,
    "ids_used_any_stream": int((allc > 0).sum()),
    "ids_never_used": int((allc == 0).sum()),
    "ids_used_lt10": int(((allc > 0) & (allc < 10)).sum()),
    "ids_used_lt100": int(((allc > 0) & (allc < 100)).sum()),
    "top_share_1pct_ids": round(float(np.sort(allc)[::-1][: V // 100].sum()) / float(allc.sum()), 6),
}
never = np.flatnonzero(allc == 0)
never = never[never >= 8]
out["vocab"]["never_used_examples"] = [inv[i] for i in never[:60]]
np.save(OUT / "t1_vocab_counts.npy", np.stack([cnts["target"][:V], cnts["proof"][:V], cnts["premise"][:V]]))

# ---- lengths by role ------------------------------------------------------------------------------
def dist(x):
    x = np.asarray(x)
    if x.size == 0:
        return {}
    q = np.percentile(x, [50, 90, 99, 99.9]).tolist()
    return {"n": int(x.size), "mean": round(float(x.mean()), 2), "p50": q[0], "p90": q[1], "p99": q[2],
            "p999": q[3], "max": int(x.max())}

out["lengths"] = {}
for rk, rn in list(ROLE.items()) + [(0, "ALL")]:
    m = np.ones(n, bool) if rk == 0 else (role == rk)
    sm = m[slot_row]
    out["lengths"][rn] = {
        "rows": int(m.sum()),
        "target_tokens": dist(tl[m]), "proof_tokens": dist(pl[m]),
        "slots_per_row": dist(nslot[m]), "slot_tokens": dist(plen_all[sm]),
        "target_max_frac_of_lt": round(float(tl[m].max()) / LT, 4),
        "proof_max_frac_of_ly": round(float(pl[m].max()) / LY, 4),
        "slots_at_cap": int((plen_all[sm] >= REST).sum()),
        "slots_total": int(sm.sum()),
        "rows_with_slot_at_cap": int(np.unique(slot_row[sm & (plen_all >= REST)]).size),
        "slots_over_cap": int((plen_all[sm] > REST).sum()),
    }
# slot length ladder: what would a narrower rest cap have cut (slot writes)
out["slot_rest_ladder"] = {str(c): int((plen_all >= c).sum()) for c in (56, 72, 88, 120, 152, 184, 216, 248)}
out["target_ladder"] = {str(c): int((tl > c).sum()) for c in (128, 256, 512, 1024, 2048, 4096)}
out["proof_ladder"] = {str(c): int((pl > c).sum()) for c in (384, 1024, 2048, 4096, 8192)}
# rows whose proof carries layout (multi-line)
lay_rows = np.zeros(n, np.int64)
P = np.asarray(r._a["proof"]); po = r._o["proof"]
isl = np.zeros(1 << 16, bool); isl[layout_ids] = True
flag = isl[P]
cs = np.concatenate([[0], np.cumsum(flag, dtype=np.int64)])
lay_rows = cs[po[1:]] - cs[po[:-1]]
out["proof_layout"] = {rn: {"rows": int((role == rk).sum()),
                            "rows_multiline": int(((lay_rows > 0) & (role == rk)).sum()),
                            "layout_tokens": int(lay_rows[role == rk].sum()),
                            "proof_tokens": int(pl[role == rk].sum())} for rk, rn in ROLE.items()}
# target/slot must be flattened: any layout marker there?
T = np.asarray(r._a["target"]); PR = np.asarray(r._a["premise"])
out["target_layout_tokens"] = int(isl[T].sum())
out["premise_layout_tokens"] = int(isl[PR].sum())
# save the at-cap slot list for T2 (row, j, len)
starts = np.concatenate([[0], np.cumsum(nslot)])[:-1]
j_of_slot = np.arange(plen_all.size) - np.repeat(starts, nslot)
cap = np.flatnonzero(plen_all >= REST)
np.save(OUT / "t1_atcap_slots.npy", np.stack([slot_row[cap], j_of_slot[cap]]))
out["elapsed_s"] = round(time.time() - T0, 1)
(OUT / "t1_arrays.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
print(json.dumps(out, indent=1, ensure_ascii=False)[:6000])
