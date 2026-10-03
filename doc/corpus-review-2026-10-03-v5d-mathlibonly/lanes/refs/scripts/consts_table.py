"""The constant table every other script of this lane reads: for each const_id, the name as the
delaborator prints it (the reader's `display_parts(user_parts(...))`, exactly as
`scmd.data.view.source.ScmdbTextLayer.name` computes it), its full display name, module, kind, zone,
role (the reader's `Database.role`), and the flags the role and the checks need. Streams
names.jsonl and constants.jsonl (never `Database.constants`, 3.2 GB).

Output: out/consts.pkl = {"name": [str], "full": [str], "module": [str], "kind": [str], "zone": [str],
"role": [str], "internal": bytearray, "reserved": bytearray, "lparams": [tuple]}.
"""
import array, json, pickle, sys
sys.path.insert(0, "/home/maxbrain/scmd-bench-v5d-reader/reader")
import scmdb_reader as R

REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/lanes/refs/out/consts.pkl"

parent = array.array("i", [0])
kind = bytearray(b"?")
part = [None]
with open(f"{REL}/names.jsonl", encoding="utf-8") as fh:
    for line in fh:
        p, k, x = json.loads(line)[:3]
        parent.append(p)
        kind.append(ord(k))
        part.append(x)
print("names", len(part) - 1, file=sys.stderr)


def parts(i):
    out = []
    while i:
        out.append((chr(kind[i]), part[i]))
        i = parent[i]
    return tuple(reversed(out))


T = {k: [] for k in ("name", "full", "module", "kind", "zone", "role", "lparams")}
internal, reserved = bytearray(), bytearray()
intern = {}
with open(f"{REL}/constants.jsonl", encoding="utf-8") as fh:
    for i, line in enumerate(fh):
        c = json.loads(line)
        assert c["id"] == i
        ps = parts(c["name"])
        T["full"].append(R.display_parts(ps))
        T["name"].append(R.display_parts(R.user_parts(ps)))
        T["module"].append(intern.setdefault(c["module"], c["module"]))
        T["kind"].append(intern.setdefault(c["kind"], c["kind"]))
        T["zone"].append(intern.setdefault(c["zone"], c["zone"]))
        T["role"].append(intern.setdefault(R.Database.role(c), R.Database.role(c)))
        T["lparams"].append(tuple(R.display_parts(parts(x)) for x in (c.get("lparams") or ())))  # name ids -> strings
        internal.append(1 if c.get("is_internal") else 0)
        reserved.append(1 if c.get("is_reserved") else 0)
T["internal"], T["reserved"] = internal, reserved
print("constants", len(T["name"]), file=sys.stderr)
with open(OUT, "wb") as fh:
    pickle.dump(T, fh, protocol=pickle.HIGHEST_PROTOCOL)
