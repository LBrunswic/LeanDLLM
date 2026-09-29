"""CLAIM 2 extras: (a) counterfactual — the misfiled type records rendered under the TYPE's name;
(b) is reviewer 03's 1-in-5-file sample figure (43/636 structures, 41/386 classes) within the spread
of 1-in-5 file samples of the full population?"""
import pickle, numpy as np, random, re, sys
sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
from scmd.data.premise import premise_rest, SOURCE
from collections import Counter
rx = pickle.load(open('records_extract.pkl', 'rb')); td = rx['typedecls']
names = pickle.load(open('names.pkl', 'rb'))['names']; nid = {n: i for i, n in enumerate(names)}
occ = np.load('idx.npz')['occ']; srcs = np.load('render.npz')['srcs']
UNIV = re.compile(r"\.\{[^}]*\}$")
def classify(full, src):
    w = UNIV.sub("", (src or "").strip())
    if w.startswith("_root_."): w = w[7:]
    if full == w or full.endswith("." + w): return "own", w, ""
    k = full.find(w + ".") if w else -1
    while k > 0 and full[k - 1] != ".": k = full.find(w + ".", k + 1)
    if w and (k == 0 or (k > 0 and full[k - 1] == ".")): return "aux", w, full[k + len(w) + 1:]
    return "other", w, ""
cf, cfo, seen = Counter(), Counter(), set()
for t in td:
    cls, w, sfx = classify(t['full_name'], t['source_name'])
    if cls != 'aux': continue
    tf = t['full_name'][:len(t['full_name']) - len(sfx) - 1]
    if tf in seen or tf not in nid or srcs[nid[tf]] != 1: continue
    seen.add(tf)
    rest = premise_rest(tf, "X", style=SOURCE, stmt_source=t['stmt_head'])
    k = 'empty' if not rest.strip() else 'nonempty'
    cf[k] += 1; cfo[k] += int(occ[nid[tf]])
print("bank-rendered cited types, counterfactual SOURCE rest if filed under the type name:", dict(cf), "occ", dict(cfo))
byfile = {}
for t in td:
    cls, w, sfx = classify(t['full_name'], t['source_name'])
    byfile.setdefault(t['file'], []).append((t['keyword'], cls == 'own'))
files = sorted(byfile)
for kw in ('structure', 'class'):
    v = []
    for s in range(1000):
        rng = random.Random(s)
        pick = [f for f in files if rng.random() < 0.2]
        tot = sum(1 for f in pick for k, o in byfile[f] if k == kw)
        own = sum(1 for f in pick for k, o in byfile[f] if k == kw and o)
        v.append(own / tot)
    v.sort()
    print(kw, "1-in-5 file samples over 1000 seeds: own frac min %.3f p0.5 %.3f p50 %.3f p99.5 %.3f max %.3f" % (v[0], v[5], v[500], v[994], v[-1]))
print("reviewer03 sample: structures 43/636 = %.3f, classes 41/386 = %.3f" % (43 / 636, 41 / 386))
