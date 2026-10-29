"""How the context grows when names are NOT provided (maintainer, 2026-10-03).

THE MODEL. view(r) is row r's type with every constant replaced by an index token pointing at the
row that defines it. A cutoff algorithm (not yet decided) chooses which referenced rows also enter
the context, as their own views. This pass measures the envelope any cutoff lives in: the context
after following references to depth k = 0, 1, 2, ... and to exhaustion (the whole type cone).

TWO VIEW KINDS, each a sequence of symbols in which one constant occurrence is ONE index token:
  term   view(r) = the kernel type, every subterm used twice written once (one symbol per distinct
         DAG node, as gtok's dag_backref). It shows EVERY constant of the type, implicit ones too, so
         following its indices walks `type_refs`.
  hybrid view(r) = the L0 print with indices, when that print reads back as the same term (any
         verdict but defeq_inst); else the term view. A print view shows only the constants the
         print spells (reference spans), so following its indices walks those alone.
A print view's length: one token per reference span (head, head_abbrev, notation), one per local,
and the remaining text cut into words and single symbols (regex \\w+|[^\\w\\s]).
TWO COMPLEXITIES per context: rows in it, and the summed length of their views.
Also re-costed with index tokens: the read-back cut simulated by gw_cut.py.
"""
import json, random, re, statistics, sys, time
from array import array
import numpy as np

REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/q2-ladder"
FAITHFUL = {"exact", "alpha", "alpha_norm", "alpha_univ", "alpha_aux"}
REFK = {"head", "head_abbrev", "notation"}
SAMPLE = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
KMAX = 8
WORD = re.compile(r"\w+|[^\w\s]")
t0 = time.time()
def log(*a):
    print(f"[{time.time() - t0:7.1f}s]", *a, flush=True)

served = []
for line in open(f"{REL}/text/rows.jsonl"):
    t = json.loads(line)
    if t["status"] == "ok":
        served.append(t["c"])
log("served", len(served))

def print_view(r):
    """(tokens, referenced const_ids) of an L0 print with names replaced by index tokens"""
    text = r["text"]
    cover = bytearray(len(text))
    refs, n_ref = set(), 0
    for s, e, kind, cid, _ in r["spans"]:
        if kind in REFK and cid is not None:
            if any(cover[s:e]):
                continue                      # a dotted suffix inside a head already counted
            refs.add(cid); n_ref += 1
            cover[s:e] = b"\x01" * (e - s)
    n_loc = 0
    for s, e, *_ in r["locals"]:
        if not any(cover[s:e]):
            n_loc += 1
            cover[s:e] = b"\x01" * (e - s)
    rest = "".join(ch if not cover[i] else " " for i, ch in enumerate(text))
    return n_ref + n_loc + len(WORD.findall(rest)), refs

pv_tokens, pv_refs = {}, {}
for line in open(f"{REL}/text/renders.jsonl"):
    r = json.loads(line)
    c = r["c"]
    if c in pv_tokens and r["form"] != "stmt":
        continue
    if r["level"] == 0 and r["status"] in FAITHFUL:
        pv_tokens[c], pv_refs[c] = print_view(r)
    else:
        pv_tokens.pop(c, None); pv_refs.pop(c, None)
log("print views", len(pv_tokens))

off = array("q", [0]); flat = array("q"); type_root = array("q")
for line in open(f"{REL}/constants.jsonl"):
    o = json.loads(line)
    flat.extend(o["type_refs"]); off.append(len(flat)); type_root.append(o["type"])
log("constants", len(type_root))
def term_refs(c):
    return flat[off[c]:off[c + 1]]

d = f"{REL}/dag"
TAG = np.memmap(f"{d}/tag.u8", dtype=np.uint8, mode="r")
F = [np.memmap(f"{d}/f{k}.i64", dtype="<i8", mode="r") for k in range(5)]
KIDF = {3: (0, 1), 4: (2, 3), 5: (2, 3), 6: (1, 2, 3), 9: (1,), 10: (2,)}
shared_memo = {}
def term_tokens(c):
    s = shared_memo.get(c)
    if s is None:
        seen, st = set(), [type_root[c]]
        while st:
            v = st.pop()
            if v in seen:
                continue
            seen.add(v)
            ks = KIDF.get(int(TAG[v]))
            if ks:
                st.extend(int(F[k][v]) for k in ks)
        s = shared_memo[c] = len(seen)
    return s

def view(c, kind):
    if kind == "hybrid" and c in pv_tokens:
        return pv_tokens[c], pv_refs[c]
    return term_tokens(c), term_refs(c)

def growth(T, kind):
    """rows and tokens of the context after depth 0..KMAX, and at exhaustion"""
    depth = {T: 0}
    frontier = [T]
    rows_k, tok_k = [], []
    rows, toks, k = 0, 0, 0
    while True:
        nxt = []
        for c in frontier:
            t, rs = view(c, kind)
            rows += 1; toks += t
            for a in rs:
                if a not in depth:
                    depth[a] = k + 1; nxt.append(a)
        if k <= KMAX:
            rows_k.append(rows); tok_k.append(toks)
        if not nxt:
            break
        frontier, k = nxt, k + 1
    while len(rows_k) <= KMAX:
        rows_k.append(rows); tok_k.append(toks)
    return rows_k, tok_k, rows, toks, k

rng = random.Random(20261003)
sample = rng.sample(served, min(SAMPLE, len(served)))
res = {"term": [], "hybrid": []}
for i, T in enumerate(sample):
    for kind in res:
        res[kind].append(growth(T, kind))
    if (i + 1) % 5000 == 0:
        log("statements", i + 1)
log("growth done")

def q(xs, p):
    xs = sorted(xs); return xs[min(len(xs) - 1, int(p * len(xs)))]
summary = {"n": len(sample), "kmax": KMAX, "views": {}}
for kind, rs in res.items():
    tab = []
    for k in range(KMAX + 1):
        rows = [r[0][k] for r in rs]; toks = [r[1][k] for r in rs]
        tab.append({"depth": k, "rows": [q(rows, .5), q(rows, .9), q(rows, .99), max(rows)],
                    "tokens": [q(toks, .5), q(toks, .9), q(toks, .99), max(toks)],
                    "exhausted": sum(1 for r in rs if r[4] <= k) / len(rs)})
    cone_rows = [r[2] for r in rs]; cone_toks = [r[3] for r in rs]; cone_depth = [r[4] for r in rs]
    tab.append({"depth": "cone", "rows": [q(cone_rows, .5), q(cone_rows, .9), q(cone_rows, .99), max(cone_rows)],
                "tokens": [q(cone_toks, .5), q(cone_toks, .9), q(cone_toks, .99), max(cone_toks)],
                "cone_depth": [q(cone_depth, .5), q(cone_depth, .9), q(cone_depth, .99), max(cone_depth)]})
    summary["views"][kind] = tab

# the read-back cut of gw_cut.py, re-costed with index tokens (hybrid lengths: a leaf by its print view,
# an unfolded constant by its term view); its row sets are re-derived here for the same sample
FAITH = set(pv_tokens)
def readback_cut(T):
    shown = {T}
    queue = [] if T in FAITH else [T]
    while queue:
        n = queue.pop()
        for a in term_refs(n):
            if a not in shown:
                shown.add(a)
                if a not in FAITH:
                    queue.append(a)
    return len(shown), sum(view(c, "hybrid")[0] for c in shown)
rb = [readback_cut(T) for T in sample]
summary["readback_cut"] = {"rows": [q([r[0] for r in rb], p) for p in (.5, .9, .99)] + [max(r[0] for r in rb)],
                           "tokens": [q([r[1] for r in rb], p) for p in (.5, .9, .99)] + [max(r[1] for r in rb)]}
# one view alone, for scale: the statement's own view, by kind
for kind in ("term", "hybrid"):
    own = [view(T, kind)[0] for T in sample]
    summary[f"own_view_{kind}"] = [q(own, .5), q(own, .9), q(own, .99), max(own)]
json.dump(summary, open(f"{OUT}/view_growth.json", "w"), indent=1)
for kind, tab in summary["views"].items():
    print(f"== {kind} views (median, p90, p99, max)")
    for row in tab:
        print("  ", row)
print("== read-back cut, index tokens:", summary["readback_cut"])
print("== the statement's own view: term", summary["own_view_term"], "hybrid", summary["own_view_hybrid"])
log("done")
