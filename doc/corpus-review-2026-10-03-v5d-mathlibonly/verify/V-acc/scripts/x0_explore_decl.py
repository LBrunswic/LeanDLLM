# exploration only: decl records for instance commands in one module, with the constants' names and text statuses
import json, sys
sys.path.insert(0, "/home/maxbrain/scmd-bench-v5d-reader/reader")
R = "/data/scmd/scratch/v5d/ml-review/release"
M = sys.argv[1]
lines_of_interest = [int(x) for x in sys.argv[2].split(",")]
src = open(f"{R}/text/src/{M}.lean").read()
# line -> code point offset
starts = [0]
for i, ch in enumerate(src):
    if ch == "\n": starts.append(i + 1)
recs = [json.loads(l) for l in open(f"{R}/text/modules/{M}.jsonl")]
decls = [r for r in recs if r["t"] == "decl"]
want = set()
for d in decls:
    ln = src.count("\n", 0, d["s"]) + 1
    if any(ln <= L <= src.count("\n", 0, d["e"]) + 1 for L in lines_of_interest):
        print(json.dumps(d)[:900])
        want |= set(d["consts"])
        cmd = d["cmd"]
        for o in recs:
            if o["t"] == "occ" and o.get("cmd") == cmd and o.get("binder") and o.get("const") in d["consts"]:
                print("   binder-occ", o["s"], o["e"], repr(src[o["s"]:o["e"]]), o["const"], o["prov"], o["kind"], o["original"])
# names and statuses of these consts, streamed
names = {}
need = set(want)
cons = {}
with open(f"{R}/constants.jsonl") as fh:
    for l in fh:
        c = json.loads(l)
        if c["id"] in need:
            cons[c["id"]] = {k: c[k] for k in ("name", "kind", "is_instance", "is_internal", "is_prop_type", "range", "zone")}
            if len(cons) == len(need): break
nids = {v["name"] for v in cons.values()}
NAMES = []
with open(f"{R}/names.jsonl") as fh:
    for l in fh: NAMES.append(json.loads(l))
def nm(i):
    out = []
    while i:
        p, k, part = NAMES[i - 1][:3]
        out.append(str(part)); i = p
    return ".".join(reversed(out))
st = {}
with open(f"{R}/text/rows.jsonl") as fh:
    for l in fh:
        t = json.loads(l)
        if t["c"] in need: st[t["c"]] = (t["row"], t["status"], t.get("check"))
for c, v in sorted(cons.items()):
    print(c, nm(v["name"]), v, st.get(c))
