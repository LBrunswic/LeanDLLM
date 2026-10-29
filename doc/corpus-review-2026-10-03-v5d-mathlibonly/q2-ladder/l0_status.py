"""For the served (ok) statements of v5d-mathlibonly: the status of the L0 print, and the accepted rung."""
import json
from collections import Counter
R = "/data/scmd/scratch/v5d/ml-review/release"
ok = set()
for line in open(f"{R}/text/rows.jsonl"):
    t = json.loads(line)
    if t["status"] == "ok":
        ok.add(t["c"])
l0, rung, rung_status = Counter(), Counter(), Counter()
for line in open(f"{R}/text/renders.jsonl"):
    if '"form":"stmt"' not in line:
        continue
    r = json.loads(line)
    if r["c"] not in ok:
        continue
    l0[r["tries"][0][1]] += 1
    rung[r["level"]] += 1
    rung_status[(r["level"], r["status"])] += 1
n = sum(l0.values())
print("served statements:", n)
print("L0 print status:", ", ".join(f"{k} {v:,} ({v/n:.1%})" for k, v in l0.most_common()))
faithful = sum(v for k, v in l0.items() if k in ("exact", "alpha", "alpha_norm", "alpha_univ", "alpha_aux"))
print(f"L0 print reads back as the same term (any verdict but defeq_inst): {faithful:,} ({faithful/n:.1%})")
print("accepted rung:", ", ".join(f"L{k} {v:,} ({v/n:.1%})" for k, v in sorted(rung.items())))
print("defeq_inst by accepted rung:", ", ".join(f"L{k} {v:,}" for (k, s), v in sorted(rung_status.items()) if s == "defeq_inst"))
