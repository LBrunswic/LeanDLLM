import json, re, collections
R = "/data/scmd/scratch/v5d/ml-review/release"
H = "/data/scmd/scratch/v5d/ml-review/verify/V-hand"
cname, internal = {}, set()
with open(f"{H}/cnames.tsv") as f:
    for line in f:
        p = line.rstrip("\n").split("\t")
        cname[int(p[0])] = p[1]
        if p[4] == "1":
            internal.add(int(p[0]))
ok = {}
with open(f"{R}/text/rows.jsonl") as f:
    for line in f:
        t = json.loads(line)
        if t["status"] == "ok":
            ok[t["c"]] = (t["row"], t["stmt"])
hits = {}
with open(f"{R}/text/renders.jsonl") as f:
    for line in f:
        r = json.loads(line)
        if r["c"] not in ok or r["form"] != ok[r["c"]][1]:
            continue
        aux = {cid for s, e, k, cid, p in r.get("spans") or [] if cid is not None and cid in internal}
        if aux:
            hits[ok[r["c"]][0]] = (r["c"], aux, r["text"])
def user(n):
    m = re.match(r"_private\.(.*?)\.0\.(.*)$", n)
    return m.group(2) if m else n
cls = collections.Counter(); rowcls = collections.Counter(); ex = collections.defaultdict(list)
with open(f"{R}/rows.jsonl") as f:
    for i, line in enumerate(f):
        if i not in hits:
            continue
        o = json.loads(line)
        c, aux, text = hits[i]
        tn = user(o["name"])
        kinds = set()
        for a in aux:
            an = user(cname[a])
            last = an.rsplit(".", 1)[-1]
            pre = an.rsplit(".", 1)[0]
            k = ("own" if pre == tn else "foreign") + ":" + re.sub(r"\d+$", "", last)
            cls[k] += 1
            kinds.add(k)
            if len(ex[k]) < 6:
                ex[k].append((i, o["name"], cname[a]))
        rowcls[tuple(sorted(kinds))] += 1
print(dict(cls))
print(dict(rowcls))
for k, v in ex.items():
    print(k)
    for x in v: print("   ", x)
