"""Projection: const_id -> joined display name (+ kind, module, flags), from names.jsonl + constants.jsonl,
streamed (never Database.constants). Writes cnames.tsv: id, name, kind, module, is_internal, private, zone, role."""
import json, array
R = "/data/scmd/scratch/v5d/ml-review/release"
parent = array.array("i", [0])
parts = [""]
with open(f"{R}/names.jsonl") as f:
    for line in f:
        p, k, v = json.loads(line)
        parent.append(p)
        parts.append(str(v))
memo = {}

def name(i):
    if i == 0:
        return ""
    r = memo.get(i)
    if r is not None:
        return r
    chain = []
    j = i
    while j != 0:
        chain.append(parts[j])
        j = parent[j]
    r = ".".join(reversed(chain))
    return r

n = 0
with open(f"{R}/constants.jsonl") as f, open("/data/scmd/scratch/v5d/ml-review/verify/V-hand/cnames.tsv", "w") as out:
    for line in f:
        c = json.loads(line)
        assert c["id"] == n, (c["id"], n)
        out.write(f'{c["id"]}\t{name(c["name"])}\t{c["kind"]}\t{c["module"]}\t{int(c["is_internal"])}\t{int(c["private"])}\t{c["zone"]}\t{c.get("role")}\n')
        n += 1
print("constants", n, "names", len(parts) - 1)
