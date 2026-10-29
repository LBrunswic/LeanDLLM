"""VIEW-19: classify my source-coordinate candidates (v19_scan.py) and join them to the shard.

- genuine configuration field: a projection of a structure whose name ends in `Config` (the
  tactic configuration structures: Lean.Meta.Simp.Config, ApplyConfig, DecideConfig, ...);
- otherwise a real constant, by shape:
  * simp_erase: `-foo` whose nearest unclosed bracket is `[` (a simp-family lemma list);
  * minus: `-foo` anywhere else (a negation in a term);
  * plus: `+foo`;
  * named: `(foo :=`.
Then, per occurrence, whether its row was emitted by the view (the shard's prov const_ids) and
whether the constant is in that emitted row's gold (gold.u16), i.e. whether the row's BASE holds it
anyway through another denoting occurrence."""
import collections
import json
import random
import re

import numpy as np

O = "/data/scmd/scratch/v5d/ml-review/verify/V-view/out"
SH = "/data/scmd/scratch/v5d/ml-review/lanes/view/shard"
C = [json.loads(l) for l in open(f"{O}/v19_candidates.jsonl", encoding="utf-8")]
ok = [c for c in C if c["rows"] and not c["in_case_alt"]]

pv = np.fromfile(f"{SH}/prov.u16", dtype=np.uint16).astype(np.int64)
row_c = ((pv[0::2] << 16) | pv[1::2]).tolist()
g = np.fromfile(f"{SH}/gold.u16", dtype=np.uint16).astype(np.int64)
go = np.fromfile(f"{SH}/gold.off", dtype=np.int64)
gold_of = {}
for i, c in enumerate(row_c):
    seg = g[go[i]:go[i + 1]]
    gold_of[c] = set(((seg[0::2] << 16) | seg[1::2]).tolist())


def genuine(c):
    return c["is_projection"] and re.search(r"Config$", c["struct"]) is not None


def shape(c):
    if c["shape"] == "named":
        return "named"
    if c["shape"] == "+":
        return "plus"
    return "simp_erase" if c["opener"] == "[" else "minus"


cls = collections.Counter()
real = []
for c in ok:
    if genuine(c):
        cls["genuine_config"] += 1
    else:
        c["cls"] = shape(c)
        real.append(c)
cls["real"] = len(real)
gen = [c for c in ok if genuine(c)]
doc = {"fires_in_ok_proofs": len(ok), "classes": dict(cls),
       "genuine_constants": len({c["const"] for c in gen}),
       "genuine_structs": dict(collections.Counter(c["struct"] for c in gen).most_common())}
row_of = lambda c: c["rows"][0][0]  # noqa: E731  (target const of the row)
emitted = set(row_c)
by = collections.Counter(c["cls"] for c in real)
doc["real"] = {"occurrences": len(real), "constants": len({c["const"] for c in real}),
               "ok_rows": len({row_of(c) for c in real}),
               "emitted_rows": len({row_of(c) for c in real if row_of(c) in emitted}),
               "by_shape": dict(by),
               "occ_in_emitted_rows": sum(1 for c in real if row_of(c) in emitted)}
# in BASE anyway?
inb = collections.Counter()
absent_rows = set()
for c in real:
    r = row_of(c)
    if r not in emitted:
        continue
    k = "in_gold" if c["const"] in gold_of[r] else "absent_from_gold"
    inb[(c["cls"], k)] += 1
    if k == "absent_from_gold":
        absent_rows.add(r)
doc["emitted_by_shape_and_base"] = {f"{a}|{b}": v for (a, b), v in sorted(inb.items())}
doc["emitted_rows_with_an_absent_constant"] = len(absent_rows)
doc["emitted_absent_occurrences"] = sum(v for (a, b), v in inb.items() if b == "absent_from_gold")
doc["emitted_absent_constants"] = len({c["const"] for c in real if row_of(c) in emitted
                                       and c["const"] not in gold_of[row_of(c)]})
doc["top_real_constants"] = collections.Counter(c["name"] for c in real).most_common(25)
doc["simp_erase_tactics"] = collections.Counter(
    re.findall(r"([A-Za-z_][A-Za-z_!?']*(?: only)?)\s*$", c["opener_before"].rstrip())[-1:][0]
    if re.findall(r"([A-Za-z_][A-Za-z_!?']*(?: only)?)\s*$", c["opener_before"].rstrip()) else "?"
    for c in real if c["cls"] == "simp_erase").most_common(20)
rng = random.Random(20261003)
sample = {}
for k in ("simp_erase", "minus", "named", "plus"):
    xs = [c for c in real if c["cls"] == k]
    sample[k] = rng.sample(xs, min(len(xs), {"simp_erase": 15, "minus": 12, "named": 3, "plus": 3}[k]))
doc["sample"] = {k: [{"module": c["module"], "row": c["rows"][0][1], "target_const": row_of(c),
                      "emitted": row_of(c) in emitted,
                      "in_gold": (c["const"] in gold_of[row_of(c)]) if row_of(c) in emitted else None,
                      "name": c["name"], "role": c["role"], "line": c["line"], "col": c["col"]}
                     for c in v] for k, v in sample.items()}
json.dump(doc, open(f"{O}/v19_analyze.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps({k: v for k, v in doc.items() if k != "sample"}, indent=1, ensure_ascii=False))
