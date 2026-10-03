"""s7 — the kernel layer, streamed from rows.jsonl (and dag/alpha.b16, dag/merkle.b16 by mmap).

- partition sizes: |premises|, |vocabulary|, |ambient|, references by role and side
- axioms: the distribution of transitive-axiom sets; flags
- sizes: quantiles of every `sizes` field, and the largest rows
- exact duplicates, kernel level: rows whose (statement, proof) alpha digests are equal (alpha
  drops binder names), and whose statement alone is equal
- exact duplicates, text level: ok rows whose stmt render text and stored canonical proof text are
  byte-identical (renders.jsonl streamed for ok rows' stmt renders only)
Writes out/s7_kernel.json and out/dup_groups.jsonl.
"""
import collections
import hashlib
import json
import mmap
from pathlib import Path

REL = Path("/data/scmd/scratch/v5d/ml-review/release")
OUT = Path("/data/scmd/scratch/v5d/ml-review/lanes/accounting/out")

fa = open(REL / "dag" / "alpha.b16", "rb")
alpha = mmap.mmap(fa.fileno(), 0, access=mmap.ACCESS_READ)
fm = open(REL / "dag" / "merkle.b16", "rb")
merkle = mmap.mmap(fm.fileno(), 0, access=mmap.ACCESS_READ)


def dig(mm, e):
    return mm[16 * e:16 * e + 16]


SIZE_KEYS = None
sizes = collections.defaultdict(list)
role_tot = collections.Counter()
side_tot = collections.Counter()
role_side = collections.Counter()
axset = collections.Counter()
flags = collections.Counter()
n_prem, n_voc, n_amb = [], [], []
by_alpha = collections.defaultdict(list)
by_alpha_stmt = collections.defaultdict(list)
by_merkle = collections.defaultdict(list)
row_name, row_mod = [], []
top = {k: [] for k in ("proof_tree", "statement_tree", "proof_nodes", "n_premises", "proof_depth")}
prem_not_in_refs = 0
rows_prem_eq_refs_premise = 0
with open(REL / "rows.jsonl", "rb") as fh:
    for k, line in enumerate(fh):
        r = json.loads(line)
        row_name.append(r["name"])
        row_mod.append(r["module"])
        s = r["sizes"]
        if SIZE_KEYS is None:
            SIZE_KEYS = sorted(s)
        for key in SIZE_KEYS:
            sizes[key].append(s[key])
        for key in top:
            top[key].append((s[key], k))
            if len(top[key]) > 400:
                top[key].sort(reverse=True)
                del top[key][20:]
        n_prem.append(len(r["premises"]))
        n_voc.append(len(r["vocabulary"]))
        n_amb.append(len(r["ambient"]))
        pr = set()
        for c, role, side in r["references"]:
            role_tot[role] += 1
            side_tot[side] += 1
            role_side[(role, side)] += 1
            if role == "premise":
                pr.add(c)
        if pr == set(r["premises"]):
            rows_prem_eq_refs_premise += 1
        axset[tuple(r["axioms"])] += 1
        for f, v in r["flags"].items():
            if v:
                flags[f] += 1
        a = dig(alpha, r["statement"]) + dig(alpha, r["proof"])
        by_alpha[a].append(k)
        by_alpha_stmt[dig(alpha, r["statement"])].append(k)
        by_merkle[dig(merkle, r["statement"]) + dig(merkle, r["proof"])].append(k)


def q(v):
    v = sorted(v)
    n = len(v)
    return {"min": v[0], "p10": v[n // 10], "p25": v[n // 4], "p50": v[n // 2], "p75": v[3 * n // 4],
            "p90": v[9 * n // 10], "p99": v[99 * n // 100], "max": v[-1], "mean": round(sum(v) / n, 2)}


# ---- text-level duplicates: ok rows --------------------------------------------------------------
T = {}
with open(REL / "text" / "rows.jsonl", "rb") as fh:
    for line in fh:
        t = json.loads(line)
        if t["status"] == "ok":
            T[t["c"]] = (t["row"], hashlib.sha256(t["proof"].encode()).digest())
stmt_hash = {}
with open(REL / "text" / "renders.jsonl", "rb") as fh:
    for line in fh:
        i = line.index(b",", 5)
        c = int(line[5:i])
        if c not in T:
            continue
        o = json.loads(line)
        if o["form"] == "stmt":
            stmt_hash[c] = hashlib.sha256((o["text"] or "").encode()).digest()
by_text = collections.defaultdict(list)
by_text_stmt = collections.defaultdict(list)
for c, (row, ph) in T.items():
    sh = stmt_hash.get(c)
    if sh is None:
        continue
    by_text[sh + ph].append(row)
    by_text_stmt[sh].append(row)

kdup = [v for v in by_alpha.values() if len(v) > 1]
mdup = [v for v in by_merkle.values() if len(v) > 1]
sdup = [v for v in by_alpha_stmt.values() if len(v) > 1]
tdup = [v for v in by_text.values() if len(v) > 1]
tsdup = [v for v in by_text_stmt.values() if len(v) > 1]
with open(OUT / "dup_groups.jsonl", "w") as fo:
    for kind, groups in (("kernel_alpha_stmt_proof", kdup), ("text_stmt_proof", tdup)):
        for g in sorted(groups, key=len, reverse=True):
            fo.write(json.dumps({"kind": kind, "rows": g, "names": [row_name[x] for x in g],
                                 "modules": [row_mod[x] for x in g]}, ensure_ascii=False) + "\n")

out = {
    "n_rows": len(row_name),
    "sizes": {k: q(v) for k, v in sizes.items()},
    "n_premises": q(n_prem), "n_vocabulary": q(n_voc), "n_ambient": q(n_amb),
    "rows_without_premises": sum(1 for x in n_prem if x == 0),
    "rows_premises_equal_premise_role_refs": rows_prem_eq_refs_premise,
    "sum_premises": sum(n_prem), "sum_vocabulary": sum(n_voc),
    "references_by_role": dict(role_tot.most_common()), "references_by_side": dict(side_tot),
    "role_by_side": {f"{r}|{s}": v for (r, s), v in sorted(role_side.items())},
    "axiom_sets": [[list(a), v] for a, v in axset.most_common()],
    "flags": dict(flags),
    "top": {k: [[s, row_name[i], row_mod[i]] for s, i in sorted(v, reverse=True)[:12]] for k, v in top.items()},
    "dup_kernel_alpha": {"groups": len(kdup), "rows_in_groups": sum(map(len, kdup)),
                         "excess_rows": sum(len(g) - 1 for g in kdup), "largest": max(map(len, kdup)) if kdup else 0},
    "dup_kernel_merkle": {"groups": len(mdup), "rows_in_groups": sum(map(len, mdup))},
    "dup_kernel_alpha_statement_only": {"groups": len(sdup), "rows_in_groups": sum(map(len, sdup)),
                                        "excess_rows": sum(len(g) - 1 for g in sdup)},
    "dup_text_ok": {"n_ok_with_stmt": len(stmt_hash), "groups": len(tdup), "rows_in_groups": sum(map(len, tdup)),
                    "excess_rows": sum(len(g) - 1 for g in tdup), "largest": max(map(len, tdup)) if tdup else 0},
    "dup_text_ok_statement_only": {"groups": len(tsdup), "rows_in_groups": sum(map(len, tsdup)),
                                   "excess_rows": sum(len(g) - 1 for g in tsdup)},
    "group_size_hist_kernel": dict(collections.Counter(len(g) for g in kdup)),
    "group_size_hist_text": dict(collections.Counter(len(g) for g in tdup)),
}
(OUT / "s7_kernel.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
print(json.dumps({k: v for k, v in out.items() if k not in ("top",)}, indent=1, ensure_ascii=False)[:9000])
