"""V-refs: a compact constants table of my own (not the lane's consts.pkl).

Streams names.jsonl and constants.jsonl once. Keeps, per const id: printed name (Lean's
privateToUserName + Name.toString, as the delaborator prints it), full display name, private flag,
module, kind, role, zone, lparams (strings), type_refs. Writes out/ctab.pkl.
"""
import json, pickle, sys, time
from array import array

sys.path.insert(0, "/home/maxbrain/scmd-bench-v5d-reader/reader")
from scmdb_reader import display_parts, user_parts  # formatting helpers only

REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-refs/out/ctab.pkl"

t0 = time.time()
parent = array("l", [0])
kind = ["" ]
part = [None]
with open(f"{REL}/names.jsonl", encoding="utf-8") as fh:
    for line in fh:
        p, k, x = json.loads(line)[:3]
        parent.append(p)
        kind.append(k)
        part.append(x)
print("names", len(parent) - 1, round(time.time() - t0, 1), flush=True)


def parts_of(i):
    out = []
    while i:
        out.append((kind[i], part[i]))
        i = parent[i]
    return tuple(reversed(out))


T = {}
with open(f"{REL}/constants.jsonl", encoding="utf-8") as fh:
    for line in fh:
        c = json.loads(line)
        ps = parts_of(c["name"])
        full = display_parts(ps)
        disp = display_parts(user_parts(ps))
        lps = [display_parts(parts_of(l)) for l in c["lparams"]]
        T[c["id"]] = dict(disp=disp, full=full, private=c["private"], module=c["module"],
                          kind=c["kind"], role=c.get("role"), zone=c["zone"], lparams=lps,
                          type_refs=tuple(c.get("type_refs") or ()), refs=tuple(c.get("refs") or ()),
                          is_instance=c["is_instance"], is_projection=c["is_projection"])
print("constants", len(T), round(time.time() - t0, 1), flush=True)
pickle.dump(T, open(OUT, "wb"), protocol=pickle.HIGHEST_PROTOCOL)
print("done", round(time.time() - t0, 1))
