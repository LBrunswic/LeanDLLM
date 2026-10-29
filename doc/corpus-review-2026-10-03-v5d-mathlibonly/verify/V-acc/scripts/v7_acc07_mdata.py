# V-acc v7: ACC-07. For the no_render rows whose stmt render is `mismatch` with "(no structural
# difference found)", walk the KERNEL statement in the DAG and list its mdata payloads. firstDiff skips
# mdata, so the comparator's refusal can only come from an mdata-level difference. Control: 400 seeded
# `ok` rows, same walk.
import collections, json, random, sys
sys.path.insert(0, "/home/maxbrain/scmd-bench-v5d-reader/reader")
from scmdb_reader import Database
R = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-acc/out"
db = Database(R)
X = [json.loads(l) for l in open(f"{OUT}/v5_refused.jsonl")]
nod = {x["row"]: x for x in X if x["check"] == "no_render" and x["stmt_render"] and x["stmt_render"]["status"] == "mismatch"
       and "no structural difference found" in (x["stmt_render"]["err"] or "")}
ok_rows = []
for line in open(f"{R}/text/rows.jsonl"):
    t = json.loads(line)
    if t["status"] == "ok":
        ok_rows.append(t["row"])
ctrl = set(random.Random(20261004).sample(ok_rows, 400))
want = set(nod) | ctrl
stmts = {}
with open(f"{R}/rows.jsonl") as fh:
    for k, line in enumerate(fh):
        if k in want:
            stmts[k] = json.loads(line)["statement"]
def mdata_payloads(root):
    out = []
    for v in db.reachable(root):
        if db.tag[v] == 9:
            out.append(db.strs[db.F[0][v]])
    return out
res = {"n_nodiff": len(nod), "nodiff_with_mdata": 0, "nodiff_payloads": collections.Counter(),
       "ctrl_n": len(ctrl), "ctrl_with_mdata": 0, "ctrl_payloads": collections.Counter()}
for k in nod:
    p = mdata_payloads(stmts[k])
    res["nodiff_with_mdata"] += bool(p)
    for s in set(p): res["nodiff_payloads"][s[:120]] += 1
for k in ctrl:
    p = mdata_payloads(stmts[k])
    res["ctrl_with_mdata"] += bool(p)
    for s in set(p): res["ctrl_payloads"][s[:120]] += 1
res["nodiff_payloads"] = dict(res["nodiff_payloads"].most_common(10))
res["ctrl_payloads"] = dict(res["ctrl_payloads"].most_common(10))
json.dump(res, open(f"{OUT}/v7_acc07_mdata.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(res, indent=1, ensure_ascii=False))
