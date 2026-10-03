"""Simulate the maintainer's Galton-Watson cut over v5d-mathlibonly's type-reference DAG (2026-10-03).

THE CUT, per target T (a served statement):
  - T is shown. A shown constant whose L0 print reads back as the same term (any verdict but
    defeq_inst: the rulings on A-3 and A-6) is a LEAF: its ancestors are not unfolded.
  - A shown constant whose L0 print does not read back is UNFOLDED: every constant its TYPE references
    (constants.jsonl `type_refs`, explicit and implicit alike) is shown. The DAG is shared, so a
    constant is shown once per cut however many paths reach it.
  - Repeat until nothing is left to unfold.
A constant with no print in this release cannot be judged; it is treated as unfolded (pessimistic)
and counted.

TWO COMPLEXITIES per cut:
  1. The DAG shown: constants shown, constants unfolded, reference edges drawn (the type_refs of
     every unfolded constant), and generations.
  2. The total length of the types shown:
     - a leaf is shown by its L0 print: characters of the stored text, which IS the L0 print;
     - an unfolded constant is shown by its kernel type, as a shared term (distinct DAG nodes) and,
       for comparison, written out (tree nodes). Its L0 print is not stored by this release (only
       the rung that read back is); the stored print's length is reported as an upper bound.
BASELINES on a seeded subsample: depth 1 (the target and every constant its type references) and
the whole past cone (the closure of type_refs).
"""
import json, random, statistics, sys, time
from collections import Counter, defaultdict
from array import array
import numpy as np

REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/q2-ladder"
FAITHFUL = {"exact", "alpha", "alpha_norm", "alpha_univ", "alpha_aux"}
MAX_TARGETS = int(sys.argv[1]) if len(sys.argv) > 1 else 10**9
CONE_SAMPLE = int(sys.argv[2]) if len(sys.argv) > 2 else 300
t0 = time.time()

def log(*a):
    print(f"[{time.time() - t0:7.1f}s]", *a, flush=True)

# 1. served targets
served = []
for line in open(f"{REL}/text/rows.jsonl"):
    t = json.loads(line)
    if t["status"] == "ok":
        served.append(t["c"])
log("served targets", len(served))

# 2. prints: L0 verdict, and the stored text's length and rung (stmt preferred over sig)
l0_ok, stored_chars, stored_level = {}, {}, {}
for line in open(f"{REL}/text/renders.jsonl"):
    r = json.loads(line)
    c = r["c"]
    if c in l0_ok and r["form"] != "stmt":
        continue
    l0_ok[c] = bool(r["tries"]) and r["tries"][0][1] in FAITHFUL
    stored_chars[c] = len(r["text"])
    stored_level[c] = r["level"]
log("constants with a print", len(l0_ok))

# 3. type references and type roots of every constant (CSR)
off = array("q", [0]); flat = array("q"); type_root = array("q"); role = []
for line in open(f"{REL}/constants.jsonl"):
    o = json.loads(line)
    flat.extend(o["type_refs"]); off.append(len(flat))
    type_root.append(o["type"]); role.append(o.get("role") or o["kind"])
N = len(type_root)
log("constants", N, "type_refs", len(flat))
def refs(c):
    return flat[off[c]:off[c + 1]]

# 4. kernel term sizes, lazily
d = f"{REL}/dag"
TAG = np.memmap(f"{d}/tag.u8", dtype=np.uint8, mode="r")
F = [np.memmap(f"{d}/f{k}.i64", dtype="<i8", mode="r") for k in range(5)]
KIDF = {3: (0, 1), 4: (2, 3), 5: (2, 3), 6: (1, 2, 3), 9: (1,), 10: (2,)}
def kids(v):
    ks = KIDF.get(int(TAG[v]))
    return [int(F[k][v]) for k in ks] if ks else []
tree_memo = {}
def tree_size(root):
    st = [(root, False)]
    while st:
        v, done = st.pop()
        if v in tree_memo:
            continue
        ks = kids(v)
        if done:
            tree_memo[v] = 1 + sum(tree_memo[k] for k in ks)
        else:
            st.append((v, True))
            st.extend((k, False) for k in ks if k not in tree_memo)
    return tree_memo[root]
shared_memo = {}
def shared_size(c):
    s = shared_memo.get(c)
    if s is None:
        seen, st = set(), [type_root[c]]
        while st:
            v = st.pop()
            if v in seen:
                continue
            seen.add(v)
            st.extend(kids(v))
        s = shared_memo[c] = len(seen)
    return s

# 5. the cut
def cut(T):
    gen = {T: 0}
    unfolded, unknown, edges = [], 0, 0
    queue = [] if l0_ok.get(T, False) else [T]
    while queue:
        n = queue.pop()
        unfolded.append(n)
        rs = refs(n)
        edges += len(rs)
        for a in rs:
            if a not in gen:
                gen[a] = gen[n] + 1
                if a not in l0_ok:
                    unknown += 1
                if not l0_ok.get(a, False):
                    queue.append(a)
    leaves = [c for c in gen if l0_ok.get(c, False)]
    by_gen = Counter(gen.values())
    unf_gen = Counter(gen[u] for u in unfolded)
    leaf_chars = sum(stored_chars[c] for c in leaves)
    unf_shared = sum(shared_size(u) for u in unfolded)
    return dict(
        shown=len(gen), unfolded=len(unfolded), leaves=len(leaves), unknown=unknown, edges=edges,
        depth=max(gen.values()),
        leaf_chars=leaf_chars,
        unf_shared=unf_shared,
        unf_tree=sum(tree_size(type_root[u]) for u in unfolded),
        unf_stored_chars=sum(stored_chars.get(u, 0) for u in unfolded),
        # one unit for the whole cut: a print at ~4 characters per token, a term at one symbol per node
        mixed_tokens=round(leaf_chars / 4 + unf_shared),
        # every shown type as a shared kernel term, one symbol per node
        all_shared=sum(shared_size(c) for c in gen),
        by_gen=dict(by_gen), unf_gen=dict(unf_gen),
        unf_roles=Counter(role[u] for u in unfolded))

insuff = [c for c in served if not l0_ok.get(c, False)]
log("insufficient served targets", len(insuff))
rng = random.Random(20261003)
order = insuff[:]
rng.shuffle(order)
order = order[:MAX_TARGETS]
res = []
for i, T in enumerate(order):
    res.append(cut(T))
    if (i + 1) % 2000 == 0:
        log("cuts", i + 1)
log("cuts done", len(res))

# 6. baselines on a seeded subsample of ALL served targets
def cone(T):
    seen, st = {T}, [T]
    while st:
        n = st.pop()
        for a in refs(n):
            if a not in seen:
                seen.add(a); st.append(a)
    return seen
sub = rng.sample(served, CONE_SAMPLE)
base = []
for T in sub:
    c = cone(T)
    d1 = {T, *refs(T)}
    cr = cut(T)
    base.append(dict(cone=len(c), depth1=len(d1), cut=cr["shown"],
                     cone_shared=sum(shared_size(x) for x in c),
                     depth1_shared=sum(shared_size(x) for x in d1),
                     cut_shared=cr["all_shared"]))
log("baselines done")

# 7. summaries
def q(xs, p):
    xs = sorted(xs); return xs[min(len(xs) - 1, int(p * len(xs)))]
def row(name, xs):
    return {"name": name, "median": q(xs, .5), "p90": q(xs, .9), "p99": q(xs, .99), "max": max(xs),
            "mean": round(statistics.fmean(xs), 2)}
summary = {"n_cuts": len(res), "n_insufficient_targets": len(insuff), "n_served": len(served)}
summary["dag"] = [row(k, [r[k] for r in res]) for k in ("shown", "unfolded", "leaves", "edges", "depth", "unknown")]
summary["length"] = [row(k, [r[k] for r in res]) for k in ("leaf_chars", "unf_shared", "unf_tree", "unf_stored_chars", "mixed_tokens", "all_shared")]
# every served target: a target whose L0 print reads back is a cut of one, shown by that print
suff = [c for c in served if l0_ok.get(c, False)]
scale = len(insuff) / len(res)          # the simulated cuts stand for every insufficient target
all_shown = [1] * len(suff) + [r["shown"] for r in res]
all_tokens = [round(stored_chars[c] / 4) for c in suff] + [r["mixed_tokens"] for r in res]
w = [1.0] * len(suff) + [scale] * len(res)
def wq(xs, ws, p):
    pairs = sorted(zip(xs, ws)); tot = sum(ws); acc = 0.0
    for x, wt in pairs:
        acc += wt
        if acc >= p * tot:
            return x
    return pairs[-1][0]
summary["all_served"] = {k: {"median": wq(v, w, .5), "p90": wq(v, w, .9), "p99": wq(v, w, .99), "max": max(v)}
                         for k, v in (("shown", all_shown), ("mixed_tokens", all_tokens))}
maxg = max(r["depth"] for r in res)
gens = []
for g in range(maxg + 1):
    alive = sum(1 for r in res if r["by_gen"].get(g, 0) > 0)
    shown_g = statistics.fmean(r["by_gen"].get(g, 0) for r in res)
    unf_g = statistics.fmean(r["unf_gen"].get(g, 0) for r in res)
    gens.append({"gen": g, "cuts_reaching": alive, "share_reaching": alive / len(res),
                 "mean_shown": shown_g, "mean_unfolded": unf_g})
for i in range(len(gens) - 1):
    a = gens[i]["mean_unfolded"]
    gens[i]["offspring_mean"] = gens[i + 1]["mean_unfolded"] / a if a else None
summary["generations"] = gens
roles = Counter()
for r in res:
    roles.update(r["unf_roles"])
tot = sum(roles.values())
summary["unfolded_roles"] = {k: v / tot for k, v in roles.most_common(8)}
summary["baselines"] = [row(k, [b[k] for b in base]) for k in ("depth1", "cut", "cone", "cut_shared", "depth1_shared", "cone_shared")]
summary["n_baseline"] = len(base)
json.dump(summary, open(f"{OUT}/gw_cut.json", "w"), indent=1)
json.dump(res, open(f"{OUT}/gw_cut_rows.json", "w"))
for k in ("dag", "length", "baselines"):
    print(f"== {k}")
    for r in summary[k]:
        print("  ", r)
print("== all served targets (weighted)", summary["all_served"])
print("== generations")
for g in gens:
    print("  ", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in g.items()})
print("== unfolded roles", {k: round(v, 3) for k, v in summary["unfolded_roles"].items()})
log("done")
