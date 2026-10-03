"""Print a row's proof-region records (occ/local/tactic) in SOURCE coordinates, with their text.
Usage: show_proof_records.py <row> [substring-filter]"""
import json, pickle, sys

REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-refs/out"
row = int(sys.argv[1])
flt = sys.argv[2] if len(sys.argv) > 2 else None
with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
    for i, line in enumerate(fh):
        if i == row:
            t = json.loads(line)
            break
T = pickle.load(open(f"{OUT}/ctab.pkl", "rb"))
M = t["module"]
src = open(f"{REL}/text/src/{M}.lean", encoding="utf-8").read()
recs = [json.loads(l) for l in open(f"{REL}/text/modules/{M}.jsonl", encoding="utf-8")]
d = [o for o in recs if o["t"] == "decl" and t["c"] in o["consts"] and "value" in o["regions"]][0]
s0, e0 = d["regions"]["value"][0], d["e"]
print("row", row, t["status"], M, T[t["c"]]["full"], "renamed", t["renamed"])
print("SOURCE:", src[s0:e0])
print("PROOF :", t["proof"])
for o in recs:
    if o.get("cmd") == d["cmd"] and "s" in o and s0 <= o["s"] and o["e"] <= e0 and o["t"] in ("occ", "local"):
        txt = src[o["s"]:o["e"]]
        if flt and flt not in txt:
            continue
        extra = T[o["const"]]["full"] if o.get("const") is not None else ""
        print(f"  {o['t']:5s} [{o['s']},{o['e']}) {txt!r:30s} prov={o.get('prov')} kind={o.get('kind')} orig={o.get('original')} binder={o.get('binder')} fvar={o.get('fvar')} name={o.get('name')} const={extra}")
