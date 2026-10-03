"""s11 — what the `premise` role holds, by constant kind, per reference and per distinct constant."""
import collections, json
from pathlib import Path
REL = Path("/data/scmd/scratch/v5d/ml-review/release")
OUT = Path("/data/scmd/scratch/v5d/ml-review/lanes/accounting/out")
kind, zone = {}, {}
with open(REL / "constants.jsonl", "rb") as fh:
    for line in fh:
        c = json.loads(line)
        kind[c["id"]] = c["kind"]; zone[c["id"]] = c["zone"]
per_ref = collections.Counter(); distinct = {}
top_ctor = collections.Counter()
with open(REL / "rows.jsonl", "rb") as fh:
    for line in fh:
        r = json.loads(line)
        for c in r["premises"]:
            per_ref[(kind[c], zone[c])] += 1
            distinct[c] = (kind[c], zone[c])
            if kind[c] in ("ctor", "axiom"):
                top_ctor[c] += 1
names = {}
want = {c for c, _ in top_ctor.most_common(15)}
with open(REL / "constants.jsonl", "rb") as fh:
    for line in fh:
        c = json.loads(line)
        if c["id"] in want:
            names[c["id"]] = c["name"]
parent, part = [0], [None]
for line in open(REL / "names.jsonl", "rb"):
    p, k, s = json.loads(line); parent.append(p); part.append(str(s))
def nm(i):
    out = []
    while i: out.append(part[i]); i = parent[i]
    return ".".join(reversed(out))
out = {"premise_refs_by_kind_zone": {f"{k}|{z}": v for (k, z), v in per_ref.most_common()},
       "distinct_premises_by_kind_zone": {f"{k}|{z}": v for (k, z), v in collections.Counter(distinct.values()).most_common()},
       "top_ctor_axiom_premises": [[nm(names[c]), v] for c, v in top_ctor.most_common(15)]}
(OUT / "s11_premise_kinds.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
