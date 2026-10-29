"""s1 — project constants.jsonl onto what the accounting lane needs (streamed).

Writes out/target_consts.jsonl: one compact line per TARGET-zone constant (any kind), with its
joined name, flags, range and role; and out/s1_constants.json: counts by zone/kind/flags.
Names are decoded from names.jsonl (name id = line index + 1; 0 = anonymous).
"""
import collections
import json
import sys
from pathlib import Path

REL = Path("/data/scmd/scratch/v5d/ml-review/release")
OUT = Path("/data/scmd/scratch/v5d/ml-review/lanes/accounting/out")

# names: keep (parent, kind, part) for every name, decode lazily with a memo for needed ids
parent, part = [0], [None]
with open(REL / "names.jsonl", "rb") as fh:
    for line in fh:
        p, k, s = json.loads(line)
        parent.append(p)
        part.append(str(s))
print("names", len(parent) - 1, file=sys.stderr)


def name_str(i):
    out = []
    while i:
        out.append(part[i])
        i = parent[i]
    return ".".join(reversed(out))


FLAGS = ("is_projection", "is_instance", "is_reserved", "is_internal", "is_prop_type", "private",
         "protected", "is_class", "is_matcher", "is_aux_recursor", "is_no_confusion", "has_value")
by_zone_kind = collections.Counter()
target_kind_prop = collections.Counter()
prop_method = collections.Counter()
n = 0
with open(REL / "constants.jsonl", "rb") as fh, open(OUT / "target_consts.jsonl", "w") as fo:
    for line in fh:
        c = json.loads(line)
        n += 1
        by_zone_kind[(c["zone"], c["kind"])] += 1
        if c["zone"] != "target":
            continue
        prop_method[(c["kind"], c.get("prop_method"))] += 1
        target_kind_prop[(c["kind"], c["is_prop_type"], c["is_internal"], c["range"] is not None)] += 1
        rec = {"id": c["id"], "n": name_str(c["name"]), "k": c["kind"], "m": c["module"],
               "r": c["range"], "role": c["role"], "pm": c.get("prop_method"),
               "un": name_str(c["user_name"]) if c["user_name"] != c["name"] else None}
        for f in FLAGS:
            if c.get(f):
                rec[f] = True
        fo.write(json.dumps(rec, ensure_ascii=False) + "\n")

summary = {
    "n_constants": n,
    "by_zone_kind": {f"{z}|{k}": v for (z, k), v in sorted(by_zone_kind.items())},
    "target_by_kind_prop_internal_hasrange": {f"{k}|prop={p}|internal={i}|range={r}": v
                                             for (k, p, i, r), v in sorted(target_kind_prop.items())},
    "target_prop_method": {f"{k}|{pm}": v for (k, pm), v in sorted(prop_method.items(), key=str)},
}
(OUT / "s1_constants.json").write_text(json.dumps(summary, indent=1))
print(json.dumps(summary, indent=1))
