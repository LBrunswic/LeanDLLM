"""print rows (text row, stmt render with const spans resolved, rows.jsonl name/refs summary)"""
import json, sys
R = "/data/scmd/scratch/v5d/ml-review/release"
H = "/data/scmd/scratch/v5d/ml-review/verify/V-hand"
want = [int(x) for x in sys.argv[1:]]
cname = {}
with open(f"{H}/cnames.tsv") as f:
    for line in f:
        p = line.rstrip("\n").split("\t")
        cname[int(p[0])] = p[1]
tr = {}
with open(f"{R}/text/rows.jsonl") as f:
    for line in f:
        t = json.loads(line)
        if t["row"] in want:
            tr[t["row"]] = t
byc = {t["c"]: t for t in tr.values()}
rend = {}
with open(f"{R}/text/renders.jsonl") as f:
    for line in f:
        r = json.loads(line)
        if r["c"] in byc and r["form"] == byc[r["c"]].get("stmt"):
            rend[r["c"]] = r
rows = {}
with open(f"{R}/rows.jsonl") as f:
    for i, line in enumerate(f):
        if i in tr:
            rows[i] = json.loads(line)
for w in want:
    t = tr[w]; o = rows[w]; r = rend.get(t["c"])
    print("=" * 90)
    print("ROW", w, o["name"], t["module"], t["status"], t.get("check"))
    if r:
        print("STMT L%d:" % r["level"], r["text"])
        print("SPANS:", [(r["text"][s:e], k, cname.get(c)) for s, e, k, c, p in r["spans"] if c is not None])
    print("PROOF:", (t.get("proof") or "")[:1500])
    print("REFS:", [(cname[c], role, side) for c, role, side in o["references"]][:400])
