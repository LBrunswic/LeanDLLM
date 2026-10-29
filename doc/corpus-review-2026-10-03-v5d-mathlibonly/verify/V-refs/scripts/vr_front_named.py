"""V-refs: slot exposure of notation fronts, split by whether the front token is a constant's printed
name (NC-11 can see it) or not (MDiffAt[, T%, ...). Reads out/unspanned.jsonl (Method B fronts),
out/ctab.pkl, out/mp_rows.jsonl (depth-1 from vr_module_pass: gold_front is the full-front exposure)."""
import json, pickle, collections
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-refs/out"
T = pickle.load(open(f"{OUT}/ctab.pkl", "rb"))
names = {v["disp"] for v in T.values()}
del T
ss = json.load(open(f"{OUT}/slot_sets.json"))
S_front = set(ss["S_front"])
named = collections.defaultdict(set)
for line in open(f"{OUT}/unspanned.jsonl", encoding="utf-8"):
    o = json.loads(line)
    if o["m"] == "B" and o["kind"] == "front" and o["c"] in S_front:
        named[o["c"]].add(o["tok"] in names)
S_named = {c for c, v in named.items() if True in v}
S_unnamed_only = {c for c, v in named.items() if v == {False}}
rows_named = rows_any = 0
cn, ca = set(), set()
for line in open(f"{OUT}/mp_rows.jsonl"):
    r = json.loads(line)
    g = set(r["gold_front"])
    if g:
        rows_any += 1
        ca |= g
    if g & S_named:
        rows_named += 1
        cn |= g & S_named
print(json.dumps({"S_front": len(S_front), "S_front_named": len(S_named), "S_front_unnamed_only": len(S_unnamed_only),
                  "gold_rows_any_front": rows_any, "gold_consts_any_front": len(ca),
                  "gold_rows_named_front": rows_named, "gold_consts_named_front": len(cn)}))
