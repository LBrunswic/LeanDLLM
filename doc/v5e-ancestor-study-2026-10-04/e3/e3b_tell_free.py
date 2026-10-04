"""E3b (v5e extended ancestor study, 2026-10-04): TELL-FREE context budgets and distractor draws.
A follow-up to E3 (e3_cutoff_policies.py): same instrument, seed and examples.

E3 found that every target-first budget (P1, P5@K) tells gold from distractors (within-example AUC
0.74-0.94): it shows the target's neighbourhood, which the gold premises share. Here:

1. SYMMETRIC BUDGETS: the context is a function of {target} u BASE that treats every row alike (no
   proof, no W). D1(r) = r's type_refs that are neither instances nor projections (the rule's D1),
   r itself and the rows of {target} u BASE excluded, ranked most specific first (ascending number
   of constants whose type mentions it, then const id): the same ranking for every row.
     SYM@c        the union over r in {target} u BASE of the first c rows of D1(r), c = 1, 2, 4;
                  a row two lists share is shown once.
     SYM-total@C  C rows (16, 32, 64) dealt round-robin over {target} u BASE in a seeded order (a
                  per-statement shuffle of the sorted rows): each row in its turn adds the next row
                  of its D1 not yet shown, until C rows are shown or every list is spent.
     P5@K         E3's target-first reference: the first K rows (16, 32, 64) of P3's order (the
                  T+E_eq cone of {target} u BASE, the target's D1 first), an instance fill when P3
                  is shorter than K.
     P0           no context.
2. DISTRACTOR DRAWS, |D| = max(8, |W|), from G (the constants gold for some served row), per
   statement and seeded:
     U  E3's draw: uniform over G's distinct constants within the stratum (role, floor(log2 term
        length)) of each member of W (extra strata from uniformly chosen members of W when |W| < 8;
        from all served rows' gold occurrences when W is empty). Reproduces E3's BASE exactly.
     F  frequency-weighted: the same strata, a constant drawn with probability proportional to the
        number of served rows it is gold for (matched to the gold popularity distribution).
     H  retrieval-hard, from the target's neighbourhood: G's constants scored by BM25 over
        type_refs against the target statement's type_refs (documents = G's type_refs as sets, idf
        over G, k1 = 1.2, b = 0.75), W and the target excluded, drawn within the SAME strata as U
        (role and length matched: an unmatched trial drew longer types, a length tell of AUC 0.70).
          H_top    each draw takes the best-scoring unused candidate of its stratum;
          H_match  each draw takes the unused candidate whose score is nearest the score of the
                   gold member the stratum came from (a zero score: a uniform zero-score member),
                   so distractors are as related to the target as the gold is (H_top overshoots).
        A stratum with no candidate falls back to the nearest length bucket of the role, then the
        role, then the U draw; an empty W draws H_match as H_top.
METRICS per draw and policy: E3's rows, tokens (term; hybrid = the D10 L0 print else the term
view) and out-of-context indices (distinct, row-index pairs); D1-OF-TARGET coverage: the share of
examples whose every D1 row of the target not in BASE is in the context (all; and the mean share
of those rows shown), by family (print: the target's L0 print is D10-faithful); C8 LEAK: AUC of
gold vs distractor BASE rows for n_rel (shown rows related to the row by the policy's relations)
and for the combined cross-fitted logistic score (n_rel, carries shown equations, term and hybrid
length, role), pooled and within-example; per draw, the diagnostics no policy exposes (gold
popularity, in the target's read-set). NEGATIVE CONTROLS: on a subsample, every policy is
recomputed with BASE handed over shuffled beside a permuted labelling (contexts must be
byte-identical), and the combined score is refitted on labels permuted within each example (its
AUC must sit at 0.5).
GATE: a variant passes the tell bound when its within-example combined AUC, FOLDED (max(a, 1 - a):
a ranking that sets gold below distractors tells as much as one above), is <= 0.55 (the [S43e]
"surface probe, folded <= 0.55" gate's analogue).

W (gold write-set) is E3's instrument: m2_m6_slates.py's proof_refs with the classifier E3 ran,
the pre-ddeae85 `occurrence_kind` (LeanDLLM-v5d-view/scmd/data/view/source.py, sha256 cb0a6fd2...,
equal to ddeae85^'s), loaded by file path. The current classifier (LeanDLLM-v5e, ddeae85: a simp
erasure or a negation denotes its constant) is applied to the same records, and how many write-sets
it changes is reported. Module records are read through E3's line filter.
Read-only over the v5d-mathlibonly release; nothing is written outside the scratch directory.
Usage: PYTHONPATH=/home/maxbrain/LeanDLLM-v5e e3b_tell_free.py [SAMPLE] [TAG] [CTRL_N] [trial]
> TAG.txt; writes TAG.json. `trial` reads only the sampled rows' modules (G is then partial).
"""
import bisect, hashlib, importlib.util, json, math, random, re, sys, time, types
from array import array
from collections import Counter, defaultdict
import numpy as np
from scmd.data.vendor import scmdb_reader as R
from scmd.data.view import source as NEW

REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5e/ancestors"
SAMPLE = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
TAG = sys.argv[2] if len(sys.argv) > 2 else "e3b_tell_free"
CTRL_N = int(sys.argv[3]) if len(sys.argv) > 3 else 2000
TRIAL = len(sys.argv) > 4 and sys.argv[4] == "trial"
SEED = 20261004
FAITHFUL = {"exact", "alpha", "alpha_univ"}          # D10
REFK = {"head", "head_abbrev", "notation"}
WORD = re.compile(r"\w+|[^\w\s]")
EQRE = re.compile(r"eq_\d+|eq_def|eq_unfold")
GATE = 0.55
OLD_SRC = "/home/maxbrain/LeanDLLM-v5d-view/scmd/data/view/source.py"
t0 = time.time()
def log(*a):
    print(f"[{time.time() - t0:7.1f}s]", *a, flush=True)
def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()
spec = importlib.util.spec_from_file_location("source_pre_ddeae85", OLD_SRC)
OLD = importlib.util.module_from_spec(spec)
sys.modules["source_pre_ddeae85"] = OLD
spec.loader.exec_module(OLD)
CLASSIFIERS = {"old": {"path": OLD_SRC, "sha256": sha(OLD_SRC)},
               "new": {"path": NEW.__file__, "sha256": sha(NEW.__file__)}}
assert CLASSIFIERS["old"]["sha256"].startswith("cb0a6fd2"), CLASSIFIERS
log("classifiers", CLASSIFIERS)

# ---- names and constants (E3) ---------------------------------------------------------------------
parent, kinds, parts = array("q", [0]), [""], [""]
for line in open(f"{REL}/names.jsonl"):
    p, k, s = json.loads(line)[:3]
    parent.append(p); kinds.append(k); parts.append(str(s))
def name_parts(i):
    out = []
    while i:
        out.append((kinds[i], parts[i])); i = parent[i]
    return tuple(reversed(out))
ROLES = ["premise", "definition", "instance", "recursor", "projection", "constructor", "inductive",
         "class", "axiom", "quot"]
RIX = {r: i for i, r in enumerate(ROLES)}
name_of, type_root = array("q"), array("q")
role = bytearray(); k_thm = bytearray(); f_inst = bytearray(); f_int = bytearray(); f_res = bytearray()
toff, tflat = array("q", [0]), array("q")
for line in open(f"{REL}/constants.jsonl"):
    o = json.loads(line)
    assert o["id"] == len(name_of)
    name_of.append(o["name"]); type_root.append(o["type"]); role.append(RIX[o["role"]])
    k_thm.append(o["kind"] == "thm"); f_inst.append(o["is_instance"])
    f_int.append(o["is_internal"]); f_res.append(o["is_reserved"])
    tflat.extend(o["type_refs"]); toff.append(len(tflat))
N = len(name_of)
const_of_name = {name_of[c]: c for c in range(N)}
TO = np.frombuffer(toff, dtype=np.int64); TF = np.frombuffer(tflat, dtype=np.int64)
def tref(c):
    return tflat[toff[c]:toff[c + 1]]
IP = bytearray(r in (RIX["instance"], RIX["projection"]) for r in role)
INST = np.frombuffer(f_inst, dtype=np.uint8).astype(bool)
DEG = array("q", np.bincount(TF, minlength=N).tolist())    # constants whose type mentions it
log("names and constants", N)

class Dag:
    """the DAG columns as numpy memmaps, read through memoryviews; reopen() drops mapped pages"""
    def __init__(self):
        self.open()
    def open(self):
        d = f"{REL}/dag"
        self._m = [np.memmap(f"{d}/tag.u8", dtype=np.uint8, mode="r")] + \
                  [np.memmap(f"{d}/f{k}.i64", dtype=np.int64, mode="r") for k in range(4)]
        self.TAG = memoryview(self._m[0])
        self.F = [memoryview(m) for m in self._m[1:]]
    def reopen(self):
        self.TAG.release()
        for f in self.F:
            f.release()
        del self.TAG, self.F, self._m
        self.open()
dag = Dag()
KIDF = {3: (0, 1), 4: (2, 3), 5: (2, 3), 6: (1, 2, 3), 9: (1,), 10: (2,)}
TT = np.full(N, -1, dtype=np.int64)
def term_tokens(c):
    TAGm, F = dag.TAG, dag.F
    seen, st = set(), [type_root[c]]
    while st:
        v = st.pop()
        if v in seen:
            continue
        seen.add(v)
        ks = KIDF.get(TAGm[v])
        if ks:
            st.extend([F[k][v] for k in ks])
    return len(seen)
def tt(c):
    v = TT[c]
    if v < 0:
        v = TT[c] = term_tokens(c)
    return int(v)

def reverse_csr(mask):
    lens = np.diff(TO)
    src = np.repeat(np.arange(N, dtype=np.int64), lens)
    sel = mask[src]
    dst, s = TF[sel], src[sel]
    o = np.argsort(dst, kind="stable")
    off = np.zeros(N + 1, dtype=np.int64); np.cumsum(np.bincount(dst, minlength=N), out=off[1:])
    return off, s[o]
EQDEF = {}
EQ_PARENT = np.full(N, -1, dtype=np.int64)
for c in range(N):
    n = name_of[c]
    p = const_of_name.get(parent[n])
    if p is not None and kinds[n] == "s" and EQRE.fullmatch(parts[n]):
        EQ_PARENT[c] = p
        if role[p] == RIX["definition"]:
            EQDEF.setdefault(p, []).append(c)
EQP = array("q", EQ_PARENT.tolist())
RIO, RIF = reverse_csr(INST)
log("relations: definitions with realised equations", len(EQDEF), "| instances", int(INST.sum()))

def print_view(r):
    """(tokens, referenced const_ids) of an L0 print with names replaced by index tokens (view_growth.py)"""
    text = r["text"]
    cover = bytearray(len(text))
    refs, n_ref = set(), 0
    for s, e, kind, cid, _ in r["spans"]:
        if kind in REFK and cid is not None:
            if any(cover[s:e]):
                continue
            refs.add(cid); n_ref += 1
            cover[s:e] = b"\x01" * (e - s)
    n_loc = 0
    for s, e, *_ in r["locals"]:
        if not any(cover[s:e]):
            n_loc += 1
            cover[s:e] = b"\x01" * (e - s)
    rest = "".join(ch if not cover[i] else " " for i, ch in enumerate(text))
    return n_ref + n_loc + len(WORD.findall(rest)), refs
PV = np.full(N, -1, dtype=np.int64)
PVREFS = {}
seen_r = set()
for line in open(f"{REL}/text/renders.jsonl"):
    r = json.loads(line)
    c = r["c"]
    if c in seen_r and r["form"] != "stmt":
        continue
    seen_r.add(c)
    if r["level"] == 0 and r["status"] in FAITHFUL:
        PV[c], refs = print_view(r)
        PVREFS[c] = tuple(sorted(refs))
    else:
        PV[c] = -1; PVREFS.pop(c, None)
del seen_r
log("D10-faithful L0 prints", int((PV >= 0).sum()))
def ht(c):
    return int(PV[c]) if PV[c] >= 0 else tt(c)

# ---- W under both classifiers (E3's pass) --------------------------------------------------------------
trows = []
for line in open(f"{REL}/text/rows.jsonl"):
    t = json.loads(line)
    if t["status"] == "ok":
        trows.append({k: t.get(k) for k in ("row", "c", "module", "proof", "row_refs")})
served = [t["c"] for t in trows]
rng0 = random.Random(SEED)
sample = rng0.sample(served, 20000)[:SAMPLE]
log("served", len(served), "sample", len(sample))
db = R.Database(REL)
KEEP = {"decl", "comment", "occ", "tactic", "macro"}
KIND = re.compile(r'"t":"([a-z_]+)"')
def fast_module(self, module):
    """the reader's _module, reading only the record kinds proof_records_of uses (E3)"""
    cache = getattr(self, "_modcache", None)
    if cache is not None and cache[0] == module:
        return cache[1]
    decls, comments, by_cmd, notation = {}, [], {}, {}
    with open(self.path / "text" / "modules" / f"{module}.jsonl", encoding="utf-8") as fh:
        for line in fh:
            mk = KIND.search(line)
            if mk is None or mk.group(1) not in KEEP:
                continue
            o = json.loads(line)
            t = o["t"]
            if t == "decl":
                for c in o["consts"]:
                    decls.setdefault(c, []).append(o)
            elif t == "comment":
                comments.append((o["s"], o["e"]))
            elif "cmd" in o and "s" in o:
                by_cmd.setdefault((t, o["cmd"]), []).append(o)
                if t == "macro" and o["kind"] and o["kind"][0] == ["s", "_private"]:
                    notation.setdefault(o["cmd"], []).append((o["s"], o["e"]))
    m = {"src": self.source(module), "decls": decls, "comments": comments, "by_cmd": by_cmd,
         "notation": notation}
    self._modcache = (module, m)
    return m
db._module = types.MethodType(fast_module, db)
_disp = {}
def display(c):
    s = _disp.get(c)
    if s is None:
        s = _disp[c] = R.display_parts(R.user_parts(name_parts(name_of[c])))
    return s
def write_set(t, recs, S):
    """m2_m6_slates.proof_refs with classifier module S, the DENOTING ones, the target excluded"""
    text = t["proof"]
    tactics = [(o["s"], o["e"], str(o.get("kind", ""))) for o in recs if o["t"] == "tactic"]
    alts = S.case_label_spans(text, tactics)
    out = set()
    for o in recs:
        if o["t"] == "tactic" or o.get("const") is None:
            continue
        s, e = o["s"], o["e"]
        k = S.occurrence_kind(o, display(int(o["const"])), text[s:e], before=text[max(0, s - 2):s],
                              after=text[e:e + 4], case_label=any(a <= s and e <= b for a, b in alts))
        if k is not None and k in S.DENOTING:
            out.add(int(o["const"]))
    out.discard(t["c"])
    return tuple(sorted(out))
sample_set = set(sample)
by_mod = defaultdict(list)
for t in trows:
    by_mod[t["module"]].append(t)
mods = sorted(by_mod)
if TRIAL:
    keep_mods = {t["module"] for t in trows if t["c"] in sample_set}
    mods = [m for m in mods if m in keep_mods]
Wmap = {}
new_delta = Counter()
for j, m in enumerate(mods):
    for t in by_mod[m]:
        try:
            recs = db.proof_records_of(t, ("occ", "tactic"))
        except Exception:
            recs = None
        if recs is None:
            Wmap[t["c"]] = None
            continue
        wo, wn = write_set(t, recs, OLD), write_set(t, recs, NEW)
        Wmap[t["c"]] = wo
        if wo != wn:
            new_delta["rows_changed"] += 1
            new_delta["constants_added"] += len(set(wn) - set(wo))
            new_delta["constants_removed"] += len(set(wo) - set(wn))
            new_delta["sample_rows_changed"] += t["c"] in sample_set
    if (j + 1) % 1000 == 0:
        log("modules", j + 1, "of", len(mods))
db._modcache = None
del trows, by_mod
n_unaligned = sum(1 for v in Wmap.values() if v is None)
GOLDN = Counter()
for v in Wmap.values():
    if v:
        GOLDN.update(v)
G = sorted(GOLDN)
log("W: rows", len(Wmap), "unaligned", n_unaligned, "universe G", len(G), "| ddeae85 delta", dict(new_delta))

# ---- distractor draws ----------------------------------------------------------------------------------
def bucket(c):
    return int(math.log2(max(1, tt(c))))
STRATUM = {c: (role[c], bucket(c)) for c in G}
STRATA = defaultdict(list); BYROLE = defaultdict(list)
for c in G:
    STRATA[STRATUM[c]].append(c); BYROLE[role[c]].append(c)
GOLD_OCC = [STRATUM[x] for v in Wmap.values() if v for x in v]
fallbacks = {d: Counter() for d in ("U", "F", "H_top", "H_match")}
def draw_from(pool, excl, rng):
    for _ in range(8):
        x = pool[rng.randrange(len(pool))]
        if x not in excl:
            return x
    cand = [x for x in pool if x not in excl]
    return cand[rng.randrange(len(cand))] if cand else None
def strata_for(Ws, rng):
    if Ws:
        st = [STRATUM[x] for x in Ws]
        st += [STRATUM[Ws[rng.randrange(len(Ws))]] for _ in range(max(0, 8 - len(Ws)))]
    else:
        st = [GOLD_OCC[rng.randrange(len(GOLD_OCC))] for _ in range(8)]
    return st
def draw_U_one(ro, b, excl, rng, fb):
    """E3's stratified uniform draw with its fallbacks"""
    x = draw_from(STRATA[(ro, b)], excl, rng)
    if x is None:
        for d in (1, 2, 3, 4, 5, 6, 7, 8):
            for bb in (b - d, b + d):
                if (ro, bb) in STRATA:
                    x = draw_from(STRATA[(ro, bb)], excl, rng)
                    if x is not None:
                        break
            if x is not None:
                fb["nearest_bucket"] += 1
                break
    if x is None:
        x = draw_from(BYROLE[ro], excl, rng)
        if x is not None:
            fb["role"] += 1
    if x is None:
        x = draw_from(G, excl, rng)
        fb["universe"] += 1
    return x
def distractors_U(T, W):
    """E3's distractors(), verbatim in effect: same seed string, same consumption of the generator"""
    rng = random.Random(f"{SEED}:{T}")
    Ws = sorted(W)
    excl = set(Ws); excl.add(T)
    D = []
    for ro, b in strata_for(Ws, rng):
        x = draw_U_one(ro, b, excl, rng, fallbacks["U"])
        D.append(x); excl.add(x)
    return D
def cumw(pool):
    acc, out = 0, []
    for x in pool:
        acc += GOLDN[x]; out.append(acc)
    return out
CUM_STRATA = {k: cumw(v) for k, v in STRATA.items()}
CUM_ROLE = {k: cumw(v) for k, v in BYROLE.items()}
CUM_G = cumw(G)
def draw_weighted(pool, cum, excl, rng):
    for _ in range(16):
        x = pool[bisect.bisect_right(cum, rng.random() * cum[-1])]
        if x not in excl:
            return x
    cand = [x for x in pool if x not in excl]
    if not cand:
        return None
    c2 = cumw(cand)
    return cand[bisect.bisect_right(c2, rng.random() * c2[-1])]
def distractors_F(T, W):
    rng = random.Random(f"{SEED}:F:{T}")
    Ws = sorted(W)
    excl = set(Ws); excl.add(T)
    D = []
    for ro, b in strata_for(Ws, rng):
        x = draw_weighted(STRATA[(ro, b)], CUM_STRATA[(ro, b)], excl, rng)
        if x is None:
            for d in (1, 2, 3, 4, 5, 6, 7, 8):
                for bb in (b - d, b + d):
                    if (ro, bb) in STRATA:
                        x = draw_weighted(STRATA[(ro, bb)], CUM_STRATA[(ro, bb)], excl, rng)
                        if x is not None:
                            break
                if x is not None:
                    fallbacks["F"]["nearest_bucket"] += 1
                    break
        if x is None:
            x = draw_weighted(BYROLE[ro], CUM_ROLE[ro], excl, rng)
            if x is not None:
                fallbacks["F"]["role"] += 1
        if x is None:
            x = draw_weighted(G, CUM_G, excl, rng)
            fallbacks["F"]["universe"] += 1
        D.append(x); excl.add(x)
    return D
# BM25 over G's type_refs (sets)
GMASK = np.zeros(N, dtype=bool); GMASK[G] = True
RGO, RGF = reverse_csr(GMASK)

DF = np.diff(RGO).astype(np.float64)
NG = float(len(G))
IDF = np.where(DF > 0, np.log((NG - DF + 0.5) / (DF + 0.5) + 1.0), 0.0)
DL = np.diff(TO).astype(np.float64)
AVGDL = float(DL[GMASK].mean())
K1, BB = 1.2, 0.75
WDL = (K1 + 1.0) / (1.0 + K1 * (1.0 - BB + BB * DL / AVGDL))
SKEY = np.full(N, -1, dtype=np.int64)                  # stratum key role * 64 + length bucket, G only
for c in G:
    ro, b = STRATUM[c]
    SKEY[c] = ro * 64 + b
ACC = np.zeros(N, dtype=np.float64)
POS = np.zeros(N, dtype=bool)
def distractors_H(T, W):
    """(H_top, H_match) for one target"""
    rng = random.Random(f"{SEED}:H:{T}")
    Ws = sorted(W)
    if Ws:
        refs = list(Ws) + [Ws[rng.randrange(len(Ws))] for _ in range(max(0, 8 - len(Ws)))]
        strata = [(STRATUM[x], x) for x in refs]
    else:
        strata = [(GOLD_OCC[rng.randrange(len(GOLD_OCC))], None) for _ in range(8)]
    q = sorted(set(tref(T)) - {T})
    for z in q:
        a, b = RGO[z], RGO[z + 1]
        if b > a:
            ACC[RGF[a:b]] += IDF[z]
    cand = np.flatnonzero(ACC)
    score = ACC[cand] * WDL[cand]
    ref = {w: float(ACC[w] * WDL[w]) for w in Ws}
    ACC[cand] = 0.0
    excl0 = set(Ws); excl0.add(T)
    keep = ~np.isin(cand, np.fromiter(excl0, dtype=np.int64, count=len(excl0)))
    cand, score = cand[keep], score[keep]
    keys = SKEY[cand]
    o = np.lexsort((cand, -score, keys))
    cand, score, keys = cand[o], score[o], keys[o]
    POS[cand] = True
    def slice_of(key):
        return np.searchsorted(keys, key, "left"), np.searchsorted(keys, key, "right")
    def pick_top(ro, b, used):
        for bb in [b] + [x for d in range(1, 9) for x in (b - d, b + d)]:
            if bb < 0:
                continue
            lo, hi = slice_of(ro * 64 + bb)
            for j in range(lo, hi):
                x = int(cand[j])
                if x not in used:
                    return x, bb != b
        lo, hi = slice_of(ro * 64)[0], slice_of(ro * 64 + 63)[1]
        if hi > lo:                                        # the role, any bucket: best score
            oo = np.argsort(-score[lo:hi], kind="stable")
            for j in oo:
                x = int(cand[lo + j])
                if x not in used:
                    return x, True
        return None, True
    def pick_match(ro, b, s_ref, used):
        lo, hi = slice_of(ro * 64 + b)
        if s_ref <= 0:                                     # a zero-score member of the stratum
            pool = STRATA.get((ro, b), [])
            for _ in range(16):
                if not pool:
                    break
                x = pool[rng.randrange(len(pool))]
                if x not in used and not POS[x]:
                    return x, False
            cands = [x for x in pool if x not in used and not POS[x]]
            if cands:
                return cands[rng.randrange(len(cands))], False
        if hi > lo:                                        # nearest score in the stratum (scores descend)
            sc = score[lo:hi]
            j = int(np.searchsorted(-sc, -s_ref))          # first index with score <= s_ref
            for d in range(0, hi - lo + 1):
                for jj in (j - 1 - d, j + d):
                    if 0 <= jj < hi - lo:
                        x = int(cand[lo + jj])
                        if x not in used:
                            return x, False
        x, _ = pick_top(ro, b, used)
        return x, True
    out = {}
    for mode in ("H_top", "H_match"):
        used = set(excl0)
        D = []
        for (ro, b), w in strata:
            if mode == "H_top" or w is None:
                x, fb = pick_top(ro, b, used)
            else:
                x, fb = pick_match(ro, b, ref.get(w, 0.0), used)
            if fb:
                fallbacks[mode]["candidate_fallback"] += 1
            if x is None:
                fallbacks[mode]["U_draw"] += 1
                x = draw_U_one(ro, b, used, rng, fallbacks[mode])
            D.append(x); used.add(x)
        out[mode] = D
    POS[cand] = False
    return out
DRAWS = {"U": distractors_U, "F": distractors_F, "H_top": None, "H_match": None}

# ---- policies --------------------------------------------------------------------------------------------
def bfs(S0, T, E):
    """E3's breadth-first order over T (+E_eq) from S0, the target's D1 leading"""
    shown = set(S0)
    out, frontier, first = [], S0, True
    tr = set(tref(T))
    while frontier:
        nT, nE = [], []
        for x in frontier:
            for y in tref(x):
                if y not in shown:
                    shown.add(y); nT.append(y)
        if E:
            for x in frontier:
                for y in EQDEF.get(x, ()):
                    if y not in shown:
                        shown.add(y); nE.append(y)
        if first:
            lead = [y for y in nT if y in tr and not IP[y]]
            nT = lead + [y for y in nT if not (y in tr and not IP[y])]
            first = False
        layer = nT + nE
        out += layer
        frontier = layer
    return out
FCNT = np.zeros(N, dtype=np.int32)
def fill(shown, RO, RF, limit):
    """E3's relational fill: rows (not shown) whose type_refs contain >= 2 shown constants"""
    hit = False
    for x in shown:
        a, b = RO[x], RO[x + 1]
        if b > a:
            FCNT[RF[a:b]] += 1
            hit = True
    if not hit:
        return []
    cand = np.flatnonzero(FCNT >= 2)
    cnt = FCNT[cand]
    FCNT[:] = 0
    keep = ~np.isin(cand, np.fromiter(shown, dtype=np.int64, count=len(shown)))
    cand, cnt = cand[keep], cnt[keep]
    if len(cand) > limit:
        kth = np.partition(-cnt, limit - 1)[limit - 1]
        sel = -cnt <= kth
        cand, cnt = cand[sel], cnt[sel]
    o = np.lexsort((cand, -cnt))[:limit]
    return cand[o].tolist()
D1RANK = {}
def d1_ranked(r):
    L = D1RANK.get(r)
    if L is None:
        L = D1RANK[r] = sorted((x for x in set(tref(r)) if not IP[x] and x != r), key=lambda x: (DEG[x], x))
    return L
SYM_C = (1, 2, 4)
SYM_TOTAL = (16, 32, 64)
P5_K = (16, 32, 64)
POLICIES = ["P0"] + [f"P5@{K}" for K in P5_K] + [f"SYM@{c}" for c in SYM_C] + [f"SYM-total@{C}" for C in SYM_TOTAL]
EXPOSE = {p: ("E" if p.startswith("P5") else "") for p in POLICIES}
def policies(T, base):
    """every policy's context from the target and BASE alone (BASE canonicalised first)"""
    B = sorted(set(base) - {T})
    S0 = [T] + B
    s0 = set(S0)
    out = {"P0": []}
    p3 = bfs(S0, T, True)
    fI = fill(s0 | set(p3), RIO, RIF, 64) if len(p3) < max(P5_K) else []
    for K in P5_K:
        out[f"P5@{K}"] = (p3 + fI)[:K] if len(p3) < K else p3[:K]
    lists = {r: [x for x in d1_ranked(r) if x not in s0] for r in S0}
    for c in SYM_C:
        u = set()
        for r in S0:
            u.update(lists[r][:c])
        out[f"SYM@{c}"] = sorted(u)
    order = sorted(S0)
    random.Random(f"{SEED}:symtotal:{T}").shuffle(order)
    for C in SYM_TOTAL:
        shown, ctx = set(), []
        ptr = dict.fromkeys(order, 0)
        while len(ctx) < C:
            moved = False
            for r in order:
                L, j = lists[r], ptr[r]
                while j < len(L) and L[j] in shown:
                    j += 1
                if j < len(L):
                    shown.add(L[j]); ctx.append(L[j]); j += 1; moved = True
                ptr[r] = j
                if len(ctx) == C:
                    break
            if not moved:
                break
        out[f"SYM-total@{C}"] = ctx
    return out
def digest(order):
    return hashlib.sha256(np.asarray(order, dtype=np.int64).tobytes()).hexdigest()

def measure(T, B, ctx, expose):
    """E3's measure(): rows, tokens, out-of-context indices; per BASE row (n_rel, carries shown equations)"""
    shown = set(B); shown.add(T); shown.update(ctx)
    term = hyb = 0
    ooc_t, ooc_h = set(), set()
    pairs_t = pairs_h = 0
    tin = Counter()
    bset = set(B)
    for y in shown:
        term += tt(y); hyb += ht(y)
        r = tref(y)
        for x in r:
            if x not in shown:
                ooc_t.add(x); pairs_t += 1
            elif x in bset and x != y:
                tin[x] += 1
        if PV[y] >= 0:
            for x in PVREFS[y]:
                if x not in shown:
                    ooc_h.add(x); pairs_h += 1
        else:
            for x in r:
                if x not in shown:
                    ooc_h.add(x); pairs_h += 1
    rows = []
    for x in B:
        n = tin[x] + sum(1 for z in tref(x) if z in shown)
        eqs = 0
        if "E" in expose:
            eqs = sum(1 for z in EQDEF.get(x, ()) if z in shown)
            n += eqs + (EQP[x] in shown)
        rows.append((n, eqs > 0))
    return (len(ctx), 1 + len(B) + len(ctx), term, hyb, len(ooc_t), pairs_t, len(ooc_h), pairs_h), rows

# ---- the run -------------------------------------------------------------------------------------------
ex = [T for T in sample if Wmap.get(T) is not None]
n = len(ex)
NP = len(POLICIES)
fam_print = np.array([PV[T] >= 0 for T in ex], dtype=bool)
MET = {d: np.zeros((NP, n, 8), dtype=np.int64) for d in DRAWS}
COV = {d: np.zeros((NP, n), dtype=bool) for d in DRAWS}       # every target D1 row (not in BASE) shown
COVF = {d: np.zeros((NP, n), dtype=np.float32) for d in DRAWS}  # share of them shown (1 when none)
D1N = {d: np.zeros(n, dtype=np.int64) for d in DRAWS}
LX = {d: {k: array("q") for k in ("ex", "const", "gold", "role", "len_t", "len_h", "in_read", "pop")} for d in DRAWS}
LP = {d: {p: (array("i"), array("b")) for p in POLICIES} for d in DRAWS}
dstats = {d: Counter() for d in DRAWS}
ctrl_rng = random.Random(SEED + 2)
CTRL_SET = set(ctrl_rng.sample(range(n), min(CTRL_N, n)))
ctrl = {d: Counter() for d in DRAWS}
TIMER = Counter()
for i, T in enumerate(ex):
    W = Wmap[T]
    Wset = set(W)
    tr = set(tref(T))
    t_ = time.time()
    hd = distractors_H(T, W)
    TIMER["draw_H"] += time.time() - t_
    for d, fn in DRAWS.items():
        t_ = time.time()
        D = fn(T, W) if fn is not None else hd[d]
        TIMER["draw_" + d] += time.time() - t_
        B = sorted(Wset | set(D))
        bset = set(B)
        st = dstats[d]
        st["W"] += len(W); st["D"] += len(D); st["D_in_target_read_set"] += sum(1 for x in D if x in tr)
        for x in D:
            st["D_role_" + ROLES[role[x]]] += 1
        t_ = time.time()
        pols = policies(T, B)
        TIMER["policies"] += time.time() - t_
        D1T = {y for y in tr if not IP[y] and y not in bset and y != T}
        D1N[d][i] = len(D1T)
        L = LX[d]
        for x in B:
            L["ex"].append(i); L["const"].append(x); L["gold"].append(x in Wset); L["role"].append(role[x])
            L["len_t"].append(tt(x)); L["len_h"].append(ht(x)); L["in_read"].append(x in tr)
            L["pop"].append(GOLDN[x] - (x in Wset))
        t_ = time.time()
        memo_m = {}
        for pi, p in enumerate(POLICIES):
            ctx = pols[p]
            key = (tuple(ctx), EXPOSE[p])
            got = memo_m.get(key)
            if got is None:
                got = memo_m[key] = measure(T, B, ctx, EXPOSE[p])
            MET[d][pi, i] = got[0]
            a_n, a_e = LP[d][p]
            for nr, eq in got[1]:
                a_n.append(nr); a_e.append(eq)
            cs = set(ctx)
            k_ = sum(1 for y in D1T if y in cs)
            COV[d][pi, i] = k_ == len(D1T)
            COVF[d][pi, i] = k_ / len(D1T) if D1T else 1.0
        TIMER["measure"] += time.time() - t_
        if i in CTRL_SET:                      # negative control: shuffled BASE beside permuted labels
            crng = random.Random(f"ctrl:{d}:{T}")
            shuffled = list(B); crng.shuffle(shuffled)
            _labels = dict(zip(shuffled, crng.sample([x in Wset for x in B], len(B))))
            again = policies(T, shuffled)
            for p in POLICIES:
                ctrl[d]["checked"] += 1
                ctrl[d]["mismatch"] += digest(again[p]) != digest(pols[p])
    if (i + 1) % 500 == 0:
        dag.reopen()
        if (i + 1) % 2000 == 0:
            log("examples", i + 1, "of", n, {k: round(v, 1) for k, v in TIMER.items()})
log("examples done", n, {k: round(v, 1) for k, v in TIMER.items()})

# ---- AUCs ------------------------------------------------------------------------------------------------
def rank_avg(x):
    x = np.asarray(x, dtype=float)
    order = np.argsort(x, kind="mergesort")
    xs = x[order]
    new = np.r_[True, xs[1:] != xs[:-1]]
    grp = np.cumsum(new) - 1
    st_ = np.flatnonzero(new)
    sz = np.diff(np.r_[st_, len(xs)])
    r = np.empty(len(x))
    r[order] = (st_ + (sz + 1) / 2.0)[grp]
    return r
def auc(lab, score):
    lab = np.asarray(lab, dtype=bool)
    npos = int(lab.sum()); nneg = len(lab) - npos
    r = rank_avg(score)
    return round(float((r[lab].sum() - npos * (npos + 1) / 2) / (npos * nneg)), 4)
def within(ex_id, lab, score):
    """mean over examples (with gold and distractor rows) of the within-example AUC, ties averaged"""
    score = np.asarray(score, dtype=float)
    order = np.lexsort((score, ex_id))
    e, s_, l = ex_id[order], score[order], lab[order]
    m = len(s_)
    newex = np.r_[True, e[1:] != e[:-1]]
    exs = np.flatnonzero(newex)
    exlen = np.diff(np.r_[exs, m])
    pos = np.arange(m) - np.repeat(exs, exlen)
    newg = newex | np.r_[True, s_[1:] != s_[:-1]]
    gs = np.flatnonzero(newg)
    gsz = np.diff(np.r_[gs, m])
    gid = np.cumsum(newg) - 1
    rank = (pos[gs] + (gsz + 1) / 2.0)[gid]
    npos = np.add.reduceat(l.astype(float), exs)
    nneg = exlen - npos
    rpos = np.add.reduceat(np.where(l, rank, 0.0), exs)
    ok = (npos > 0) & (nneg > 0)
    return round(float(np.mean((rpos[ok] - npos[ok] * (npos[ok] + 1) / 2) / (npos[ok] * nneg[ok]))), 4)
def logit_fit(X, y_, l2=1e-2, iters=30):
    mu, sd = X.mean(0), X.std(0)
    sd[sd == 0] = 1
    Z = np.column_stack([np.ones(len(X)), (X - mu) / sd])
    w = np.zeros(Z.shape[1])
    for _ in range(iters):
        p_ = 1 / (1 + np.exp(-np.clip(Z @ w, -30, 30)))
        g = Z.T @ (y_ - p_) - l2 * w
        H = (Z * (p_ * (1 - p_))[:, None]).T @ Z + l2 * np.eye(len(w))
        step = np.linalg.solve(H, g)
        w += step
        if np.abs(step).max() < 1e-7:
            break
    return w, mu, sd
def logit_score(m, X):
    w, mu, sd = m
    return np.column_stack([np.ones(len(X)), (X - mu) / sd]) @ w
leak = {}
for d in DRAWS:
    L = {k: np.frombuffer(v, dtype=np.int64) for k, v in LX[d].items()}
    ex_id, y = L["ex"], L["gold"].astype(bool)
    half = (ex_id % 2).astype(bool)
    def crossfit(X, lab):
        s_ = np.zeros(len(lab))
        for trm in (half, ~half):
            s_[~trm] = logit_score(logit_fit(X[trm], lab[trm].astype(float)), X[~trm])
        return s_
    perm = y.copy()
    prng = np.random.default_rng(SEED)
    starts = np.flatnonzero(np.r_[True, ex_id[1:] != ex_id[:-1]])
    for a, b in zip(starts, np.r_[starts[1:], len(ex_id)]):
        perm[a:b] = prng.permutation(perm[a:b])
    onehot = (L["role"][:, None] == np.arange(len(ROLES))[None, :]).astype(float)
    base_X = np.column_stack([np.log1p(L["len_t"]), np.log1p(L["len_h"]), onehot])
    rate = {r_: y[L["role"] == r_].mean() for r_ in np.unique(L["role"])}
    lk = {"base_rows": int(len(y)), "gold": int(y.sum()),
          "not_exposed": {"gold_popularity": auc(y, L["pop"]), "gold_popularity_within": within(ex_id, y, L["pop"]),
                          "in_target_read_set": auc(y, L["in_read"]),
                          "in_target_read_set_share_gold": round(float(L["in_read"][y].mean()), 4),
                          "in_target_read_set_share_distractor": round(float(L["in_read"][~y].mean()), 4),
                          "popularity_median_gold": float(np.median(L["pop"][y])),
                          "popularity_median_distractor": float(np.median(L["pop"][~y]))},
          "always_exposed": {"len_term": auc(y, L["len_t"]), "len_hybrid": auc(y, L["len_h"]),
                             "role": auc(y, np.array([rate[r_] for r_ in L["role"]])),
                             "combined_len_role": auc(y, crossfit(base_X, y)),
                             "combined_len_role_within": within(ex_id, y, crossfit(base_X, y))},
          "policies": {}}
    for p in POLICIES:
        nrel = np.frombuffer(LP[d][p][0], dtype=np.int32).astype(np.int64)
        eqs = np.frombuffer(LP[d][p][1], dtype=np.int8).astype(np.int64)
        X = np.column_stack([np.log1p(nrel), eqs, base_X])
        sc = crossfit(X, y)
        scp = crossfit(X, perm)
        cw, nw = within(ex_id, y, sc), within(ex_id, y, nrel)
        lk["policies"][p] = {"n_rel": auc(y, nrel), "n_rel_within": nw, "n_rel_within_folded": round(max(nw, 1 - nw), 4),
                             "combined": auc(y, sc), "combined_within": cw,
                             "combined_within_folded": round(max(cw, 1 - cw), 4),
                             "permuted_combined": auc(perm, scp), "permuted_combined_within": within(ex_id, perm, scp),
                             "n_rel_median_gold": float(np.median(nrel[y])),
                             "n_rel_median_distractor": float(np.median(nrel[~y]))}
    leak[d] = lk
    log("leak AUCs", d)

# ---- summary --------------------------------------------------------------------------------------------
def q(xs, p_):
    xs = np.sort(np.asarray(xs)); return int(xs[min(len(xs) - 1, int(p_ * len(xs)))])
def quant(xs):
    return [q(xs, .5), q(xs, .9), q(xs, .99), int(np.max(xs))]
def share(m):
    return round(float(np.mean(m)), 4)
out = {"database": "258bae4d (v5d-mathlibonly release)", "examples": n, "sample": len(sample), "seed": SEED,
       "trial": TRIAL, "universe_G": len(G), "unaligned_rows_all": n_unaligned, "classifiers": CLASSIFIERS,
       "ddeae85_delta_over_served_rows": dict(new_delta), "gate_within_auc": GATE,
       "families": {"print": int(fam_print.sum()), "term": int((~fam_print).sum())},
       "stage_seconds": {k: round(v, 1) for k, v in TIMER.items()}, "draws": {}}
for d in DRAWS:
    st = dstats[d]
    dd = {"W_total": st["W"], "D_total": st["D"], "fallbacks": dict(fallbacks[d]),
          "D_role_mix": {k[7:]: v for k, v in st.items() if k.startswith("D_role_")},
          "D_share_in_target_read_set": round(st["D_in_target_read_set"] / max(1, st["D"]), 4),
          "negative_control": dict(ctrl[d]), "target_D1_size": quant(D1N[d]),
          "leak": {k: v for k, v in leak[d].items() if k != "policies"}, "policies": {}}
    for pi, p in enumerate(POLICIES):
        M = MET[d][pi]
        lk = leak[d]["policies"][p]
        dd["policies"][p] = {
            "context_rows": quant(M[:, 0]), "total_rows": quant(M[:, 1]),
            "term_tokens": quant(M[:, 2]), "hybrid_tokens": quant(M[:, 3]),
            "share_total_rows_gt": {"32": share(M[:, 1] > 32), "64": share(M[:, 1] > 64)},
            "share_term_tokens_gt": {"1024": share(M[:, 2] > 1024), "2048": share(M[:, 2] > 2048)},
            "share_hybrid_tokens_gt": {"1024": share(M[:, 3] > 1024), "2048": share(M[:, 3] > 2048)},
            "ooc_term_distinct": quant(M[:, 4]), "ooc_term_pairs": quant(M[:, 5]),
            "ooc_hybrid_distinct": quant(M[:, 6]), "ooc_hybrid_pairs": quant(M[:, 7]),
            "target_D1_all_shown": {"print": share(COV[d][pi][fam_print]), "term": share(COV[d][pi][~fam_print])},
            "target_D1_share_shown": {"print": round(float(COVF[d][pi][fam_print].mean()), 4),
                                      "term": round(float(COVF[d][pi][~fam_print].mean()), 4)},
            "leak": lk, "passes_gate": bool(lk["combined_within_folded"] <= GATE)}
    out["draws"][d] = dd
json.dump(out, open(f"{OUT}/{TAG}.json", "w"), indent=1, ensure_ascii=False)

P_ = print
P_(f"\nE3b tell-free budgets and draws: {n} examples (seed {SEED}); G = {len(G)}; gate: within-example combined AUC <= {GATE}")
P_("classifiers:", CLASSIFIERS)
P_("ddeae85 (current classifier) vs E3's, over all served rows:", dict(new_delta))
for d in DRAWS:
    dd = out["draws"][d]
    P_(f"\n=============== draw {d}: D {dd['D_total']} (W {dd['W_total']}), fallbacks {dd['fallbacks']}, "
       f"D in target read-set {dd['D_share_in_target_read_set']}, negative control {dd['negative_control']}")
    P_("  D role mix:", dd["D_role_mix"])
    P_("  not exposed:", dd["leak"]["not_exposed"])
    P_("  always exposed:", dd["leak"]["always_exposed"])
    P_(f"  {'policy':<13} {'ctx rows':>16} {'total rows':>18} {'term tokens':>24} {'hybrid tokens':>24}  >32 >64 | t>1k t>2k | h>1k h>2k")
    for p, v in dd["policies"].items():
        P_(f"  {p:<13} {str(v['context_rows']):>16} {str(v['total_rows']):>18} {str(v['term_tokens']):>24} "
           f"{str(v['hybrid_tokens']):>24}  {v['share_total_rows_gt']['32']:.3f} {v['share_total_rows_gt']['64']:.3f} | "
           f"{v['share_term_tokens_gt']['1024']:.3f} {v['share_term_tokens_gt']['2048']:.3f} | "
           f"{v['share_hybrid_tokens_gt']['1024']:.3f} {v['share_hybrid_tokens_gt']['2048']:.3f}")
    P_(f"  {'policy':<13} {'OOC term distinct':>20} {'OOC hybrid distinct':>20}  D1 all shown (print, term)  D1 share shown (print, term)")
    for p, v in dd["policies"].items():
        P_(f"  {p:<13} {str(v['ooc_term_distinct']):>20} {str(v['ooc_hybrid_distinct']):>20}  "
           f"{v['target_D1_all_shown']['print']:.3f} {v['target_D1_all_shown']['term']:.3f}"
           f"                   {v['target_D1_share_shown']['print']:.3f} {v['target_D1_share_shown']['term']:.3f}")
    P_(f"  {'policy':<13} n_rel(pooled within)  combined(pooled within folded)  permuted(pooled within)  n_rel med gold/distr  gate")
    for p, v in dd["policies"].items():
        l_ = v["leak"]
        P_(f"  {p:<13} {l_['n_rel']:.3f} {l_['n_rel_within']:.3f}          {l_['combined']:.3f} {l_['combined_within']:.3f} {l_['combined_within_folded']:.3f}"
           f"              {l_['permuted_combined']:.3f} {l_['permuted_combined_within']:.3f}             "
           f"{l_['n_rel_median_gold']}/{l_['n_rel_median_distractor']}      {'PASS' if v['passes_gate'] else 'fail'}")
P_("\n=============== within-example combined AUC (folded), draw x policy (gate: folded <= 0.55):")
P_(f"  {'policy':<13} " + "  ".join(f"{d:>7}" for d in DRAWS))
for p in POLICIES:
    P_(f"  {p:<13} " + "  ".join(f"{out['draws'][d]['policies'][p]['leak']['combined_within_folded']:>7.3f}" for d in DRAWS))
P_("  gold popularity AUC (pooled / within): " + "  ".join(
    f"{d}: {out['draws'][d]['leak']['not_exposed']['gold_popularity']:.3f}/{out['draws'][d]['leak']['not_exposed']['gold_popularity_within']:.3f}"
    for d in DRAWS))
log("done")
