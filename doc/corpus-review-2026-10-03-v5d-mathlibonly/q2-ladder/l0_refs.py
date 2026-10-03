"""Which of a statement's ancestors does its L0 print reference? v5d-mathlibonly, served statements whose
print was accepted at L0 with a verdict other than defeq_inst (the prints the cheap option keeps).
  T = constants the statement's kernel term references (rows.jsonl references, side 1 or 3)
  S = constants the print carries a span to (kinds head, head_abbrev, notation)
"""
import json, statistics
from collections import Counter
R = "/data/scmd/scratch/v5d/ml-review/release"
FAITHFUL = {"exact", "alpha", "alpha_norm", "alpha_univ", "alpha_aux"}
ok = {}
for line in open(f"{R}/text/rows.jsonl"):
    t = json.loads(line)
    if t["status"] == "ok":
        ok[t["row"]] = t["c"]
spans = {}
for line in open(f"{R}/text/renders.jsonl"):
    if '"form":"stmt"' not in line:
        continue
    r = json.loads(line)
    if r["level"] != 0 or r["status"] not in FAITHFUL:
        continue
    spans[r["c"]] = {s[3] for s in r["spans"] if s[2] in ("head", "head_abbrev", "notation") and s[3] is not None}
nT, nS, nST, frac = [], [], [], []
hidden_roles, shown_roles, extra = Counter(), Counter(), 0
tot_T = tot_ST = 0
for line in open(f"{R}/rows.jsonl"):
    r = json.loads(line)
    c = ok.get(r["row"])
    if c is None or c not in spans:
        continue
    T = {cid: role for cid, role, side in r["references"] if side in (1, 3)}
    S = spans[c]
    st = S & T.keys()
    nT.append(len(T)); nS.append(len(S)); nST.append(len(st))
    if T:
        frac.append(len(st) / len(T))
    tot_T += len(T); tot_ST += len(st)
    for cid, role in T.items():
        (shown_roles if cid in S else hidden_roles)[role] += 1
    extra += len(S - T.keys())
def q(xs, p):
    xs = sorted(xs); return xs[min(len(xs) - 1, int(p * len(xs)))]
n = len(nT)
print(f"statements: {n:,} (served, L0 print reads back as the same term)")
print(f"ancestors in the kernel term (distinct): median {q(nT,.5)}, p90 {q(nT,.9)}, mean {statistics.fmean(nT):.1f}")
print(f"of them carried by a span in the print:  median {q(nST,.5)}, p90 {q(nST,.9)}, mean {statistics.fmean(nST):.1f}")
print(f"share of ancestors the print references: overall {tot_ST/tot_T:.1%}, per-statement median {q(frac,.5):.1%}")
th = sum(hidden_roles.values()); ts = sum(shown_roles.values())
print("not in the print, by role: " + ", ".join(f"{k} {v/th:.1%}" for k, v in hidden_roles.most_common(6)))
print("in the print, by role:     " + ", ".join(f"{k} {v/ts:.1%}" for k, v in shown_roles.most_common(6)))
print(f"spans to a constant that is not a reference of the statement: {extra:,}")
