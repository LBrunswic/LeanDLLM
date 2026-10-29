"""verify_slots step 1 — an independent slot-occurrence index over corpus_v5c.

Reads only the shard's raw arrays (numpy memmap of premise.u16 / premise_len.u16 / their .off),
decls.txt, atlas.npz's module column + atlas.json's module table, and deps_ilean_v5c.jsonl. Does NOT
use ShardReader or any reviewer script. Writes:
  idx.npz    row_of_slot, j_of_slot, name_id, start, length (per slot occurrence), row role/module
  names.pkl  list of distinct premise names (name_id -> name), plus per-name first-occurrence slot
  consistency.json   does every occurrence of one premise carry byte-identical tokens?
"""
import json, pickle, sys, time
from collections import Counter
from pathlib import Path
import numpy as np

T0 = time.time()
SH = Path("/data/scmd/shards/corpus_v5c")
DEPS = Path("/data/scmd/data/v5c/deps_ilean_v5c.jsonl")
OUT = Path("/data/scmd/scratch/v5c-review/tmp/verify_slots")

prem = np.memmap(SH / "premise.u16", dtype=np.uint16, mode="r")
plen = np.memmap(SH / "premise_len.u16", dtype=np.uint16, mode="r").astype(np.int64)
poff = np.fromfile(SH / "premise.off", dtype=np.int64)       # per-row token offsets into premise.u16
loff = np.fromfile(SH / "premise_len.off", dtype=np.int64)   # per-row offsets into premise_len.u16
decls = (SH / "decls.txt").read_text(encoding="utf-8").split("\n")[:-1]
n_rows = len(decls)
assert len(poff) == n_rows + 1 and len(loff) == n_rows + 1, (len(poff), len(loff), n_rows)
atlas = json.load(open(SH / "atlas.json"))
z = np.load(SH / "atlas.npz")
modcol = np.asarray(z["module"]); role = np.asarray(z["role"]); lib = np.asarray(z["library"])
mods = atlas["tables"]["module"]
print("rows", n_rows, "slot occ", len(plen), f"{time.time()-T0:.0f}s", flush=True)

# per-slot token start: each row's slots are contiguous from poff[row]
nslots_row = np.diff(loff)
row_of_slot = np.repeat(np.arange(n_rows, dtype=np.int64), nslots_row)
# start of slot = poff[row] + cumulative length within the row
cum = np.cumsum(plen) - plen                       # global exclusive cumsum
row_first_slot = loff[:-1]
start = poff[row_of_slot] + (cum - cum[row_first_slot][row_of_slot])
j_of_slot = np.arange(len(plen), dtype=np.int64) - row_first_slot[row_of_slot]
# check: last slot of each row ends at poff[row+1]
ends = start + plen
has = nslots_row > 0
last = loff[1:][has] - 1
assert np.all(ends[last] == poff[1:][has]), "slot layout does not tile each row's premise span"
assert np.all(poff[1:][~has] == poff[:-1][~has]), "row with no slots has premise tokens"
print("layout tiles every row exactly", f"{time.time()-T0:.0f}s", flush=True)

# deps keyed (module, full_name) — my own reader of the jsonl
want = {}
for i in range(n_rows):
    want[(mods[modcol[i]], decls[i])] = i
deps_of_row = [None] * n_rows
n_dup_key = 0
with DEPS.open("r", encoding="utf-8") as fh:
    for line in fh:
        rec = json.loads(line)
        m0 = rec.get("module") or ""
        for d in rec.get("decls") or ():
            k = (str(d.get("module") or m0), d["full_name"])
            i = want.get(k)
            if i is None:
                continue
            if deps_of_row[i] is not None:
                n_dup_key += 1
            deps_of_row[i] = list(d.get("deps") or ())
missing = sum(1 for x in deps_of_row if x is None)
print("rows without a deps record", missing, "duplicate keys", n_dup_key, f"{time.time()-T0:.0f}s", flush=True)
mism = [i for i in range(n_rows) if deps_of_row[i] is not None and len(deps_of_row[i]) != nslots_row[i]]
print("rows whose deps length != slot count:", len(mism), mism[:10], flush=True)

name_to_id = {}
names = []
name_id = np.empty(len(plen), dtype=np.int64)
k = 0
for i in range(n_rows):
    for d in deps_of_row[i] or ():
        nid = name_to_id.get(d)
        if nid is None:
            nid = len(names); name_to_id[d] = nid; names.append(d)
        name_id[k] = nid
        k += 1
assert k == len(plen), (k, len(plen))
print("distinct premises", len(names), f"{time.time()-T0:.0f}s", flush=True)

# consistency: does every occurrence of a premise carry the same tokens?
first_slot = np.full(len(names), -1, dtype=np.int64)
ref = [None] * len(names)
n_incons = 0; incons_names = Counter()
for s in range(len(plen)):
    nid = name_id[s]
    b = prem[start[s]:start[s] + plen[s]].tobytes()
    if ref[nid] is None:
        ref[nid] = b; first_slot[nid] = s
    elif ref[nid] != b:
        n_incons += 1; incons_names[names[nid]] += 1
print("occurrences differing from their premise's first occurrence:", n_incons, f"{time.time()-T0:.0f}s", flush=True)
occ = np.bincount(name_id, minlength=len(names))
rows_per_name = None
np.savez(OUT / "idx.npz", row_of_slot=row_of_slot, j_of_slot=j_of_slot, name_id=name_id, start=start,
         length=plen, role=role, lib=lib, modcol=modcol, first_slot=first_slot, occ=occ,
         nslots_row=nslots_row)
pickle.dump({"names": names, "decls": decls, "mods": mods}, open(OUT / "names.pkl", "wb"))
json.dump({"n_rows": n_rows, "n_slot_occ": int(len(plen)), "distinct_premises": len(names),
           "rows_without_deps": missing, "deps_len_mismatch_rows": len(mism),
           "occ_inconsistent_with_first": n_incons, "inconsistent_names_top": incons_names.most_common(20),
           "seconds": round(time.time() - T0)},
          open(OUT / "consistency.json", "w"), indent=1)
print("done", f"{time.time()-T0:.0f}s")
