import json, collections
R = "/data/scmd/scratch/v5d/ml-review/release"
decls = json.load(open("adapt_thm_decls.json"))
want = {}
for m, cs in decls:
    for c in cs:
        want[(m, c)] = None
res = {}
with open(f"{R}/text/rows.jsonl") as f:
    for line in f:
        t = json.loads(line)
        k = (t["module"], t["c"])
        if k in want:
            res[k] = (t["row"], t["status"], t.get("check"), "#adaptation_note" in (t.get("proof") or ""), bool(t.get("proof")))
missing = [k for k in want if k not in res]
print("decl consts:", len(want), "with text row:", len(res), "missing:", missing[:10])
print(collections.Counter((v[1], v[2], v[3], v[4]) for v in res.values()))
for k, v in res.items():
    if not v[3]:
        print("no-note-in-proof:", k, v)
