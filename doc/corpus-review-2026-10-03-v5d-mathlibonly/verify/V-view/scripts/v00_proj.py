"""A light projection of the release's constants, streamed (no reader whole-table helper):
const_id -> user display name, name components, role, kind, is_projection, module.

Written to out/consts.jsonl (one JSON list per line, line = const_id). Names are resolved from
names.jsonl (name id = line number + 1, 0 = anonymous) by my own code, then printed with the
reader's display_parts/user_parts (Lean's Name.toString / privateToUserName?)."""
import json
import sys

sys.path.insert(0, "/home/maxbrain/scmd-bench-v5d-reader/reader")
from scmdb_reader import display_parts, user_parts  # noqa: E402

R = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-view/out/consts.jsonl"

parent, kind, part = [0], [None], [None]
with open(f"{R}/names.jsonl", encoding="utf-8") as fh:
    for line in fh:
        p, k, x = json.loads(line)
        parent.append(p)
        kind.append(k)
        part.append(x)
print("names", len(parent) - 1, flush=True)


def parts_of(nid):
    out = []
    while nid:
        out.append((kind[nid], part[nid]))
        nid = parent[nid]
    return tuple(reversed(out))


n = 0
with open(f"{R}/constants.jsonl", encoding="utf-8") as fh, open(OUT, "w", encoding="utf-8") as out:
    for line in fh:
        c = json.loads(line)
        if c["id"] != n:
            raise SystemExit(f"constants.jsonl line {n} has id {c['id']}")
        ps = parts_of(c["name"])
        out.write(json.dumps([c["id"], display_parts(user_parts(ps)), [list(x) for x in ps], c["role"],
                              c["kind"], c["is_projection"], c["module"]], ensure_ascii=False) + "\n")
        n += 1
print("constants", n)
