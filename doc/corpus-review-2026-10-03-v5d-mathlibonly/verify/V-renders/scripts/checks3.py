"""V-renders: RND-12 refusal reasons; RND-04 examples (row 490, c=653, row 1336) by DAG; internal renders."""
import json, pickle, sys, collections
sys.path.insert(0, "/data/scmd/scratch/v5d/ml-review/verify/V-renders/scripts")
from dag import Dag
REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-renders/out"
P = pickle.load(open(f"{OUT}/consts.pkl", "rb"))
FULL, FLAGS, TYPE, NAME, FL = P["full"], P["flags"], P["type"], P["name"], P["FL"]
B = {k: 1 << i for i, k in enumerate(FL)}
R = pickle.load(open(f"{OUT}/rscan.pkl", "rb"))
out = {}
out["refused_empty_err"] = sum(1 for x in R["refused"] if not x[4])
out["internal_constants_with_render"] = sum(1 for (c, f) in R["rstat"] if FLAGS[c] & B["is_internal"])
by_name = {NAME[c]: c for c in range(len(NAME))}
D = Dag()
def kc(c):
    return {FULL[by_name[n]] for n in D.const_names(TYPE[c]) if n in by_name}
texts, slot_tid = R["texts"], R["slot_tid"]
c653 = 653
t653 = texts[slot_tid[(653, "stmt")]] if (653, "stmt") in slot_tid else None
out["c653"] = {"name": FULL[653], "Set_in_kernel_type": "Set" in kc(653), "text": (t653 or "")[:400]}
S = R["served_info"]
rows = {}
with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
    for line in fh:
        t = json.loads(line)
        if t["row"] in (490, 1336):
            rows[t["row"]] = t["c"]
for r in (490, 1336):
    c = rows[r]
    sp = S[r]["spans"]
    refs = None
    with open(f"{REL}/rows.jsonl", encoding="utf-8") as fh:
        for i, line in enumerate(fh):
            if i == r:
                refs = {x[0] for x in json.loads(line)["references"]}
                break
    out[f"row{r}"] = {"name": FULL[c], "text": texts[slot_tid[(c, "stmt")]][:600],
                      "spans_internal": sorted({FULL[k] for kd, k in sp if FLAGS[k] & B["is_internal"]}),
                      "spans_not_in_refs": sorted({FULL[k] for kd, k in sp if k not in refs and k != c}),
                      "kernel_has": sorted(kc(c))[:60]}
json.dump(out, open(f"{OUT}/checks3.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(out, indent=1, ensure_ascii=False)[:6000])
