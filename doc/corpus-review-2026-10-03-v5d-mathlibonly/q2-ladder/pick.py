"""Shortest accepted stmt renders at each rung, for illustrating the ladder (v5d-mathlibonly)."""
import json, heapq
R = "/data/scmd/scratch/v5d/ml-review/release"
best = {l: [] for l in range(7)}
for line in open(f"{R}/text/renders.jsonl"):
    if '"form":"stmt"' not in line:
        continue
    r = json.loads(line)
    if r["status"] not in ("exact", "alpha", "alpha_norm", "alpha_univ", "alpha_aux", "defeq_inst"):
        continue
    t = r["text"]
    if "_scmdb" in t or len(t) < 25:
        continue
    h = best[r["level"]]
    item = (-len(t), r["c"], t, r["status"], [x[1] for x in r["tries"]])
    if len(h) < 6:
        heapq.heappush(h, item)
    elif item > h[0]:
        heapq.heapreplace(h, item)
want = {c for l in best for (_, c, *_ ) in best[l]}
names = {}
for i, line in enumerate(open(f"{R}/constants.jsonl")):
    if i in want:
        o = json.loads(line)
        names[i] = (o["name"], o["module"])
        if len(names) == len(want):
            break
out = {}
for l in range(7):
    out[l] = [dict(c=c, name=names[c][0], module=names[c][1], status=s, tries=tr, text=t)
              for (_, c, t, s, tr) in sorted(best[l], reverse=True)]
json.dump(out, open("/data/scmd/scratch/v5d/ml-review/q2-ladder/picks.json", "w"), ensure_ascii=False, indent=1)
for l in range(7):
    print(f"== L{l}")
    for e in out[l]:
        print(f"  {e['name']}  [{e['module']}]  {e['status']}  tries={e['tries']}\n    {e['text']}")
