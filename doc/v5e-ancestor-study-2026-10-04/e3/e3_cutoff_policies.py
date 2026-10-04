"""E3 (v5e extended ancestor study, 2026-10-04): CUTOFF POLICIES computed from the TARGET and BASE only
(never the gold proof), scored against what the gold proof needs.

EXAMPLES. E1's seeded 20,000 served statements (seed 20261004), or the first SAMPLE of them. Per target:
  W     the gold WRITE-SET, used only to build BASE and to score: the constants the gold proof's
        DENOTING spans name (term, field_notation, leading_dot, alias), the target excluded, exactly
        as m2_m6_slates.py computes it (the vendored reader's proof_records_of + the view's
        occurrence_kind; LeanDLLM-v5e on PYTHONPATH). Module records are parsed through a line filter
        that skips the record kinds proof_records_of never reads (render, local, row, check, file);
        the trial checks the filter against the reader's own loader, row by row.
  D     distractors, |D| = max(8, |W|), drawn per statement (seeded by the statement) from the
        universe G of constants that are gold for some served row (W over all 185,361 served rows;
        uniform over G's distinct constants within a stratum), matched to W's role mix and type
        length: one draw per member of W from its stratum (role, floor(log2 term-view length)), the
        extra draws (|W| < 8) from the strata of uniformly chosen members of W; an empty W draws its 8
        strata from the gold occurrences of all served rows. A stratum with nothing left falls back
        to the nearest length bucket of the same role, then to the role, then to G.
  BASE  W u D, handed to every policy as an unordered set (canonicalised to sorted const ids).

POLICIES (the context rows besides BASE; a policy sees only the target and BASE):
  P0      none.
  P1      the target's type_refs (depth 1).
  P2      the type cone (type_refs closure) of {target} u BASE.
  P3      T+E_eq from {target} u BASE: P2 plus the realised equation lemmas (f.eq_<n>, f.eq_def) of
          every shown definition, closed again.
  P4c8/c4 P3 plus constructors and projections of shown inductives/structures/classes, at most 8 / 4
          per inductive (constructors in const-id order, then projections in field order), with E1's
          auto-param filter [noAP] (no `_autoParam` constant and no Lean.Syntax enters by any relation).
  P5@K    the first K rows (K = 16, 32, 64) of P3's order, then (only when P3 has fewer than K rows)
          a relational fill: instances whose type_refs contain >= 2 shown constants (I_rel2), ranked
          by how many (then const id), up to K rows in all.
  P6@K    the same with REVERSE PREMISES as the fill: theorems (role premise, kind thm, neither
          internal nor reserved) whose type_refs contain >= 2 shown constants.
  P5+32 / P6+32  P3 whole plus the top 32 rows of the fill (a budget on the fill alone).
ORDER. Every list is breadth-first from {target} u BASE (the target first, then BASE by const id),
relations within a depth in the order T, E, C, and depth 1 led by D1: the target's own read-set
rows that are neither instances nor projections. A budget cuts that order.

METRICS per policy ([median, p90, p99, max]):
  rows    context rows, and total rows (target + BASE + context);
  tokens  total term-view and hybrid tokens of the example (E1 conventions; hybrid = the L0 print
          where it reads back under D10 identity: exact, alpha, alpha_univ; else the term view);
          shares over 32/64 total rows and 1,024/2,048 total tokens;
  OOC     out-of-context indices: constants that a shown view references (term view: type_refs;
          hybrid: the print's references where the print is used) whose own row is not shown;
          distinct per example, and (row, index) pairs;
  ID      identity, on a seeded subsample of the examples: E2's colour refinement (V1 and V2eq,
          k = 3) RESTRICTED to the example: nodes = the shown rows plus the constants their type
          slots reference (opaque: no row, one initial colour), relations (constructors,
          projections, reverse instances, equations, reverse premises) only between shown rows. A
          shown row is unique when no other node of the example shares its colour. Reported: share
          of BASE u context rows unique; the same rows under the FULL-graph colours (unique among the
          example's nodes, and unique among all 749,141 constants); share of W unique (restricted).
  LEAK    C8: AUC of gold (in W) vs distractor BASE rows from the row features the policy exposes:
          n_rel (shown rows related to the row by the policy's relations: its own type_refs shown,
          shown rows whose type mentions it, its shown equations / equation parent, its shown
          constructors-projections / parent structure), carries shown equations, term and hybrid
          view length, role; one AUC per feature (pooled; role scored by its gold rate), a combined
          cross-fitted logistic score (pooled and within-example), and, not exposed by any policy,
          diagnostics: in the target's read-set, gold popularity (served rows it is gold for).
NEGATIVE CONTROL. On a subsample every policy is recomputed with BASE handed over in a shuffled
order next to a permuted gold labelling; every context must be byte-identical. The combined
score's AUC with labels permuted within each example must sit at 0.5.
RULE (cutoff_v1's c_max): the smallest budget in {16, 32, 48} that keeps every D1 row (not already
in BASE) for >= 95% of print-family and >= 85% of term-family examples (print family: the target's
L0 print is D10-faithful). Under the D1-first order, D1 is kept at c_max iff |D1| <= c_max. Also
reported: D1 read off the target's VIEW (print references for the print family), and a plain BFS
order (the target's read-set in const-id order, instances and projections not deferred).

Read-only over the v5d-mathlibonly release; DAG through numpy memmaps (re-opened periodically).
Usage: PYTHONPATH=/home/maxbrain/LeanDLLM-v5e e3_cutoff_policies.py [SAMPLE] [TAG] [ID_N] [CTRL_N]
[trial] > TAG.txt; writes TAG.json. `trial` builds G from the sampled rows' modules only and checks
the module-record filter against the reader's loader.
"""
import hashlib, json, math, random, re, sys, time, types
from array import array
from collections import Counter, defaultdict
import numpy as np
from scmd.data.vendor import scmdb_reader as R
from scmd.data.view.source import occurrence_kind, case_label_spans, DENOTING

REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5e/ancestors"
SAMPLE = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
TAG = sys.argv[2] if len(sys.argv) > 2 else "e3_cutoff_policies"
ID_N = int(sys.argv[3]) if len(sys.argv) > 3 else 2000
CTRL_N = int(sys.argv[4]) if len(sys.argv) > 4 else 2000
TRIAL = len(sys.argv) > 5 and sys.argv[5] == "trial"
SEED = 20261004
KWL = 3
FAITHFUL = {"exact", "alpha", "alpha_univ"}          # D10
REFK = {"head", "head_abbrev", "notation"}
WORD = re.compile(r"\w+|[^\w\s]")
EQRE = re.compile(r"eq_\d+|eq_def|eq_unfold")
CAPS = (8, 4)
BUDGETS = (16, 32, 64)
RULE_BUDGETS = (16, 32, 48, 64)
t0 = time.time()
def log(*a):
    print(f"[{time.time() - t0:7.1f}s]", *a, flush=True)

# ---- names and constants -----------------------------------------------------------------------
parent, kinds, parts = array("q", [0]), [""], [""]
for line in open(f"{REL}/names.jsonl"):
    p, k, s = json.loads(line)[:3]
    parent.append(p); kinds.append(k); parts.append(str(s))
def name_parts(i):
    out = []
    while i:
        out.append((kinds[i], parts[i])); i = parent[i]
    return tuple(reversed(out))
def full(i):
    return ".".join(p for _, p in name_parts(i))
LV = [json.loads(l)[0] for l in open(f"{REL}/levels.jsonl")]
def sort_kind(level_id):
    k = LV[level_id] if 0 <= level_id < len(LV) else "?"
    return "P" if k == "zero" else ("T" if k == "succ" else "S")
log("names", len(parent) - 1)

ROLES = ["premise", "definition", "instance", "recursor", "projection", "constructor", "inductive",
         "class", "axiom", "quot"]
RIX = {r: i for i, r in enumerate(ROLES)}
name_of, type_root = array("q"), array("q")
role = bytearray(); k_induct = bytearray(); k_ctor = bytearray(); k_thm = bytearray()
f_inst = bytearray(); f_proj = bytearray(); f_int = bytearray(); f_res = bytearray()
toff, tflat = array("q", [0]), array("q")
for line in open(f"{REL}/constants.jsonl"):
    o = json.loads(line)
    assert o["id"] == len(name_of)
    name_of.append(o["name"]); type_root.append(o["type"]); role.append(RIX[o["role"]])
    k_induct.append(o["kind"] == "induct"); k_ctor.append(o["kind"] == "ctor"); k_thm.append(o["kind"] == "thm")
    f_inst.append(o["is_instance"]); f_proj.append(o["is_projection"])
    f_int.append(o["is_internal"]); f_res.append(o["is_reserved"])
    tflat.extend(o["type_refs"]); toff.append(len(tflat))
N = len(name_of)
const_of_name = {name_of[c]: c for c in range(N)}
TO = np.frombuffer(toff, dtype=np.int64); TF = np.frombuffer(tflat, dtype=np.int64)
def tref(c):
    return tflat[toff[c]:toff[c + 1]]
ROLE = np.frombuffer(role, dtype=np.uint8)
IP = bytearray(r in (RIX["instance"], RIX["projection"]) for r in role)       # deferred at depth 1
INST = np.frombuffer(f_inst, dtype=np.uint8).astype(bool)
THM = ((ROLE == RIX["premise"]) & np.frombuffer(k_thm, dtype=np.uint8).astype(bool)
       & ~np.frombuffer(f_int, dtype=np.uint8).astype(bool) & ~np.frombuffer(f_res, dtype=np.uint8).astype(bool))
INSTb, THMb = bytearray(INST.tobytes()), bytearray(THM.tobytes())
log("constants", N)

# ---- the DAG ------------------------------------------------------------------------------------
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
TT = np.full(N, -1, dtype=np.int64)                   # term-view tokens (E1), on first use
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

# ---- relations ------------------------------------------------------------------------------------
def csr_from_lists(d):
    cnt = np.zeros(N, dtype=np.int64)
    for x, v in d.items():
        cnt[x] = len(v)
    off = np.zeros(N + 1, dtype=np.int64); np.cumsum(cnt, out=off[1:])
    flat = np.zeros(int(off[-1]), dtype=np.int64)
    for x, v in d.items():
        flat[off[x]:off[x + 1]] = v
    return off, flat
def reverse_csr(mask):
    lens = np.diff(TO)
    src = np.repeat(np.arange(N, dtype=np.int64), lens)
    sel = mask[src]
    dst, s = TF[sel], src[sel]
    o = np.argsort(dst, kind="stable")
    off = np.zeros(N + 1, dtype=np.int64); np.cumsum(np.bincount(dst, minlength=N), out=off[1:])
    return off, s[o]
EQDEF, EQANY = {}, {}                  # definition -> realised equation lemmas (E1); any parent (E2)
CTORS, PROJS = defaultdict(list), defaultdict(list)
EQ_PARENT = np.full(N, -1, dtype=np.int64); C_PARENT = np.full(N, -1, dtype=np.int64)
CTOR_PARENT = np.full(N, -1, dtype=np.int64); PROJ_PARENT = np.full(N, -1, dtype=np.int64)
for c in range(N):
    n = name_of[c]
    p = const_of_name.get(parent[n])
    if p is None:
        continue
    if kinds[n] == "s" and EQRE.fullmatch(parts[n]):
        EQANY.setdefault(p, []).append(c); EQ_PARENT[c] = p
        if role[p] == RIX["definition"]:
            EQDEF.setdefault(p, []).append(c)
    if k_induct[p] and k_ctor[c]:
        CTORS[p].append(c); CTOR_PARENT[c] = p; C_PARENT[c] = p
    if k_induct[p] and f_proj[c]:
        PROJS[p].append(c); PROJ_PARENT[c] = p; C_PARENT[c] = p
HAS_EQDEF = np.zeros(N, dtype=bool); HAS_EQDEF[list(EQDEF)] = True
EQP, CP = array("q", EQ_PARENT.tolist()), array("q", C_PARENT.tolist())
CTP, PJP = array("q", CTOR_PARENT.tolist()), array("q", PROJ_PARENT.tolist())
# projections in FIELD order: the position of the field's name among the constructor's binders
def binder_names(root):
    TAGm, F = dag.TAG, dag.F
    out, v = [], root
    while TAGm[v] == 5:
        out.append(parts[F[0][v]]); v = F[3][v]
    return out
CLIST = {}
for p in set(CTORS) | set(PROJS):
    cs = sorted(CTORS.get(p, ()))
    order = binder_names(type_root[cs[0]]) if len(cs) == 1 else []
    pos = {b: i for i, b in reversed(list(enumerate(order)))}
    ps = sorted(PROJS.get(p, ()), key=lambda y: (pos.get(parts[name_of[y]], 1 << 30), y))
    CLIST[p] = cs + ps
CTORS, PROJS = dict(CTORS), dict(PROJS)
def root_part(i):
    while parent[i]:
        i = parent[i]
    return parts[i]
BLOCK = bytearray(kinds[name_of[c]] == "s" and parts[name_of[c]] == "_autoParam" for c in range(N))
SYNTAX = next(c for c in range(N) if parts[name_of[c]] == "Syntax" and full(name_of[c]) == "Lean.Syntax")
BLOCK[SYNTAX] = 1
RIO, RIF = reverse_csr(INST)
RTO, RTF = reverse_csr(THM)
log("relations: definitions with realised equations", len(EQDEF), "| inductives with C rows", len(CLIST),
    "| blocked (noAP)", sum(BLOCK), "| instances", int(INST.sum()), "| theorems", int(THM.sum()))

# ---- print views (D10) ------------------------------------------------------------------------------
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
def hrefs(c):
    return PVREFS[c] if PV[c] >= 0 else tref(c)

# ---- E2: skeletons, slots, and the full-graph colours (V1, V2eq at k = 3) ---------------------------
CAPN = 50000
def skeleton(root):
    """M3's skeleton digest (None when capped) and its slots in first-occurrence order"""
    TAGm, F = dag.TAG, dag.F
    idx, out, st, n = {}, [], [root], 0
    while st:
        v = st.pop()
        n += 1
        if n > CAPN:
            return None, None
        t = TAGm[v]
        if t == 0:
            out.append(("b", F[0][v]))
        elif t == 1:
            out.append(("s", sort_kind(F[0][v])))
        elif t == 2:
            out.append(("c", idx.setdefault(F[0][v], len(idx))))
        elif t == 3:
            out.append(("a",)); st.append(F[1][v]); st.append(F[0][v])
        elif t in (4, 5):
            out.append(("L" if t == 4 else "P", F[1][v])); st.append(F[3][v]); st.append(F[2][v])
        elif t == 6:
            out.append(("let",)); st.append(F[3][v]); st.append(F[2][v]); st.append(F[1][v])
        elif t in (7, 8):
            out.append(("lit", t, F[0][v]))
        elif t == 9:
            st.append(F[1][v])
        elif t == 10:
            out.append(("p", idx.setdefault(("struct", F[0][v]), len(idx)), F[1][v])); st.append(F[2][v])
    return hashlib.blake2b(repr(out).encode(), digest_size=12).digest(), list(idx)
if ID_N <= 0:                                          # identity not measured: no skeletons needed
    log("identity skipped (ID_N = 0)")
DIG = np.zeros((N if ID_N > 0 else 0, 12), dtype=np.uint8)
CAPPED = np.zeros(N, dtype=bool)
soff, sflat = array("q", [0]), array("q")
memo = {}
for c in range(N if ID_N > 0 else 0):
    r = type_root[c]
    got = memo.get(r)
    if got is None:
        d, keys = skeleton(r)
        if d is None:
            got = (hashlib.blake2b(b"capped|%d" % int(math.log2(tt(c))), digest_size=12).digest(), None)
        else:
            got = (d, [const_of_name.get(k[1] if isinstance(k, tuple) else k, -1) for k in keys])
        memo[r] = got
    d, slots = got
    DIG[c] = np.frombuffer(d, dtype=np.uint8)
    if slots is None:
        CAPPED[c] = True
        sflat.extend(tref(c))
    else:
        sflat.extend(slots)
    soff.append(len(sflat))
    if (c + 1) % 50000 == 0:
        memo.clear()
        dag.reopen()
del memo
SO, SF = np.frombuffer(soff, dtype=np.int64), np.frombuffer(sflat, dtype=np.int64)
CAPb = bytearray(CAPPED.tobytes())
def slots_of(c):
    return sflat[soff[c]:soff[c + 1]]
def ranks(keys):
    u, inv = np.unique(keys, return_inverse=True)
    return inv.reshape(-1).astype(np.int64), len(u)
C0, n0 = ranks(np.ascontiguousarray(DIG).view(np.dtype((np.void, 12))).reshape(-1)) if ID_N > 0 else (None, 0)
del DIG
log("skeletons: capped", int(CAPPED.sum()), "colours", n0)

RELS = {"ctor": csr_from_lists({p: sorted(v) for p, v in CTORS.items()}),
        "proj": csr_from_lists({p: sorted(v) for p, v in PROJS.items()}),
        "inst": (RIO, RIF), "eq": csr_from_lists({p: sorted(v) for p, v in EQANY.items()}),
        "prem": (RTO, RTF)}
VARIANTS = {"V1": ("ctor", "proj", "inst"), "V2eq": ("ctor", "proj", "inst", "eq", "prem")}
U = np.uint64
def mix(z):
    z = z ^ (z >> U(30)); z = z * U(0xbf58476d1ce4e5b9)
    z = z ^ (z >> U(27)); z = z * U(0x94d049bb133111eb)
    return z ^ (z >> U(31))
GOLD, POSK = U(0x9e3779b97f4a7c15), U(0xd6e8feb86659fd93)
def salt(*a):
    return U(int.from_bytes(hashlib.blake2b(repr(a).encode(), digest_size=8).digest(), "little"))
def seg_sum(off, vals):
    cs = np.zeros(len(vals) + 1, dtype=np.uint64)
    np.cumsum(vals, out=cs[1:])
    return cs[off[1:]] - cs[off[:-1]]
SLOT_OWNER = np.repeat(np.arange(len(SO) - 1, dtype=np.int64), np.diff(SO))
SLOT_POS = (np.arange(len(SF), dtype=np.int64) - SO[:-1][SLOT_OWNER]).astype(np.uint64)
SLOT_POS[CAPPED[SLOT_OWNER]] = U(0)
SLOT_TAG = np.where(CAPPED[SLOT_OWNER], U(1), U(0))
SLOT_N = np.diff(SO).astype(np.uint64)
del SLOT_OWNER
def refine(col, n_col, classes):
    c64 = col.astype(np.uint64)
    sc = np.where(SF >= 0, SF, 0)
    sval = np.where(SF >= 0, col[sc], n_col).astype(np.uint64)
    lanes = []
    for lane in (0, 1):
        h = mix(c64 * GOLD + salt("self", lane))
        w = mix(mix(sval * GOLD + salt("slot", lane)) + SLOT_POS * POSK + SLOT_TAG * salt("capped", lane))
        h = mix(h ^ mix(seg_sum(SO, w) + salt("slots", lane)))
        h = mix(h ^ mix(SLOT_N + salt("nslots", lane)))
        for cls in classes:
            off, flat = RELS[cls]
            w = mix(col[flat].astype(np.uint64) * GOLD + salt(cls, lane))
            h = mix(h ^ mix(seg_sum(off, w) + salt(cls, "sum", lane)))
            h = mix(h ^ mix(np.diff(off).astype(np.uint64) + salt(cls, "n", lane)))
        lanes.append(h)
    d = np.empty(N, dtype=[("a", "<u8"), ("b", "<u8")])
    d["a"], d["b"] = lanes
    return ranks(d)
FULL, GUNIQ = {}, {}
for vname, classes in (VARIANTS.items() if ID_N > 0 else ()):
    col, ncol = C0, n0
    for k in range(KWL):
        col, ncol = refine(col, ncol, classes)
    FULL[vname] = col
    GUNIQ[vname] = np.bincount(col)[col] == 1
    log(f"full-graph {vname} k={KWL}: classes {ncol}, unique constants {int(GUNIQ[vname].sum())}")
del SLOT_POS, SLOT_TAG
FULLL = {v: array("q", c.tolist()) for v, c in FULL.items()}

# ---- W: the gold write-sets of every served row --------------------------------------------------
trows = []
for line in open(f"{REL}/text/rows.jsonl"):
    t = json.loads(line)
    if t["status"] == "ok":
        trows.append({k: t.get(k) for k in ("row", "c", "module", "proof", "row_refs")})
served = [t["c"] for t in trows]
rng = random.Random(SEED)
sample = rng.sample(served, 20000)[:SAMPLE]           # E1's seeded 20,000, the first SAMPLE of them
log("served", len(served), "sample", len(sample))

db = R.Database(REL)
KEEP = {"decl", "comment", "occ", "tactic", "macro"}
KIND = re.compile(r'"t":"([a-z_]+)"')
def fast_module(self, module):
    """the reader's _module, reading only the record kinds proof_records_of uses"""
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
reader_module = db._module
db._module = types.MethodType(fast_module, db)
_disp = {}
def display(c):
    s = _disp.get(c)
    if s is None:
        s = _disp[c] = R.display_parts(R.user_parts(name_parts(name_of[c])))
    return s
def proof_refs(t, recs):
    """m2_m6_slates.proof_refs"""
    text = t["proof"]
    tactics = [(o["s"], o["e"], str(o.get("kind", ""))) for o in recs if o["t"] == "tactic"]
    alts = case_label_spans(text, tactics)
    out = []
    for o in recs:
        if o["t"] == "tactic" or o.get("const") is None:
            continue
        s, e = o["s"], o["e"]
        k = occurrence_kind(o, display(int(o["const"])), text[s:e], before=text[max(0, s - 2):s],
                            after=text[e:e + 4], case_label=any(a <= s and e <= b for a, b in alts))
        if k is not None:
            out.append((int(o["const"]), k, text[s:e]))
    return out
def write_set(t):
    try:
        recs = db.proof_records_of(t, ("occ", "tactic"))
    except Exception:
        return None
    if recs is None:
        return None
    return tuple(sorted({x for x, k, _ in proof_refs(t, recs) if k in DENOTING} - {t["c"]}))
sample_set = set(sample)
by_mod = defaultdict(list)
for t in trows:
    by_mod[t["module"]].append(t)
mods = sorted(by_mod)
if TRIAL:
    keep_mods = {t["module"] for t in trows if t["c"] in sample_set}
    mods = [m for m in mods if m in keep_mods]
Wmap = {}
filter_checked = filter_mismatch = 0
for j, m in enumerate(mods):
    for t in by_mod[m]:
        Wmap[t["c"]] = write_set(t)
    if TRIAL:                                          # the line filter against the reader's loader
        db._modcache = None
        db._module = reader_module
        for t in by_mod[m]:
            if t["c"] in sample_set:
                filter_checked += 1
                filter_mismatch += write_set(t) != Wmap[t["c"]]
        db._modcache = None
        db._module = types.MethodType(fast_module, db)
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
log("W: rows", len(Wmap), "unaligned", n_unaligned, "universe G", len(G),
    "| filter check", filter_checked, "rows,", filter_mismatch, "mismatches")

# ---- distractors ----------------------------------------------------------------------------------
def bucket(c):
    return int(math.log2(max(1, tt(c))))
STRATUM = {c: (role[c], bucket(c)) for c in G}
STRATA = defaultdict(list); BYROLE = defaultdict(list)
for c in G:
    STRATA[STRATUM[c]].append(c); BYROLE[role[c]].append(c)
GOLD_OCC = [STRATUM[x] for v in Wmap.values() if v for x in v]
fallbacks = Counter()
def draw_from(pool, excl, rng):
    for _ in range(8):
        x = pool[rng.randrange(len(pool))]
        if x not in excl:
            return x
    cand = [x for x in pool if x not in excl]
    return cand[rng.randrange(len(cand))] if cand else None
def distractors(T, W):
    rng = random.Random(f"{SEED}:{T}")
    Ws = sorted(W)
    if Ws:
        strata = [STRATUM[x] for x in Ws]
        strata += [STRATUM[Ws[rng.randrange(len(Ws))]] for _ in range(max(0, 8 - len(Ws)))]
    else:
        strata = [GOLD_OCC[rng.randrange(len(GOLD_OCC))] for _ in range(8)]
    excl = set(Ws); excl.add(T)
    D = []
    for ro, b in strata:
        x = draw_from(STRATA[(ro, b)], excl, rng)
        if x is None:
            for d in (1, 2, 3, 4, 5, 6, 7, 8):
                for bb in (b - d, b + d):
                    if (ro, bb) in STRATA:
                        x = draw_from(STRATA[(ro, bb)], excl, rng)
                        if x is not None:
                            break
                if x is not None:
                    fallbacks["nearest_bucket"] += 1
                    break
        if x is None:
            x = draw_from(BYROLE[ro], excl, rng)
            if x is not None:
                fallbacks["role"] += 1
        if x is None:
            x = draw_from(G, excl, rng)
            fallbacks["universe"] += 1
        D.append(x); excl.add(x)
    return D

# ---- policies ---------------------------------------------------------------------------------------
def bfs(S0, T, E, cap, noAP):
    shown = set(S0)
    out, frontier, first = [], S0, True
    tr = set(tref(T))
    while frontier:
        nT, nE, nC = [], [], []
        for x in frontier:
            for y in tref(x):
                if y not in shown and not (noAP and BLOCK[y]):
                    shown.add(y); nT.append(y)
        if E:
            for x in frontier:
                for y in EQDEF.get(x, ()):
                    if y not in shown and not (noAP and BLOCK[y]):
                        shown.add(y); nE.append(y)
        if cap:
            for x in frontier:
                for y in CLIST.get(x, ())[:cap]:
                    if y not in shown and not (noAP and BLOCK[y]):
                        shown.add(y); nC.append(y)
        if first:                                  # D1 leads: the target's non-instance, non-projection reads
            lead = [y for y in nT if y in tr and not IP[y]]
            nT = lead + [y for y in nT if not (y in tr and not IP[y])]
            first = False
        layer = nT + nE + nC
        out += layer
        frontier = layer
    return out
FCNT = np.zeros(N, dtype=np.int32)
def fill(shown, RO, RF, limit):
    """rows (not shown) whose type_refs contain >= 2 shown constants, most first, then const id"""
    hit = False
    for x in shown:
        a, b = RO[x], RO[x + 1]
        if b > a:
            FCNT[RF[a:b]] += 1                         # a reverse list holds each row once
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
POLICIES = ["P0", "P1", "P2", "P3", "P4c8", "P4c4"] + [f"P5@{K}" for K in BUDGETS] + \
           [f"P6@{K}" for K in BUDGETS] + ["P5+32", "P6+32"]
EXPOSE = {p: ("E" if p not in ("P0", "P1", "P2") else "") + ("C" if p.startswith("P4") else "") for p in POLICIES}
def policies(T, base):
    """every policy's ordered context, from the target and BASE alone (BASE canonicalised)"""
    B = sorted(set(base) - {T})
    S0 = [T] + B
    s0 = set(S0)
    out = {"P0": [], "P1": [y for y in tref(T) if y not in s0 and not IP[y]] +
                         [y for y in tref(T) if y not in s0 and IP[y]]}
    out["P2"] = bfs(S0, T, False, 0, False)
    out["P3"] = p3 = bfs(S0, T, True, 0, False)
    for cap in CAPS:
        out[f"P4c{cap}"] = bfs(S0, T, True, cap, True)
    shown3 = s0 | set(p3)
    fI = fill(shown3, RIO, RIF, 64)
    fP = fill(shown3, RTO, RTF, 64)
    for K in BUDGETS:
        out[f"P5@{K}"] = (p3 + fI)[:K] if len(p3) < K else p3[:K]
        out[f"P6@{K}"] = (p3 + fP)[:K] if len(p3) < K else p3[:K]
    out["P5+32"] = p3 + fI[:32]
    out["P6+32"] = p3 + fP[:32]
    return out
def digest(order):
    return hashlib.sha256(np.asarray(order, dtype=np.int64).tobytes()).hexdigest()

# ---- per-policy measurements ------------------------------------------------------------------------
def measure(T, B, ctx, expose):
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
        if "C" in expose:
            n += sum(1 for z in CLIST.get(x, ()) if z in shown) + (CP[x] in shown)
        rows.append((n, eqs > 0))
    return (len(ctx), 1 + len(B) + len(ctx), term, hyb, len(ooc_t), pairs_t, len(ooc_h), pairs_h), rows

def wl_example(T, B, ctx):
    """unique flags (V1, V2eq, restricted, k = KWL) and node set of the example's shown subgraph"""
    shown_l = [T] + list(B) + list(ctx)
    shown = set(shown_l)
    slots = {y: list(slots_of(y)) for y in shown}
    nodes = set(shown)
    for y in shown:
        nodes.update(s for s in slots[y] if s >= 0)
    rel = {k: defaultdict(list) for k in ("ctor", "proj", "inst", "eq", "prem")}
    for y in shown:
        p = CTP[y]
        if p >= 0 and p in nodes:
            rel["ctor"][p].append(y)
        p = PJP[y]
        if p >= 0 and p in nodes:
            rel["proj"][p].append(y)
        p = EQP[y]
        if p >= 0 and p in nodes:
            rel["eq"][p].append(y)
        if INSTb[y]:
            for x in tref(y):
                if x in nodes:
                    rel["inst"][x].append(y)
        if THMb[y]:
            for x in tref(y):
                if x in nodes:
                    rel["prem"][x].append(y)
    res = {}
    for vname, classes in VARIANTS.items():
        col = {x: (int(C0[x]) if x in shown else -1) for x in nodes}
        for _ in range(KWL):
            table, new = {}, {}
            for x in nodes:
                if x in shown:
                    sl = tuple(col[s] if s >= 0 else -2 for s in slots[x])
                    if CAPb[x]:
                        sl = tuple(sorted(sl))
                else:
                    sl = None
                sig = (col[x], sl) + tuple(tuple(sorted(col[y] for y in rel[k].get(x, ()))) for k in classes)
                new[x] = table.setdefault(sig, len(table))
            col = new
        cnt = Counter(col.values())
        res[vname] = {x: cnt[col[x]] == 1 for x in shown}
        fc = FULLL[vname]
        fcnt = Counter(fc[x] for x in nodes)
        res[vname + "_full"] = {x: fcnt[fc[x]] == 1 for x in shown}
    return res, len(nodes)

# ---- the run ------------------------------------------------------------------------------------------
NP = len(POLICIES)
ex = [T for T in sample if Wmap.get(T) is not None]
n = len(ex)
MET = np.zeros((NP, n, 8), dtype=np.int64)
fam_print = np.array([PV[T] >= 0 for T in ex], dtype=bool)
LEAK_X, LEAK = [], {p: [] for p in POLICIES}   # per BASE row: (example, const, gold, role, len_t, len_h, in_read, popularity)
D1 = np.zeros((n, 3), dtype=np.int64)          # |D1| by type_refs, |D1| by the target's view, plain-order end
FILLN = np.zeros((2, n), dtype=np.int64)
id_rng = random.Random(SEED + 1)
ID_SET = set(id_rng.sample(range(n), min(ID_N, n)))
CTRL_SET = set(id_rng.sample(range(n), min(CTRL_N, n)))
ID_ACC = {p: Counter() for p in ("P0", "P1", "P2", "P3", "P4c8", "P4c4", "P5@32", "P6@32", "P5+32", "P6+32")}
ctrl_checked = ctrl_mismatch = 0
dstats = Counter()
TIMER = Counter()
for i, T in enumerate(ex):
    W = Wmap[T]
    D = distractors(T, W)
    B = sorted(set(W) | set(D))
    dstats["W"] += len(W); dstats["D"] += len(D)
    t_ = time.time()
    pols = policies(T, B)
    TIMER["policies"] += time.time() - t_
    # the rule
    bset = set(B)
    tr_list = [y for y in tref(T) if y not in bset and y != T]
    D1[i, 0] = sum(1 for y in tr_list if not IP[y])
    vr = PVREFS[T] if PV[T] >= 0 else tref(T)
    D1[i, 1] = sum(1 for y in set(vr) if y not in bset and y != T and not IP[y])
    last = max((j for j, y in enumerate(tr_list) if not IP[y]), default=-1)
    D1[i, 2] = last + 1
    p3 = pols["P3"]
    FILLN[0, i] = len(pols["P5+32"]) - len(p3); FILLN[1, i] = len(pols["P6+32"]) - len(p3)
    # per-row facts the policies cannot see (label) or that every policy shows (length, role)
    Wset = set(W); tr = set(tref(T))
    for x in B:
        LEAK_X.append((i, x, x in Wset, role[x], tt(x), ht(x), x in tr, GOLDN[x] - (x in Wset)))
    memo_m = {}
    t_ = time.time()
    for pi, p in enumerate(POLICIES):
        ctx = pols[p]
        key = (tuple(ctx), EXPOSE[p])
        got = memo_m.get(key)
        if got is None:
            got = memo_m[key] = measure(T, B, ctx, EXPOSE[p])
        MET[pi, i] = got[0]
        LEAK[p].extend(got[1])
    TIMER["measure"] += time.time() - t_
    t_ = time.time()
    if i in ID_SET:
        for p in ID_ACC:
            res, nn = wl_example(T, B, pols[p])
            pop = list(B) + list(pols[p])
            acc = ID_ACC[p]
            acc["examples"] += 1; acc["rows"] += len(pop); acc["W"] += len(W); acc["nodes"] += nn
            for v in VARIANTS:
                acc[v] += sum(res[v][x] for x in pop)
                acc[v + "_full_example"] += sum(res[v + "_full"][x] for x in pop)
                acc[v + "_full_global"] += sum(bool(GUNIQ[v][x]) for x in pop)
                acc[v + "_W"] += sum(res[v][x] for x in W)
                acc[v + "_W_full_example"] += sum(res[v + "_full"][x] for x in W)
    for v in W:
        dstats["W_role_" + ROLES[role[v]]] += 1
    for v in D:
        dstats["D_role_" + ROLES[role[v]]] += 1
    TIMER["identity"] += time.time() - t_
    t_ = time.time()
    if i in CTRL_SET:                                  # negative control: shuffled BASE, permuted labels
        crng = random.Random(f"ctrl:{T}")
        shuffled = list(B); crng.shuffle(shuffled)
        _labels = dict(zip(shuffled, crng.sample([True] * len(W) + [False] * len(D), len(B))))
        again = policies(T, shuffled)
        for p in POLICIES:
            ctrl_checked += 1
            ctrl_mismatch += digest(again[p]) != digest(pols[p])
    TIMER["control"] += time.time() - t_
    if (i + 1) % 500 == 0:
        dag.reopen()
        if (i + 1) % 2000 == 0:
            log("examples", i + 1, "of", n)
log("examples done", n, {k: round(v, 1) for k, v in TIMER.items()})

# ---- leak AUCs ----------------------------------------------------------------------------------------
def rank_avg(x):
    """1-based ranks, ties averaged"""
    x = np.asarray(x, dtype=float)
    order = np.argsort(x, kind="mergesort")
    xs = x[order]
    new = np.r_[True, xs[1:] != xs[:-1]]
    grp = np.cumsum(new) - 1
    st = np.flatnonzero(new)
    sz = np.diff(np.r_[st, len(xs)])
    r = np.empty(len(x))
    r[order] = (st + (sz + 1) / 2.0)[grp]
    return r
def roc_auc_score(lab, score):
    lab = np.asarray(lab, dtype=bool)
    npos = int(lab.sum()); nneg = len(lab) - npos
    r = rank_avg(score)
    return (r[lab].sum() - npos * (npos + 1) / 2) / (npos * nneg)
def logit_fit(X, y_, l2=1e-2, iters=30):
    """ridge logistic regression by Newton steps, on standardised features"""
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
LX = np.array(LEAK_X, dtype=np.int64)
ex_id, y = LX[:, 0], LX[:, 2].astype(bool)
role_x, len_t, len_h, in_read, popu = LX[:, 3], LX[:, 4], LX[:, 5], LX[:, 6], LX[:, 7]
def auc(score, lab=None):
    lab = y if lab is None else lab
    return round(float(roc_auc_score(lab, score)), 4)
def role_score(lab):
    rate = {r: lab[role_x == r].mean() for r in np.unique(role_x)}
    return np.array([rate[r] for r in role_x])
half = (ex_id % 2).astype(bool)
def crossfit(Xf, lab):
    s_ = np.zeros(len(lab))
    for trm in (half, ~half):
        s_[~trm] = logit_score(logit_fit(Xf[trm], lab[trm].astype(float)), Xf[~trm])
    return s_
starts = np.flatnonzero(np.r_[True, ex_id[1:] != ex_id[:-1]])
ends = np.r_[starts[1:], len(ex_id)]
def within(score, lab):
    vals = []
    for a, b in zip(starts, ends):
        l = lab[a:b]
        npos = int(l.sum()); nneg = len(l) - npos
        if npos and nneg:
            r = rank_avg(score[a:b])
            vals.append((r[l].sum() - npos * (npos + 1) / 2) / (npos * nneg))
    return round(float(np.mean(vals)), 4)
perm = y.copy()
prng = np.random.default_rng(SEED)
for a, b in zip(starts, ends):
    perm[a:b] = prng.permutation(perm[a:b])
onehot = (role_x[:, None] == np.arange(len(ROLES))[None, :]).astype(float)
base_X = np.column_stack([np.log1p(len_t), np.log1p(len_h), onehot])
leak = {"n_base_rows": int(len(y)), "n_gold": int(y.sum()),
        "diagnostics_not_exposed": {"in_target_read_set": auc(in_read), "gold_popularity": auc(popu),
                                    "in_target_read_set_share_gold": round(float(in_read[y].mean()), 4),
                                    "in_target_read_set_share_distractor": round(float(in_read[~y].mean()), 4)},
        "always_exposed": {"len_term": auc(len_t), "len_hybrid": auc(len_h), "role": auc(role_score(y)),
                           "combined_len_role": auc(crossfit(base_X, y))},
        "policies": {}}
for p in POLICIES:
    pr = np.array(LEAK[p], dtype=np.int64)
    nrel, eqs = pr[:, 0], pr[:, 1]
    X = np.column_stack([np.log1p(nrel), eqs, base_X])
    sc = crossfit(X, y)
    scp = crossfit(X, perm)
    leak["policies"][p] = {"n_rel": auc(nrel), "eqs_shown": auc(eqs), "combined": auc(sc),
                           "combined_within_example": within(sc, y), "n_rel_within_example": within(nrel.astype(float), y),
                           "combined_permuted_labels": auc(scp, perm),
                           "combined_permuted_labels_within_example": within(scp, perm),
                           "n_rel_median_gold": float(np.median(nrel[y])), "n_rel_median_distractor": float(np.median(nrel[~y]))}
log("leak AUCs done")

# ---- summary ------------------------------------------------------------------------------------------
def q(xs, p_):
    xs = np.sort(np.asarray(xs)); return int(xs[min(len(xs) - 1, int(p_ * len(xs)))])
def quant(xs):
    return [q(xs, .5), q(xs, .9), q(xs, .99), int(np.max(xs))]
def share(m):
    return round(float(np.mean(m)), 4)
pol_out = {}
for pi, p in enumerate(POLICIES):
    M = MET[pi]
    d = {"context_rows": quant(M[:, 0]), "total_rows": quant(M[:, 1]),
         "term_tokens": quant(M[:, 2]), "hybrid_tokens": quant(M[:, 3]),
         "share_total_rows_gt": {"32": share(M[:, 1] > 32), "64": share(M[:, 1] > 64)},
         "share_term_tokens_gt": {"1024": share(M[:, 2] > 1024), "2048": share(M[:, 2] > 2048)},
         "share_hybrid_tokens_gt": {"1024": share(M[:, 3] > 1024), "2048": share(M[:, 3] > 2048)},
         "ooc_term_distinct": quant(M[:, 4]), "ooc_term_pairs": quant(M[:, 5]),
         "ooc_hybrid_distinct": quant(M[:, 6]), "ooc_hybrid_pairs": quant(M[:, 7]),
         "share_ooc_term_zero": share(M[:, 4] == 0), "share_ooc_hybrid_zero": share(M[:, 6] == 0),
         "by_family": {fam: {"total_rows": quant(M[m, 1]), "hybrid_tokens": quant(M[m, 3]),
                             "share_total_rows_gt_64": share(M[m, 1] > 64)}
                       for fam, m in (("print", fam_print), ("term", ~fam_print)) if m.any()},
         "leak": leak["policies"][p]}
    if p in ID_ACC:
        a = ID_ACC[p]
        d["identity"] = {"examples": a["examples"], "mean_nodes": round(a["nodes"] / max(1, a["examples"]), 1)}
        for v in VARIANTS:
            d["identity"][v] = {"rows_unique_restricted": round(a[v] / max(1, a["rows"]), 4),
                                "rows_unique_full_graph_in_example": round(a[v + "_full_example"] / max(1, a["rows"]), 4),
                                "rows_unique_full_graph_global": round(a[v + "_full_global"] / max(1, a["rows"]), 4),
                                "W_unique_restricted": round(a[v + "_W"] / max(1, a["W"]), 4),
                                "W_unique_full_graph_in_example": round(a[v + "_W_full_example"] / max(1, a["W"]), 4)}
    pol_out[p] = d
rule = {"budgets": list(RULE_BUDGETS), "families": {"print": int(fam_print.sum()), "term": int((~fam_print).sum())}}
for j, what in enumerate(("D1_type_refs_D1_first", "D1_view_refs_D1_first", "D1_type_refs_plain_order")):
    r_ = {}
    for fam, m in (("print", fam_print), ("term", ~fam_print)):
        r_[fam] = {str(K): share(D1[m, j] <= K) for K in RULE_BUDGETS}
        r_[fam + "_D1_size"] = quant(D1[m, j]) if m.any() else None
    ans = next((K for K in (16, 32, 48) if r_["print"][str(K)] >= 0.95 and r_["term"][str(K)] >= 0.85), None)
    r_["answer_c_max"] = ans
    rule[what] = r_
summary = {"database": "258bae4d (v5d-mathlibonly release)", "sample": len(sample), "examples": n,
           "unaligned_rows_all": n_unaligned, "trial": TRIAL, "seed": SEED, "wl_rounds": KWL,
           "identity_subsample": len(ID_SET), "control_subsample": len(CTRL_SET),
           "stage_seconds": {k: round(v, 1) for k, v in TIMER.items()},
           "universe_G": len(G), "served_rows_with_W": sum(1 for v in Wmap.values() if v is not None),
           "module_filter_check": {"rows": filter_checked, "mismatches": filter_mismatch},
           "distractors": {"W_total": dstats["W"], "D_total": dstats["D"], "fallbacks": dict(fallbacks),
                           "role_mix_W": {k[7:]: v for k, v in dstats.items() if k.startswith("W_role_")},
                           "role_mix_D": {k[7:]: v for k, v in dstats.items() if k.startswith("D_role_")},
                           "empty_W_examples": int(sum(1 for T in ex if not Wmap[T]))},
           "fill_rows": {"P5+32_I_rel2": quant(FILLN[0]), "P6+32_P_rel2": quant(FILLN[1]),
                         "share_P3_under_budget": {str(K): share(MET[POLICIES.index("P3"), :, 0] < K) for K in BUDGETS}},
           "negative_control": {"examples": len(CTRL_SET), "policy_contexts_checked": ctrl_checked,
                                "byte_mismatches": ctrl_mismatch},
           "leak": {k: v for k, v in leak.items() if k != "policies"},
           "policies": pol_out, "rule": rule}
json.dump(summary, open(f"{OUT}/{TAG}.json", "w"), indent=1, ensure_ascii=False)

P_ = print
P_(f"\nE3 cutoff policies: {n} examples (of {len(sample)} sampled; seed {SEED}); universe G = {len(G)} gold constants; "
   f"quantiles [median, p90, p99, max]")
P_("distractors:", summary["distractors"])
P_("module-record filter check:", summary["module_filter_check"], "| negative control:", summary["negative_control"])
P_("fill rows:", summary["fill_rows"])
P_(f"\n{'policy':<7} {'ctx rows':>20} {'total rows':>20} {'term tokens':>26} {'hybrid tokens':>26}  rows>32 >64 | term>1k >2k | hyb>1k >2k")
for p, d in pol_out.items():
    P_(f"{p:<7} {str(d['context_rows']):>20} {str(d['total_rows']):>20} {str(d['term_tokens']):>26} {str(d['hybrid_tokens']):>26}  "
       f"{d['share_total_rows_gt']['32']:.3f} {d['share_total_rows_gt']['64']:.3f} | "
       f"{d['share_term_tokens_gt']['1024']:.3f} {d['share_term_tokens_gt']['2048']:.3f} | "
       f"{d['share_hybrid_tokens_gt']['1024']:.3f} {d['share_hybrid_tokens_gt']['2048']:.3f}")
P_(f"\n{'policy':<7} {'OOC term distinct':>22} {'OOC term pairs':>22} {'OOC hybrid distinct':>22} {'OOC hybrid pairs':>22}  zero(term, hyb)")
for p, d in pol_out.items():
    P_(f"{p:<7} {str(d['ooc_term_distinct']):>22} {str(d['ooc_term_pairs']):>22} {str(d['ooc_hybrid_distinct']):>22} "
       f"{str(d['ooc_hybrid_pairs']):>22}  {d['share_ooc_term_zero']:.3f} {d['share_ooc_hybrid_zero']:.3f}")
P_("\nidentity (subsample; share unique among the example's nodes): restricted WL | full-graph colours in example | full-graph global | W restricted | W full in example")
for p, d in pol_out.items():
    if "identity" in d:
        i_ = d["identity"]
        P_(f"{p:<7} nodes {i_['mean_nodes']:>7}  " + "  ".join(
            f"{v}: {i_[v]['rows_unique_restricted']:.3f} | {i_[v]['rows_unique_full_graph_in_example']:.3f} | "
            f"{i_[v]['rows_unique_full_graph_global']:.3f} | W {i_[v]['W_unique_restricted']:.3f} | {i_[v]['W_unique_full_graph_in_example']:.3f}"
            for v in VARIANTS))
P_("\nleak (AUC gold vs distractor):", summary["leak"])
P_(f"{'policy':<7} n_rel  eqs  combined  within(comb)  within(n_rel)  permuted(pooled, within)  n_rel median gold/distr")
for p, d in pol_out.items():
    l_ = d["leak"]
    P_(f"{p:<7} {l_['n_rel']:.3f} {l_['eqs_shown']:.3f} {l_['combined']:.3f}     {l_['combined_within_example']:.3f}         "
       f"{l_['n_rel_within_example']:.3f}        {l_['combined_permuted_labels']:.3f} {l_['combined_permuted_labels_within_example']:.3f}    "
       f"{l_['n_rel_median_gold']}/{l_['n_rel_median_distractor']}")
P_("\nrule (share of examples keeping every D1 row at c_max):")
for k, v in rule.items():
    P_(f"  {k}: {v}")
log("done")
