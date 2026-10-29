"""Pins for the review oracle on v5d-mathlibonly: (a) the [S43d] pinned fixture, as committed (its
Mathlib pairs are the only ones this database can hold; the rest report absent_from_database);
(b) a dev sample: 1,000 ok rows, seeded 20261003, stratified by Mathlib area (the module second
component), proportional with a floor of 2."""
import collections, json, random, sys
sys.path.insert(0, "/home/jiaming/scmd/v5d-ml/LeanDLLM")
from scmd.data.view.source import ScmdbTextLayer
D = "/home/jiaming/scmd/v5d-ml"
L = ScmdbTextLayer(D + "/releases/v5d-mathlibonly-258bae4d0f4e1d05")
by_area = collections.defaultdict(list)
for t in L.db.text_rows():
    if t["status"] == "ok":
        by_area[t["module"].split(".")[1] if t["module"].count(".") else "?"].append(t)
n = sum(len(v) for v in by_area.values())
quota = {a: max(2, round(1000 * len(v) / n)) for a, v in by_area.items()}
while sum(quota.values()) > 1000:
    quota[max(quota, key=quota.get)] -= 1
rng = random.Random(20261003)
pairs = []
for a in sorted(by_area):
    for t in rng.sample(sorted(by_area[a], key=lambda t: t["row"]), min(quota[a], len(by_area[a]))):
        pairs.append({"module": t["module"], "full_name": L.name(t["c"]), "role": "Mathlib", "area": a, "row": t["row"]})
json.dump({"seed": 20261003, "n_pairs": len(pairs), "_what": "review dev sample: 1,000 ok rows of v5d-mathlibonly, stratified by area",
           "strata": quota, "pairs": pairs}, open(D + "/review/view/pins-dev1000.json", "w"), indent=0)
print(len(pairs), "pins;", n, "ok rows;", len(by_area), "areas")
