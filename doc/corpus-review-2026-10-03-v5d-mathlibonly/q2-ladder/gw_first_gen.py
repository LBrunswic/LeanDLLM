"""First generation of the maintainer's Galton-Watson cut: a node whose L0 print does not read back as the
same term is expanded into its ancestors (the kernel term's references); each ancestor is itself expanded
only if its own L0 print does not read back. mu1 = mean number of insufficient ancestors of an
insufficient served statement. An ancestor's print is its `sig` render, or its `stmt` render for a theorem
the source writes; an ancestor with neither has no L0 print in this release and is counted apart."""
import json, statistics
from collections import Counter
R = "/data/scmd/scratch/v5d/ml-review/release"
FAITHFUL = {"exact", "alpha", "alpha_norm", "alpha_univ", "alpha_aux"}
ok = {}
for line in open(f"{R}/text/rows.jsonl"):
    t = json.loads(line)
    if t["status"] == "ok":
        ok[t["row"]] = t["c"]
l0 = {}      # const_id -> L0 print reads back as the same term
for line in open(f"{R}/text/renders.jsonl"):
    r = json.loads(line)
    l0.setdefault(r["c"], r["tries"][0][1] in FAITHFUL if r["tries"] else False)
sig_n = sum(1 for v in l0.values()); sig_ok = sum(1 for v in l0.values() if v)
mu, unknown, nT, ins_roles = [], [], [], Counter()
occ_ok = occ_all = 0
for line in open(f"{R}/rows.jsonl"):
    r = json.loads(line)
    c = ok.get(r["row"])
    if c is None:
        continue
    T = {cid: role for cid, role, side in r["references"] if side in (1, 3)}
    for a in T:
        if a in l0:
            occ_all += 1; occ_ok += l0[a]
    if l0.get(c, True):
        continue                     # this statement's L0 print is sufficient: not expanded
    k = sum(1 for a in T if a in l0 and not l0[a])
    for a, role in T.items():
        if a in l0 and not l0[a]:
            ins_roles[role] += 1
    mu.append(k); unknown.append(sum(1 for a in T if a not in l0)); nT.append(len(T))
def q(xs, p):
    xs = sorted(xs); return xs[min(len(xs) - 1, int(p * len(xs)))]
print(f"constants with an L0 print: {sig_n:,}; L0 reads back as the same term: {sig_ok/sig_n:.1%}")
print(f"ancestor occurrences of served statements with an L0 print: {occ_all:,}; sufficient: {occ_ok/occ_all:.1%}")
print(f"insufficient served statements: {len(mu):,}; ancestors each: median {q(nT,.5)}, mean {statistics.fmean(nT):.1f}")
print(f"mu1 = insufficient ancestors per insufficient statement: mean {statistics.fmean(mu):.3f}, median {q(mu,.5)}, p90 {q(mu,.9)}, share with none {sum(1 for x in mu if x == 0)/len(mu):.1%}")
print(f"ancestors with no L0 print in this release, per insufficient statement: mean {statistics.fmean(unknown):.2f}")
t = sum(ins_roles.values())
print("insufficient ancestors by role: " + ", ".join(f"{k} {v/t:.1%}" for k, v in ins_roles.most_common(6)))
