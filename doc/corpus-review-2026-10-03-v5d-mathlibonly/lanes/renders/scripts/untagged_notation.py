"""Per head constant: among accepted renders whose kernel type mentions it (type_refs), how often does
the text give it a span? A notation whose delaborator tags none of its tokens leaves its constant
hidden in every statement that uses it (FORMAT.md names only mathlib's manifold notation).
Reports every constant (≥ 200 renders) whose span rate is below 5%, excluding instances."""
import collections, json, sys
sys.path.insert(0, "/data/scmd/scratch/v5d/ml-review/lanes/renders/scripts")
from lib import ACCEPTED, OUT, Names, constproj, renders
N = Names(); C = constproj()
inty = collections.Counter(); spanned = collections.Counter()
for r in renders():
    if r["status"] not in ACCEPTED:
        continue
    sc = {sp[3] for sp in r["spans"] if sp[3] is not None}
    for x in set(C["type_refs"][r["c"]]):
        if x == r["c"] or C["role"][x] == "instance" or C["is_internal"][x]:
            continue
        inty[x] += 1
        if x in sc:
            spanned[x] += 1
rows = []
for x, n in inty.items():
    if n >= 200:
        rate = spanned[x] / n
        if rate < 0.05:
            rows.append((N.user_joined(C["name"][x]), C["role"][x], n, spanned[x], round(rate, 4)))
rows.sort(key=lambda t: -t[2])
json.dump({"low_span_rate_constants": rows}, open(OUT / "untagged_notation.json", "w"), ensure_ascii=False, indent=1)
for t in rows[:60]: print(t)
print(len(rows))
