"""VIEW-19, consequence: for each misread occurrence in an EMITTED row whose constant is absent from
that row's gold, is the constant one the kernel proof uses (rows.jsonl `references`, side 2/3)?
A negation's constant should be; an erased simp lemma should not."""
import collections
import json
import re

import numpy as np

O = "/data/scmd/scratch/v5d/ml-review/verify/V-view/out"
SH = "/data/scmd/scratch/v5d/ml-review/lanes/view/shard"
R = "/data/scmd/scratch/v5d/ml-review/release"
C = [json.loads(l) for l in open(f"{O}/v19_candidates.jsonl", encoding="utf-8")]
real = [c for c in C if c["rows"] and not (c["is_projection"] and re.search(r"Config$", c["struct"]))]
pv = np.fromfile(f"{SH}/prov.u16", dtype=np.uint16).astype(np.int64)
row_c = ((pv[0::2] << 16) | pv[1::2]).tolist()
g = np.fromfile(f"{SH}/gold.u16", dtype=np.uint16).astype(np.int64)
go = np.fromfile(f"{SH}/gold.off", dtype=np.int64)
gold_of = {}
for i, c in enumerate(row_c):
    seg = g[go[i]:go[i + 1]]
    gold_of[c] = set(((seg[0::2] << 16) | seg[1::2]).tolist())
src = {}


def shape(c):
    s = src.setdefault(c["module"], open(f"{R}/text/src/{c['module']}.lean", encoding="utf-8").read())
    j = c["s"] - 2
    while s[j] in " \n":
        j -= 1
    simpfam = re.search(r"(simp|simpa|simp_all|dsimp|norm_num|field_simp|simp_arith)[!?]?(\s+only)?(\s+[+-]\w+)*"
                        r"(\s*\(config[^)]*\))?\s*$", c["opener_before"].rstrip())
    return "simp_erase" if (c["opener"] == "[" and simpfam and s[j] in ",[") else "negation"


want = {}
for c in real:
    tc, row = c["rows"][0]
    c["shape2"] = shape(c)
    if tc in gold_of and c["const"] not in gold_of[tc]:
        want.setdefault(row, []).append(c)
refs = {}
with open(f"{R}/rows.jsonl", encoding="utf-8") as fh:
    for i, line in enumerate(fh):
        if i in want:
            k = json.loads(line)
            refs[i] = {r[0]: r[2] for r in k["references"]}
tab = collections.Counter()
ex = collections.defaultdict(list)
for row, cs in want.items():
    for c in cs:
        side = refs[row].get(c["const"])
        k = (c["shape2"], "kernel_ref_side_%s" % side if side else "not_a_kernel_ref")
        tab[k] += 1
        ex[k].append((row, c["name"], c["role"], c["line"].strip()[:120]))
doc = {"emitted_absent_occurrences": sum(tab.values()),
       "by_shape_and_kernel": {f"{a}|{b}": v for (a, b), v in sorted(tab.items())},
       "examples": {f"{a}|{b}": v[:8] for (a, b), v in ex.items()},
       "all_shapes": dict(collections.Counter(c["shape2"] for c in real))}
json.dump(doc, open(f"{O}/v19_kernel.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(doc, indent=1, ensure_ascii=False))

# rows: per (shape, kernel) class
rows_by = collections.defaultdict(set)
for row, cs in want.items():
    for c in cs:
        side = refs[row].get(c["const"])
        rows_by[(c["shape2"], bool(side))].add(row)
doc["rows_by_shape_and_kernel_used"] = {f"{a}|kernel_used={b}": len(v) for (a, b), v in sorted(rows_by.items())}
doc["rows_with_a_kernel_used_constant_absent_from_base"] = len(set().union(*[v for (a, b), v in rows_by.items() if b]))
json.dump(doc, open(f"{O}/v19_kernel.json", "w"), indent=1, ensure_ascii=False)
print(doc["rows_by_shape_and_kernel_used"], doc["rows_with_a_kernel_used_constant_absent_from_base"])
