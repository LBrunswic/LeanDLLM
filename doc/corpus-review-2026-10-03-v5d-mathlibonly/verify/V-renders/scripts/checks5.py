import pickle, json, collections
REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-renders/out"
R = pickle.load(open(f"{OUT}/rscan.pkl", "rb"))
P = pickle.load(open(f"{OUT}/consts.pkl", "rb"))
FULL = P["full"]
texts, slot_tid, rstat = R["texts"], R["slot_tid"], R["rstat"]
byname = {}
for c, n in enumerate(FULL):
    byname.setdefault(n, c)
def tx(c, f):
    t = slot_tid.get((c, f))
    return (rstat.get((c, f)), texts[t][:300] if t is not None else None)
out = {"Group.mk": tx(byname["Group.mk"], "sig"),
       "527523": (FULL[527523], tx(527523, "stmt")), "732133": (FULL[732133], tx(732133, "stmt")),
       "412493": (FULL[412493], tx(412493, "stmt")), "zero_lt_four": tx(byname["zero_lt_four"], "stmt")}
cls = json.load(open("/data/scmd/scratch/v5d/ml-review/lanes/renders/out/subject_loss_cite.json"))["per_constant"]
A = {x[0] for x in cls if x[4] == "a"}
tst = {}
with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
    for line in fh:
        t = json.loads(line)
        tst[t["row"]] = (t["status"], t["c"], t.get("check"))
out["row19022"] = (tst[19022], FULL[tst[19022][1]])
n = 0
own = collections.Counter()
with open(f"{REL}/rows.jsonl", encoding="utf-8") as fh:
    for i, line in enumerate(fh):
        if tst[i][0] != "ok":
            continue
        row = json.loads(line)
        if any(c in A for c, _, _ in row["references"]):
            n += 1
        if row["const"] in A:
            own[tst[i][2]] += 1
out["classA_n"] = len(A)
out["ok_rows_citing_classA"] = n
out["classA_own_ok_rows_by_check"] = own
print(json.dumps(out, indent=1, ensure_ascii=False))
json.dump(out, open(f"{OUT}/checks5.json", "w"), indent=1, ensure_ascii=False)
