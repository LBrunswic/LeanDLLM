import json, re
R = "/data/scmd/scratch/v5d/ml-review/release"
H = "/data/scmd/scratch/v5d/ml-review/verify/V-hand"
cn = {}
internal = set()
with open(f"{H}/cnames.tsv") as f:
    for line in f:
        p = line.rstrip("\n").split("\t")
        cn[int(p[0])] = p[1]
        if p[4] == "1": internal.add(int(p[0]))
d = json.load(open(f"{H}/hb01_rows.json"))
diff = set(d["rows"]) - set(d["text_rows"])
ok = {}
with open(f"{R}/text/rows.jsonl") as f:
    for line in f:
        t = json.loads(line)
        if t["row"] in diff:
            ok[t["c"]] = (t["row"], t["stmt"])
n = 0
with open(f"{R}/text/renders.jsonl") as f:
    for line in f:
        r = json.loads(line)
        if r["c"] in ok and r["form"] == ok[r["c"]][1]:
            sp = [(r["text"][s:e], k, cn[c]) for s, e, k, c, p in r["spans"] if c in internal]
            if any("_proof_" in x[2] or "_simp_" in x[2] for x in sp):
                n += 1
                if n <= 8: print(ok[r["c"]][0], sp[:2])
print(n)
