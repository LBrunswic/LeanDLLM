import json, re
R = "/data/scmd/scratch/v5d/ml-review/release"
H = "/data/scmd/scratch/v5d/ml-review/verify/V-hand"
cn = {}; info = {}
with open(f"{H}/cnames.tsv") as f:
    for line in f:
        p = line.rstrip("\n").split("\t")
        cn[int(p[0])] = p
internal = {i for i, p in cn.items() if p[4] == "1"}
ok = {}
with open(f"{R}/text/rows.jsonl") as f:
    for line in f:
        t = json.loads(line)
        if t["status"] == "ok":
            ok[t["c"]] = t["stmt"]
aux = set()
with open(f"{R}/text/renders.jsonl") as f:
    for line in f:
        r = json.loads(line)
        if r["c"] in ok and r["form"] == ok[r["c"]]:
            for s, e, k, c, p in r["spans"]:
                if c in internal:
                    aux.add(c)
excl = set()
with open(f"{R}/exclusions.jsonl") as f:
    for line in f:
        o = json.loads(line)
        if o["const"] in aux:
            excl.add(o["const"])
for c in sorted(aux - excl):
    print(c, cn[c][1:])
