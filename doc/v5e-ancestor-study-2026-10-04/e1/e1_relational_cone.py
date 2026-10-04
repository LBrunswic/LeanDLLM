"""E1 (v5e extended ancestor study, 2026-10-04): growth of the RELATIONAL cone.

THE MODEL (q2-ladder/view_growth.py, 2026-10-03). A context is a set of rows shown to a model whose
views write every constant as an index token (names are never shown): view(r) is row r's type with
each constant an index token pointing at the row that defines it. view_growth.py measured the TYPE
cone only: follow `type_refs` from the target statement to exhaustion (20,000 served statements:
24 rows / 310 term-view tokens median). Here context rows also bring their RELATIONS. Cumulative
edge sets, each including the previous, followed breadth-first from the target (depth 0):

  T      `type_refs`, forward: a shown row shows the rows its view points at.
  +I     instances related to shown constants, by a reverse index constant -> instances
         (`is_instance`) whose type_refs contain it. I_raw: an instance is added once its
         type_refs contain >= 1 shown constant; I_rel2: >= 2 (an instance relating shown objects).
         The chain below continues with I_rel2; T+I_raw is reported on its own.
  +E     defining equations of shown definitions (role `definition`): the constants named
         f.eq_<n> / f.eq_def / f.eq_unfold (names.jsonl parent = f's name), present only where
         Lean REALISED them in some module. Variant E_eqbody, reported separately: where f has
         none, a body proxy instead, the constants of f's `value` (refs minus type_refs; a value
         exists only for target-module constants). The chain continues with E_eq.
  +C     constructors (kind ctor) and projections (is_projection) of shown inductives,
         structures and classes (kind induct), both by name parent (the reader's constructors()).
  +P     premises relating the target's READ-SET R = type_refs(target): theorems (role premise,
         kind thm, neither internal nor reserved, target and boundary alike, no module-order
         filter) whose type_refs contain >= 2 constants of R (P_rel2). One P step only, from R,
         so they enter at depth 2; P_raw (>= 1 constant of R) is counted, never expanded.
Every added row is a shown row: its own type_refs, related instances, equations, constructors and
projections are followed at the next depth (P never again).

SINGLE RELATIONS. The cumulative chain T, T+I_rel2, T+I_rel2+E_eq, ... is degenerate once I is in
(the trial: I_rel2 alone caps most contexts at depth 2), so each relation is ALSO measured alone on
top of T (T+E_eq, T+E_eqbody, T+C, T+P_rel2) and the I-free chain T+E_eq+C. And the first
relational step from the read-set is counted uncapped: instances (I_raw/I_rel2) and theorems
(P_raw/P_rel2) whose type_refs contain >= 1 / >= 2 constants of R.

AUTOPARAM DIAGNOSTIC. A binder or structure field with an auto-param (`(h : P := by tac)`) has the
type `autoParam P x._autoParam`, where x._autoParam (950 internal definitions) is the tactic's
syntax, of type `Lean.Syntax`, and `autoParam : Sort u -> Lean.Syntax -> Sort u` mentions it too.
So T reaches Lean.Syntax, and C then pulls in Lean's own syntax/name universe (its constructors).
Every context reports how many of its rows are named `Lean.*` (root name component) and whether
it holds `Lean.Syntax`; the C sets are rerun with the auto-param syntax blocked, i.e. the
`_autoParam` constants and `Lean.Syntax` never added (`autoParam` itself stays), marked [noAP].

CAP. A context stops at 2,000 rows. The depth that would cross it is truncated in a fixed priority
(T, C, E, I, P; P by the number of read-set constants it relates, most first), and every later
depth reports the capped value: a capped statement's quantiles are CENSORED at 2,000 rows.

TOKENS, as view_growth.py counts them. term: one symbol per distinct DAG node of the kernel type
(dag_backref; every constant, implicit ones too). hybrid: the L0 print with names as index tokens
(view_growth.print_view: one per reference span, one per local, the rest cut by \\w+|[^\\w\\s])
where that print is faithful under D10 identity (read-back `exact`, `alpha`, `alpha_univ`; NOT
view_growth's wider set with alpha_norm/alpha_aux), else the term view. One BFS per edge set, over
type_refs (the term view's indices): the hybrid figure re-costs the SAME rows, it does not follow
print references (view_growth's print-following hybrid cone was smaller, 13 rows median).

HUBS. Each added row is credited to the shown constant through which it was first added: for T
the row whose type mentions it; for I/E/C the constant whose relation it is; for the threshold
relations (I_rel2, P_rel2) the most specific (smallest reverse index) of the constants it relates
among those shown at the depth where it qualified. P_rel2 also gets a multi-credit table: per
read-set constant, the relating premises that mention it.

Read-only over the v5d-mathlibonly release; DAG through numpy memmaps (re-opened every 500
statements so mapped pages do not accumulate in RSS). Usage: e1_relational_cone.py [SAMPLE] [TAG]
> TAG.txt; writes TAG.json (default TAG e1_relational_cone, SAMPLE 20000).
"""
import json, random, re, sys, time
from array import array
from collections import Counter
import numpy as np

REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5e/ancestors"
SAMPLE = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
TAG = sys.argv[2] if len(sys.argv) > 2 else "e1_relational_cone"
SEED = 20261004
CAP = 2000
KMAX = 6
ROWS_K = (32, 64)
TOK_B = (512, 1024, 2048)
FAITHFUL = {"exact", "alpha", "alpha_univ"}          # D10: exact/alpha, universe names canonicalised
REFK = {"head", "head_abbrev", "notation"}
WORD = re.compile(r"\w+|[^\w\s]")
EQRE = re.compile(r"eq_\d+|eq_def|eq_unfold")
t0 = time.time()
def log(*a):
    print(f"[{time.time() - t0:7.1f}s]", *a, flush=True)

# ---- served statements ---------------------------------------------------------------------
served = []
for line in open(f"{REL}/text/rows.jsonl"):
    t = json.loads(line)
    if t["status"] == "ok":
        served.append(t["c"])
log("served", len(served))

# ---- names ---------------------------------------------------------------------------------
parent, parts, is_str = array("q", [0]), [""], bytearray(b"\x00")
for line in open(f"{REL}/names.jsonl"):
    p, k, s = json.loads(line)[:3]
    parent.append(p); parts.append(str(s)); is_str.append(k == "s")
def full(i):
    out = []
    while i:
        out.append(parts[i]); i = parent[i]
    return ".".join(reversed(out))
log("names", len(parent) - 1)

# ---- constants -----------------------------------------------------------------------------
ROLES = ["premise", "definition", "instance", "recursor", "projection", "constructor", "inductive",
         "class", "axiom", "quot"]
RIX = {r: i for i, r in enumerate(ROLES)}
name_of, type_root = array("q"), array("q")
role = bytearray(); kind_induct = bytearray(); kind_ctor = bytearray(); kind_thm = bytearray()
f_inst = bytearray(); f_proj = bytearray(); f_int = bytearray(); f_res = bytearray()
toff, tflat = array("q", [0]), array("q")
boff, bflat = array("q", [0]), array("q")            # body proxy: refs - type_refs, definitions only
for line in open(f"{REL}/constants.jsonl"):
    o = json.loads(line)
    c = o["id"]
    assert c == len(name_of)
    name_of.append(o["name"]); type_root.append(o["type"])
    role.append(RIX[o["role"]]); kind_induct.append(o["kind"] == "induct")
    kind_ctor.append(o["kind"] == "ctor"); kind_thm.append(o["kind"] == "thm")
    f_inst.append(o["is_instance"]); f_proj.append(o["is_projection"])
    f_int.append(o["is_internal"]); f_res.append(o["is_reserved"])
    tflat.extend(o["type_refs"]); toff.append(len(tflat))
    if o["value"] is not None and o["role"] == "definition":
        tr = set(o["type_refs"]); tr.add(c)
        bflat.extend(sorted(x for x in set(o["refs"]) if x not in tr))
    boff.append(len(bflat))
N = len(name_of)
log("constants", N)
const_of_name = {name_of[c]: c for c in range(N)}
ROLE = np.frombuffer(role, dtype=np.uint8)
IS_DEF = ROLE == RIX["definition"]
def root_part(i):
    while parent[i]:
        i = parent[i]
    return parts[i]
META = np.array([root_part(name_of[c]) == "Lean" for c in range(N)], dtype=bool)   # Lean's own namespace
BLOCK = np.array([is_str[name_of[c]] and parts[name_of[c]] == "_autoParam" for c in range(N)], dtype=bool)
log("Lean.* constants", int(META.sum()), "| _autoParam constants", int(BLOCK.sum()))
SYNTAX = next(c for c in range(N) if parts[name_of[c]] == "Syntax" and full(name_of[c]) == "Lean.Syntax")
BLOCK[SYNTAX] = True                                   # [noAP]: auto-param syntax never enters
TO = np.frombuffer(toff, dtype=np.int64); TF = np.frombuffer(tflat, dtype=np.int64)
BO = np.frombuffer(boff, dtype=np.int64); BF = np.frombuffer(bflat, dtype=np.int64)

def csr_from_lists(d):
    """{x: [ids]} -> (off, flat)"""
    cnt = np.zeros(N, dtype=np.int64)
    for x, v in d.items():
        cnt[x] = len(v)
    off = np.zeros(N + 1, dtype=np.int64); np.cumsum(cnt, out=off[1:])
    flat = np.zeros(int(off[-1]), dtype=np.int64)
    for x, v in d.items():
        flat[off[x]:off[x + 1]] = sorted(v)
    return off, flat

# equations (realised equation lemmas, definitions only), constructors + projections (inductives)
eq_of, cp_of = {}, {}
n_eq_lemmas = Counter()
for c in range(N):
    n = name_of[c]
    p = const_of_name.get(parent[n])
    if p is None:
        continue
    if is_str[n] and EQRE.fullmatch(parts[n]):
        n_eq_lemmas[ROLES[role[p]]] += 1
        if role[p] == RIX["definition"]:
            eq_of.setdefault(p, []).append(c)
    if kind_induct[p] and (kind_ctor[c] or f_proj[c]):
        cp_of.setdefault(p, []).append(c)
EO, EF = csr_from_lists(eq_of)
CO, CF = csr_from_lists(cp_of)
# equations where realised, else the body proxy
eqb = {x: list(eq_of[x]) for x in eq_of}
for x in np.flatnonzero(IS_DEF):
    x = int(x)
    if x not in eqb and BO[x + 1] > BO[x]:
        eqb[x] = BF[BO[x]:BO[x + 1]].tolist()
EBO, EBF = csr_from_lists(eqb)
HAS_EQ = np.diff(EO) > 0
HAS_BODY = np.diff(BO) > 0
log("definitions", int(IS_DEF.sum()), "with realised equations", int((HAS_EQ & IS_DEF).sum()),
    "with a body", int((HAS_BODY & IS_DEF).sum()), "| inductives with ctors/projections", len(cp_of))

def reverse_csr(mask):
    """x -> the constants s with mask[s] whose type_refs contain x (ascending s)"""
    lens = np.diff(TO)
    src = np.repeat(np.arange(N, dtype=np.int64), lens)
    sel = mask[src]
    dst, s = TF[sel], src[sel]
    o = np.argsort(dst, kind="stable")
    off = np.zeros(N + 1, dtype=np.int64); np.cumsum(np.bincount(dst, minlength=N), out=off[1:])
    return off, s[o]
INST = np.frombuffer(f_inst, dtype=np.uint8).astype(bool)
THM = ((ROLE == RIX["premise"]) & np.frombuffer(kind_thm, dtype=np.uint8).astype(bool)
       & ~np.frombuffer(f_int, dtype=np.uint8).astype(bool) & ~np.frombuffer(f_res, dtype=np.uint8).astype(bool))
RIO, RIF = reverse_csr(INST)
RTO, RTF = reverse_csr(THM)
RI_LEN, RT_LEN = np.diff(RIO), np.diff(RTO)
log("instances", int(INST.sum()), "reverse-instance edges", len(RIF), "| theorems", int(THM.sum()),
    "reverse-theorem edges", len(RTF))

# ---- views ----------------------------------------------------------------------------------
def print_view(r):
    """(tokens, referenced const_ids) of an L0 print with names replaced by index tokens (view_growth.py)"""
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

PV = np.full(N, -1, dtype=np.int64)                # print-view tokens where D10-faithful at L0
seen_r = set()
for line in open(f"{REL}/text/renders.jsonl"):
    r = json.loads(line)
    c = r["c"]
    if c in seen_r and r["form"] != "stmt":
        continue                                  # view_growth: the stmt render, else the sig
    seen_r.add(c)
    if r["level"] == 0 and r["status"] in FAITHFUL:
        PV[c] = print_view(r)[0]
    else:
        PV[c] = -1
del seen_r
log("D10-faithful L0 print views", int((PV >= 0).sum()))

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
TT = np.full(N, -1, dtype=np.int64)               # term-view tokens, computed on first use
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
def ensure_tt(ids):
    miss = ids[TT[ids] < 0]
    for c in miss.tolist():
        TT[c] = term_tokens(c)
def hybrid(ids):
    pv = PV[ids]
    return np.where(pv >= 0, pv, TT[ids])

# ---- the relational BFS ---------------------------------------------------------------------
R_T, R_C, R_E, R_I, R_P = range(5)
RELNAME = ["T", "C", "E", "I", "P"]
EMPTY = np.zeros(0, dtype=np.int64)
def gather(off, flat, fr):
    """concatenated rows flat[off[x]:off[x+1]] for x in fr, and the x each came from"""
    s = off[fr]; l = off[fr + 1] - s
    tot = int(l.sum())
    if tot == 0:
        return EMPTY, EMPTY
    cl = np.cumsum(l)
    return flat[np.repeat(s - (cl - l), l) + np.arange(tot)], np.repeat(fr, l)

inS = np.zeros(N, dtype=bool)
icnt = np.zeros(N, dtype=np.int32)
def bfs(T, I=0, E=None, C=False, P=None, noAP=False):
    """rows/term/hybrid after depth 0..KMAX and at exhaustion or cap; plus the added rows' credit"""
    inS[T] = True
    added = [np.array([T], dtype=np.int64)]
    ensure_tt(added[0])
    rows, ts, hs = 1, int(TT[T]), int(hybrid(added[0])[0])
    dep = [(rows, ts, hs)]
    credit_src, credit_rel, touched_i = [], [], []
    frontier, k, capped = added[0], 0, False
    while True:
        ids_l, src_l, rel_l = [], [], []
        def add(ids, src, rel):
            if len(ids):
                ids_l.append(ids); src_l.append(src); rel_l.append(np.full(len(ids), rel, dtype=np.int8))
        add(*gather(TO, TF, frontier), R_T)
        if C:
            add(*gather(CO, CF, frontier), R_C)
        if E == "eq":
            add(*gather(EO, EF, frontier), R_E)
        elif E == "eqbody":
            add(*gather(EBO, EBF, frontier), R_E)
        if I:
            fr = frontier[np.argsort(RI_LEN[frontier], kind="stable")]
            ids, src = gather(RIO, RIF, fr)
            if len(ids):
                if I == 1:
                    add(ids, src, R_I)
                else:
                    u, first, cnt = np.unique(ids, return_index=True, return_counts=True)
                    icnt[u] += cnt
                    touched_i.append(u)
                    sel = icnt[u] >= 2
                    f = np.sort(first[sel])
                    add(ids[f], src[f], R_I)
        if P is not None and k == 1:
            add(P[0], P[1], R_P)
        if not ids_l:
            break
        ids = np.concatenate(ids_l); src = np.concatenate(src_l); rel = np.concatenate(rel_l)
        keep = ~inS[ids]
        if noAP:
            keep &= ~BLOCK[ids]
        ids, src, rel = ids[keep], src[keep], rel[keep]
        if not len(ids):
            break
        _, first = np.unique(ids, return_index=True)
        first.sort()                               # first occurrence, in priority order
        new, src, rel = ids[first], src[first], rel[first]
        if rows + len(new) > CAP:
            new, src, rel = new[:CAP - rows], src[:CAP - rows], rel[:CAP - rows]
            capped = True
        inS[new] = True
        added.append(new)
        ensure_tt(new)
        rows += len(new); ts += int(TT[new].sum()); hs += int(hybrid(new).sum())
        credit_src.append(src); credit_rel.append(rel)
        k += 1
        dep.append((rows, ts, hs))
        if capped:
            break
        frontier = new
    for a in added:
        inS[a] = False
    for u in touched_i:
        icnt[u] = 0
    cone = dep[-1]
    while len(dep) <= KMAX:
        dep.append(cone)
    return dep[:KMAX + 1], cone, k, capped, added, credit_src, credit_rel

pcnt = np.zeros(N, dtype=np.int32)
pbring = np.zeros(N, dtype=np.int64)
P_MULTI = np.zeros(N, dtype=np.int64)
def from_readset(T, RO, RF, RLEN, multi=None):
    """the first relational step from R = type_refs(T), uncapped: how many related rows (by the
    reverse index RO/RF) mention >= 1 and >= 2 constants of R; and the >= 2 ones, most read-set
    constants first, each credited to the most specific read-set constant it mentions"""
    R = TF[TO[T]:TO[T + 1]]
    R = R[np.argsort(RLEN[R], kind="stable")]         # most specific first
    for x in R.tolist():
        idx = RF[RO[x]:RO[x + 1]]
        if len(idx):
            pcnt[idx] += 1
            nw = idx[pcnt[idx] == 1]
            pbring[nw] = x
    pcnt[T] = 0
    nz = np.flatnonzero(pcnt)
    rel2 = nz[pcnt[nz] >= 2]
    if multi is not None:                              # multi-credit: relating rows mentioning x
        for x in R.tolist():
            idx = RF[RO[x]:RO[x + 1]]
            if len(idx):
                multi[x] += int((pcnt[idx] >= 2).sum())
    o = np.argsort(-pcnt[rel2], kind="stable")
    ids = rel2[o]
    out = (len(nz), len(rel2), ids, pbring[ids].copy())
    pcnt[nz] = 0
    return out

EDGE_SETS = [
    ("T", dict()),
    ("T+I_rel2", dict(I=2)),
    ("T+I_raw", dict(I=1)),
    ("T+I_rel2+E_eq", dict(I=2, E="eq")),
    ("T+I_rel2+E_eqbody", dict(I=2, E="eqbody")),
    ("T+I_rel2+E_eq+C", dict(I=2, E="eq", C=True)),
    ("T+I_rel2+E_eq+C+P_rel2", dict(I=2, E="eq", C=True, P=True)),
    ("T+E_eq", dict(E="eq")),
    ("T+E_eqbody", dict(E="eqbody")),
    ("T+C", dict(C=True)),
    ("T+E_eq+C", dict(E="eq", C=True)),
    ("T+P_rel2", dict(P=True)),
    ("T+C [noAP]", dict(C=True, noAP=True)),
    ("T+E_eq+C [noAP]", dict(E="eq", C=True, noAP=True)),
]
rng = random.Random(SEED)
sample = rng.sample(served, min(SAMPLE, len(served)))
n = len(sample)
NE = len(EDGE_SETS)
DEP = np.zeros((NE, n, KMAX + 2, 3), dtype=np.int64)      # [..., depth 0..KMAX + cone, (rows, term, hybrid)]
CDEPTH = np.zeros((NE, n), dtype=np.int64)
CAPPED = np.zeros((NE, n), dtype=bool)
CREDIT = np.zeros((NE, 5, N), dtype=np.int32)
CREDIT_ST = np.zeros((NE, N), dtype=np.int32)
PRAW = np.zeros(n, dtype=np.int64); PREL2 = np.zeros(n, dtype=np.int64)
IRAW = np.zeros(n, dtype=np.int64); IREL2 = np.zeros(n, dtype=np.int64)
METAN = np.zeros((NE, n), dtype=np.int64); HAS_SYN = np.zeros((NE, n), dtype=bool)
NEITHER = Counter()
DEFS = {"T": Counter(), "T+I_rel2+E_eq": Counter()}
DEFS_DISTINCT = {"T": set(), "T+I_rel2+E_eq": set()}
for i, T in enumerate(sample):
    praw, prel2, pids, psrc = from_readset(T, RTO, RTF, RT_LEN, P_MULTI)
    PRAW[i], PREL2[i] = praw, prel2
    IRAW[i], IREL2[i] = from_readset(T, RIO, RIF, RI_LEN)[:2]
    for e, (name, spec) in enumerate(EDGE_SETS):
        sp = dict(spec)
        if sp.pop("P", False):
            sp["P"] = (pids, psrc)
        dep, cone, k, capped, added, csrc, crel = bfs(T, **sp)
        DEP[e, i, :KMAX + 1] = dep
        DEP[e, i, KMAX + 1] = cone
        CDEPTH[e, i] = k; CAPPED[e, i] = capped
        if csrc:
            s = np.concatenate(csrc); r = np.concatenate(crel)
            np.add.at(CREDIT[e], (r.astype(np.int64), s), 1)
            CREDIT_ST[e, np.unique(s)] += 1
        sh = np.concatenate(added)
        METAN[e, i] = int(META[sh].sum()); HAS_SYN[e, i] = bool((sh == SYNTAX).any())
        if name in DEFS:
            d = sh[IS_DEF[sh]]
            DEFS[name]["shown_definitions"] += len(d)
            DEFS[name]["with_realised_equations"] += int(HAS_EQ[d].sum())
            DEFS[name]["body_only"] += int((~HAS_EQ[d] & HAS_BODY[d]).sum())
            DEFS[name]["neither"] += int((~HAS_EQ[d] & ~HAS_BODY[d]).sum())
            DEFS_DISTINCT[name].update(d.tolist())
            if name == "T":
                NEITHER.update(d[~HAS_EQ[d] & ~HAS_BODY[d]].tolist())
    if (i + 1) % 500 == 0:
        dag.reopen()
        if (i + 1) % 2000 == 0:
            log("statements", i + 1)
log("growth done; term views computed", int((TT >= 0).sum()))

# ---- summary --------------------------------------------------------------------------------
def q(xs, p):
    xs = np.sort(xs); return int(xs[min(len(xs) - 1, int(p * len(xs)))])
def quant(xs):
    return [q(xs, .5), q(xs, .9), q(xs, .99), int(np.max(xs))]
def share(m):
    return round(float(np.mean(m)), 5)
summary = {"database": "258bae4d (v5d-mathlibonly release)", "n": n, "seed": SEED, "cap_rows": CAP,
           "kmax": KMAX, "faithful_print": sorted(FAITHFUL), "edge_sets": {},
           "relation_sizes": {"definitions": int(IS_DEF.sum()),
                              "definitions_with_realised_equations": int((HAS_EQ & IS_DEF).sum()),
                              "definitions_with_body": int((HAS_BODY & IS_DEF).sum()),
                              "definitions_with_equations_or_body": int(((HAS_EQ | HAS_BODY) & IS_DEF).sum()),
                              "equation_lemmas_by_parent_role": dict(n_eq_lemmas),
                              "inductives_with_ctors_or_projections": len(cp_of),
                              "ctor_and_projection_edges": len(CF),
                              "instances": int(INST.sum()), "reverse_instance_edges": len(RIF),
                              "theorems": int(THM.sum()), "reverse_theorem_edges": len(RTF),
                              "d10_faithful_l0_prints": int((PV >= 0).sum())}}
for e, (name, spec) in enumerate(EDGE_SETS):
    tab = []
    for j in range(KMAX + 2):
        rows, term, hyb = DEP[e, :, j, 0], DEP[e, :, j, 1], DEP[e, :, j, 2]
        row = {"depth": j if j <= KMAX else "cone", "rows": quant(rows), "term": quant(term), "hybrid": quant(hyb),
               "rows_gt": {str(K): share(rows > K) for K in ROWS_K},
               "term_gt": {str(B): share(term > B) for B in TOK_B},
               "hybrid_gt": {str(B): share(hyb > B) for B in TOK_B}}
        if j <= KMAX:
            row["exhausted"] = share((CDEPTH[e] <= j) & ~CAPPED[e])
            row["capped"] = share(CAPPED[e] & (CDEPTH[e] <= j))
        else:
            row["cone_depth"] = quant(CDEPTH[e])
            row["capped"] = share(CAPPED[e])
        tab.append(row)
    tot = CREDIT[e].sum(axis=0)
    by_rel = {RELNAME[r]: int(CREDIT[e, r].sum()) for r in range(5) if CREDIT[e, r].sum()}
    hubs = []
    for c in np.argsort(-tot, kind="stable")[:20]:
        c = int(c)
        if tot[c] == 0:
            break
        hubs.append({"const": c, "name": full(name_of[c]), "role": ROLES[role[c]], "rows": int(tot[c]),
                     "statements": int(CREDIT_ST[e, c]),
                     "by_relation": {RELNAME[r]: int(CREDIT[e, r, c]) for r in range(5) if CREDIT[e, r, c]}})
    summary["edge_sets"][name] = {"spec": {k: v for k, v in spec.items()}, "depths": tab,
                                  "rows_added_by_relation": by_rel,
                                  "lean_namespace_rows": quant(METAN[e]), "share_with_lean_namespace_rows": share(METAN[e] > 0),
                                  "share_holding_Lean.Syntax": share(HAS_SYN[e]), "hubs": hubs}
summary["readset_step"] = {
    "note": "rows related to R = type_refs(target) in one step, uncapped: instances / theorems whose type_refs contain >= 1 (raw) or >= 2 (rel2) constants of R",
    "I_raw_count": quant(IRAW), "I_rel2_count": quant(IREL2),
    "I_rel2_count_gt": {str(K): share(IREL2 > K) for K in (0, 32, 64, 2000)},
    "P_raw_count": quant(PRAW), "P_rel2_count": quant(PREL2),
    "P_rel2_count_gt": {str(K): share(PREL2 > K) for K in (0, 32, 64, 2000)}}
summary["P"] = {"P_raw_count": quant(PRAW), "P_rel2_count": quant(PREL2),
                "P_rel2_count_gt": {str(K): share(PREL2 > K) for K in (0, 32, 64, 2000)},
                "P_rel2_multi_credit_hubs": [
                    {"const": int(c), "name": full(name_of[int(c)]), "role": ROLES[role[int(c)]],
                     "relating_premises": int(P_MULTI[c])}
                    for c in np.argsort(-P_MULTI, kind="stable")[:20]]}
summary["shown_definitions"] = {
    k: {**dict(v), "distinct": len(DEFS_DISTINCT[k]),
        "distinct_with_realised_equations": int(HAS_EQ[list(DEFS_DISTINCT[k])].sum()) if DEFS_DISTINCT[k] else 0,
        "distinct_body_only": int((~HAS_EQ & HAS_BODY)[list(DEFS_DISTINCT[k])].sum()) if DEFS_DISTINCT[k] else 0}
    for k, v in DEFS.items()}
summary["shown_definitions"]["T_neither_top"] = [
    {"name": full(name_of[c]), "pairs": k} for c, k in NEITHER.most_common(15)]
summary["term_views_computed"] = int((TT >= 0).sum())
json.dump(summary, open(f"{OUT}/{TAG}.json", "w"), indent=1, ensure_ascii=False)

if True:                       # the tables go to stdout, after the log: run as `... > {TAG}.txt`
    def P_(*a):
        print(*a)
    P_(f"E1 relational cone: {n} served statements (seed {SEED}), cap {CAP} rows; quantiles = "
       f"[median, p90, p99, max]; capped statements are censored at the cap")
    P_("relation sizes:", json.dumps(summary["relation_sizes"], ensure_ascii=False))
    for name, d in summary["edge_sets"].items():
        P_(f"\n== {name}   rows added by relation: {d['rows_added_by_relation']}")
        P_(f"   rows named Lean.* {d['lean_namespace_rows']} (share of contexts with any {d['share_with_lean_namespace_rows']}; "
           f"holding Lean.Syntax {d['share_holding_Lean.Syntax']})")
        P_(f"  {'depth':>5} {'rows':>24} {'term tokens':>28} {'hybrid tokens':>28}  >32 >64 rows | term >512/1k/2k | hybrid >512/1k/2k | exh cap")
        for r in d["depths"]:
            P_(f"  {str(r['depth']):>5} {str(r['rows']):>24} {str(r['term']):>28} {str(r['hybrid']):>28}  "
               f"{r['rows_gt']['32']:.3f} {r['rows_gt']['64']:.3f} | "
               f"{r['term_gt']['512']:.3f} {r['term_gt']['1024']:.3f} {r['term_gt']['2048']:.3f} | "
               f"{r['hybrid_gt']['512']:.3f} {r['hybrid_gt']['1024']:.3f} {r['hybrid_gt']['2048']:.3f} | "
               f"{r.get('exhausted', '-')} {r['capped']}" + (f"  cone depth {r['cone_depth']}" if 'cone_depth' in r else ""))
        P_("  hubs (rows brought, statements, by relation):")
        for h in d["hubs"]:
            P_(f"    {h['rows']:>8} {h['statements']:>6}  {h['name']} [{h['role']}] {h['by_relation']}")
    rs = summary["readset_step"]
    P_("\n== first relational step from the read-set, uncapped:")
    P_("  instances: I_raw", rs["I_raw_count"], "I_rel2", rs["I_rel2_count"], "share I_rel2 >", rs["I_rel2_count_gt"])
    P_("  theorems:  P_raw", rs["P_raw_count"], "P_rel2", rs["P_rel2_count"], "share P_rel2 >", rs["P_rel2_count_gt"])
    P_("  multi-credit hubs (relating premises mentioning the constant, summed over statements):")
    for h in summary["P"]["P_rel2_multi_credit_hubs"]:
        P_(f"    {h['relating_premises']:>10}  {h['name']} [{h['role']}]")
    P_("\n== shown definitions (pairs statement x definition; distinct):")
    for k, v in summary["shown_definitions"].items():
        P_(f"  {k}: {v}")
log("done")
