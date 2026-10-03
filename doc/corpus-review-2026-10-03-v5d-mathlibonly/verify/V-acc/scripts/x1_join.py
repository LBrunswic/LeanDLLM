import json, pickle, collections
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-acc/out"
P = pickle.load(open(f"{OUT}/proj.pkl", "rb"))
names = set(P["row_name"].values())
k = {}
dup = 0
for l in open(f"{OUT}/remote_sufficiency.jsonl"):
    r = json.loads(l)
    if r["target"] in k: dup += 1
    k[r["target"]] = r
miss = [n for n in names if n not in k]
extra = [t for t in k if t not in names]
print("rows", len(names), "kernel", len(k), "dup", dup, "rows-not-in-kernel", len(miss), "kernel-not-in-rows", len(extra))
print(miss[:10]); print(extra[:10])
print("sum n_ax", sum(r["n_axiomatised"] for r in k.values()), "sum n_prem", sum(r["n_premises"] for r in k.values()),
      "ok", sum(r["ok"] for r in k.values()), "transparent", [(t, r.get("transparent"), r["n_premises"], r["n_axiomatised"]) for t, r in k.items() if r.get("transparent")])
print(collections.Counter(tuple(sorted(r.keys())) for r in k.values()))
