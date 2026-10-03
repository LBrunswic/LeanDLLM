"""s8 — which premises does the sufficiency check actually axiomatise?

`Verify.lean` `sufficiency` replaces premise constants only inside the target theorem's own value
(`v.replace`, Verify.lean:201) and counts as `n_axiomatised` the substituted constants that occur in
it (Verify.lean:205-206). Premises that PREMISE RULE v1 reaches only through the theorem's internal
auxiliaries (`_proof_N`, `_simp_N`, matchers ...) stay real inside those auxiliaries.

Test: for every row, walk its proof DAG (children per scmdb.dag.CHILDREN, never descending into a
constant) and collect the constants that occur DIRECTLY; intersect with the row's premises. If the
hypothesis is right, the sum of direct premises equals ROUNDTRIP.json's n_premises_axiomatised
(1,544,231) exactly, and the rest are reached only through auxiliaries.
Writes out/s8_suff_coverage.json.
"""
import collections
import json
import mmap
import random
from pathlib import Path

REL = Path("/data/scmd/scratch/v5d/ml-review/release")
OUT = Path("/data/scmd/scratch/v5d/ml-review/lanes/accounting/out")
CHILDREN = {3: (0, 1), 4: (2, 3), 5: (2, 3), 6: (1, 2, 3), 9: (1,), 10: (2,)}

handles = []


def col(name, code):
    fh = open(REL / "dag" / name, "rb")
    handles.append(fh)
    return memoryview(mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)).cast(code)


tag = col("tag.u8", "b")
F = [col(f"f{k}.i64", "q") for k in range(5)]

const_of_name = {}
internal = []
with open(REL / "constants.jsonl", "rb") as fh:
    for line in fh:
        c = json.loads(line)
        const_of_name[c["name"]] = c["id"]
        internal.append(c["is_internal"])
print("constants", len(const_of_name))

tot_prem = tot_direct = 0
rows_with_indirect = 0
indirect_only_examples = []
hist = collections.Counter()
rng = random.Random(20261003)
with open(REL / "rows.jsonl", "rb") as fh:
    for k, line in enumerate(fh):
        r = json.loads(line)
        prem = set(r["premises"])
        if not prem:
            continue
        seen = set()
        st = [r["proof"]]
        direct = set()
        while st:
            v = st.pop()
            if v in seen:
                continue
            seen.add(v)
            t = tag[v]
            if t == 2:
                c = const_of_name.get(F[0][v])
                if c is not None:
                    direct.add(c)
                continue
            for f in CHILDREN.get(t, ()):
                st.append(F[f][v])
        d = prem & direct
        tot_prem += len(prem)
        tot_direct += len(d)
        ind = len(prem) - len(d)
        hist[min(ind, 10)] += 1
        if ind:
            rows_with_indirect += 1
            if len(indirect_only_examples) < 2000:
                indirect_only_examples.append((r["name"], len(prem), ind))
        if k % 50000 == 0:
            print(k, tot_prem, tot_direct, flush=True)

out = {"sum_premises": tot_prem, "sum_premises_direct_in_proof": tot_direct,
       "sum_premises_only_via_aux_or_statement": tot_prem - tot_direct,
       "roundtrip_n_premises_axiomatised": 1544231,
       "equal": tot_direct == 1544231,
       "rows_with_some_premise_not_axiomatised": rows_with_indirect,
       "hist_not_axiomatised_per_row(capped10)": dict(sorted(hist.items())),
       "examples": rng.sample(indirect_only_examples, 25)}
(OUT / "s8_suff_coverage.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
print(json.dumps(out, indent=1, ensure_ascii=False))
