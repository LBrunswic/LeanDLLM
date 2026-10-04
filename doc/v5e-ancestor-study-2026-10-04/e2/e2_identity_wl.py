"""E2 (v5e extended ancestor study, 2026-10-04): identity by RELATIONS -- colour refinement.

M3 (v5d-thesis-review-2026-10-03/m3_identity.py): without names, a constant's own type SKELETON
rarely identifies it -- 79.6% of the 3,657,410 statement references collapse. Do RELATIONS restore
identity? Colour refinement (1-WL) over all 749,141 constants of the v5d-mathlibonly release:

  c_0(x)     M3's type skeleton digest, copied: the kernel type tree (sharing expanded, capped at
             50,000 nodes), bound variables by de Bruijn index, binder info kept, binder and
             universe names erased, sorts as Prop/Type/Sort, literals kept, mdata dropped, each
             constant (and each projection's structure) by its first-occurrence index; blake2b-96.
             A CAPPED skeleton gets the colour ("capped", floor(log2 of its DAG size)), shared by
             every capped type in that bucket (M3 gave each capped constant its own colour; the M3
             convention is re-derived at k = 0 as a check).
  c_{k+1}(x) H(c_k(x), SLOTS, one tagged multiset per relation class), where
             SLOTS = the ordered tuple of c_k over the constants of x's type in skeleton order (the
             skeleton's first-occurrence slots, a projection's structure included; for a capped
             type, the multiset over its type_refs), and the relation classes are
               ctor  constructors of x (kind ctor, name parent = x; the reader's constructors())
               proj  projections of x (is_projection, name parent = x)
               inst  reverse instances: instances (is_instance) whose type_refs contain x
               eq    realised equation lemmas x.eq_<n> / x.eq_def / x.eq_unfold (names.jsonl
                     parent = x), present only where Lean realised them
               body  x's value constants minus its type's (refs - type_refs): data constants
                     (kind def, not Prop-typed) with a value, i.e. target-module constants only
               prem  reverse premises: theorems (role premise, kind thm, neither internal nor
                     reserved) whose type_refs contain x
  Variants (the plan's): V1 = SLOTS + ctor + proj + inst; V2eq = V1 + eq + prem; V2body = V1 +
  body + prem. Added as controls, to attribute the gain to relations: V0 = SLOTS only (1-WL over
  the type graph: what the TYPE cone of E1 can tell apart), Vcp = SLOTS + ctor + proj, and
  Vfwd = SLOTS + ctor + proj + eq (forward relations only, no reverse index).

HASHING. Every multiset is hashed EXACTLY, with no cap: an additive multiset hash (the sum mod 2^64
of a pseudo-random word per member colour, splitmix64), in two independent 64-bit lanes (128 bits);
SLOTS likewise with position-salted words. The plan's cap (the 256 most frequent colours) was a
cost bound only; additive hashing costs O(edges) without it, so the run instead REPORTS how many
relation multisets hold more than 256 distinct colours (where that cap would have bitten). Colour
ids per round are the ranks of the sorted 128-bit digests: they never depend on const_id (= name)
order, so no name information leaks into a colour.

POPULATION and WEIGHTING = M3: the constants read by served statements (type_refs of each `ok`
text row's constant, itself excluded), each counted once per served statement whose type mentions
it (3,657,410 references). A population constant is UNIQUE when no other population constant
shares its colour (M3's "not collapsed"); also reported, unique among all 749,141 constants.
Usage: e2_identity_wl.py [ROUNDS] [TAG] > TAG.txt; writes TAG.json (default 4, e2_identity_wl).
"""
import hashlib, json, math, re, sys, time
from array import array
from collections import Counter, defaultdict
import numpy as np

REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5e/ancestors"
ROUNDS = int(sys.argv[1]) if len(sys.argv) > 1 else 4
TAG = sys.argv[2] if len(sys.argv) > 2 else "e2_identity_wl"
CAP = 50000
EQRE = re.compile(r"eq_\d+|eq_def|eq_unfold")
t0 = time.time()
def log(*a):
    print(f"[{time.time() - t0:7.1f}s]", *a, flush=True)

# ---- names, levels, constants -----------------------------------------------------------------
parent, parts, is_str = array("q", [0]), [""], bytearray(b"\x00")
for line in open(f"{REL}/names.jsonl"):
    p, k, s = json.loads(line)[:3]
    parent.append(p); parts.append(str(s)); is_str.append(k == "s")
def full(i):
    out = []
    while i:
        out.append(parts[i]); i = parent[i]
    return ".".join(reversed(out))
LV = [json.loads(l)[0] for l in open(f"{REL}/levels.jsonl")]
def sort_kind(level_id):
    k = LV[level_id] if 0 <= level_id < len(LV) else "?"
    return "P" if k == "zero" else ("T" if k == "succ" else "S")
log("names", len(parent) - 1)

name_of, type_root = array("q"), array("q")
role = []
kind_induct = bytearray(); kind_ctor = bytearray(); kind_thm = bytearray(); kind_def = bytearray()
f_inst = bytearray(); f_proj = bytearray(); f_int = bytearray(); f_res = bytearray(); f_prop = bytearray()
toff, tflat = array("q", [0]), array("q")
boff, bflat = array("q", [0]), array("q")
for line in open(f"{REL}/constants.jsonl"):
    o = json.loads(line)
    c = o["id"]
    assert c == len(name_of)
    name_of.append(o["name"]); type_root.append(o["type"]); role.append(o.get("role") or o["kind"])
    kind_induct.append(o["kind"] == "induct"); kind_ctor.append(o["kind"] == "ctor")
    kind_thm.append(o["kind"] == "thm"); kind_def.append(o["kind"] == "def")
    f_inst.append(o["is_instance"]); f_proj.append(o["is_projection"]); f_int.append(o["is_internal"])
    f_res.append(o["is_reserved"]); f_prop.append(o["is_prop_type"])
    tflat.extend(o["type_refs"]); toff.append(len(tflat))
    if o["value"] is not None and o["kind"] == "def" and not o["is_prop_type"]:
        tr = set(o["type_refs"]); tr.add(c)
        bflat.extend(sorted(x for x in set(o["refs"]) if x not in tr))
    boff.append(len(bflat))
N = len(name_of)
const_of_name = {name_of[c]: c for c in range(N)}
TO = np.frombuffer(toff, dtype=np.int64); TF = np.frombuffer(tflat, dtype=np.int64)
log("constants", N)

def B(x):
    return np.frombuffer(x, dtype=np.uint8).astype(bool)
INST, THM = B(f_inst), ((np.array([r == "premise" for r in role]) & B(kind_thm)) & ~B(f_int) & ~B(f_res))

def csr_from_lists(d):
    cnt = np.zeros(N, dtype=np.int64)
    for x, v in d.items():
        cnt[x] = len(v)
    off = np.zeros(N + 1, dtype=np.int64); np.cumsum(cnt, out=off[1:])
    flat = np.zeros(int(off[-1]), dtype=np.int64)
    for x, v in d.items():
        flat[off[x]:off[x + 1]] = sorted(v)
    return off, flat
def reverse_csr(mask):
    lens = np.diff(TO)
    src = np.repeat(np.arange(N, dtype=np.int64), lens)
    sel = mask[src]
    dst, s = TF[sel], src[sel]
    o = np.argsort(dst, kind="stable")
    off = np.zeros(N + 1, dtype=np.int64); np.cumsum(np.bincount(dst, minlength=N), out=off[1:])
    return off, s[o]
ctor_of, proj_of, eq_of = {}, {}, {}
for c in range(N):
    n = name_of[c]
    p = const_of_name.get(parent[n])
    if p is None:
        continue
    if kind_induct[p] and kind_ctor[c]:
        ctor_of.setdefault(p, []).append(c)
    if kind_induct[p] and f_proj[c]:
        proj_of.setdefault(p, []).append(c)
    if is_str[n] and EQRE.fullmatch(parts[n]):
        eq_of.setdefault(p, []).append(c)
RELS = {"ctor": csr_from_lists(ctor_of), "proj": csr_from_lists(proj_of), "inst": reverse_csr(INST),
        "eq": csr_from_lists(eq_of), "body": (np.frombuffer(boff, dtype=np.int64), np.frombuffer(bflat, dtype=np.int64)),
        "prem": reverse_csr(THM)}
del ctor_of, proj_of, eq_of
VARIANTS = {"V0": (), "Vcp": ("ctor", "proj"), "Vfwd": ("ctor", "proj", "eq"),
            "V1": ("ctor", "proj", "inst"), "V2eq": ("ctor", "proj", "inst", "eq", "prem"),
            "V2body": ("ctor", "proj", "inst", "body", "prem")}
rel_sizes = {k: {"edges": int(len(v[1])), "constants_with_any": int((np.diff(v[0]) > 0).sum())} for k, v in RELS.items()}
log("relations", rel_sizes)

# ---- skeletons (M3), with their slots ---------------------------------------------------------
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

def skeleton(root):
    """M3's skeleton digest (None when capped) and its slots: the idx keys in first-occurrence
    order (a const node's name id, or ("struct", name id) for a projection's structure)"""
    TAGm, F = dag.TAG, dag.F
    idx, out, st, n = {}, [], [root], 0
    while st:
        v = st.pop()
        n += 1
        if n > CAP:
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

KIDF = {3: (0, 1), 4: (2, 3), 5: (2, 3), 6: (1, 2, 3), 9: (1,), 10: (2,)}
def dag_size(root):
    TAGm, F = dag.TAG, dag.F
    seen, st = set(), [root]
    while st:
        v = st.pop()
        if v in seen:
            continue
        seen.add(v)
        ks = KIDF.get(TAGm[v])
        if ks:
            st.extend([F[k][v] for k in ks])
    return len(seen)

DIG = np.zeros((N, 12), dtype=np.uint8)
CAPPED = np.zeros(N, dtype=bool)
soff, sflat = array("q", [0]), array("q")
memo = {}
for c in range(N):
    r = type_root[c]
    got = memo.get(r)
    if got is None:
        d, keys = skeleton(r)
        if d is None:
            got = (hashlib.blake2b(b"capped|%d" % int(math.log2(dag_size(r))), digest_size=12).digest(), None)
        else:
            got = (d, [const_of_name.get(k[1] if isinstance(k, tuple) else k, -1) for k in keys])
        memo[r] = got
    d, slots = got
    DIG[c] = np.frombuffer(d, dtype=np.uint8)
    if slots is None:
        CAPPED[c] = True
        sflat.extend(TF[TO[c]:TO[c + 1]].tolist())     # a capped type: its type_refs, as a multiset
    else:
        sflat.extend(slots)
    soff.append(len(sflat))
    if (c + 1) % 50000 == 0:
        memo.clear()
        dag.reopen()
        if (c + 1) % 200000 == 0:
            log("skeletons", c + 1)
del memo
SO, SF = np.frombuffer(soff, dtype=np.int64), np.frombuffer(sflat, dtype=np.int64)
log("skeletons done; capped", int(CAPPED.sum()), "slots", len(SF), "unresolved slots", int((SF < 0).sum()))

def ranks(keys):
    """canonical colour ids: ranks of the sorted digests"""
    u, inv = np.unique(keys, return_inverse=True)
    return inv.reshape(-1).astype(np.int64), len(u)
col0, n0 = ranks(np.ascontiguousarray(DIG).view(np.dtype((np.void, 12))).reshape(-1))

# ---- population (M3) --------------------------------------------------------------------------
ok = set()
for line in open(f"{REL}/text/rows.jsonl"):
    t = json.loads(line)
    if t["status"] == "ok":
        ok.add(t["c"])
weight = np.zeros(N, dtype=np.int64)
for c in ok:
    a = TF[TO[c]:TO[c + 1]]
    a = a[a != c]
    weight[a] += 1
POP = np.flatnonzero(weight)
TOT = int(weight.sum())
ROLE = np.array(role)
log("population", len(POP), "references", TOT, "capped in population", int(CAPPED[POP].sum()))

# M3 check: k = 0 with M3's capping (each capped constant its own colour)
cnt_pop0 = Counter(col0[POP].tolist())
uniq_m3 = np.array([CAPPED[c] or cnt_pop0[col0[c]] == 1 for c in POP])
m3_check = {"distinct_skeletons_population_m3_capping": len(set(col0[POP[~CAPPED[POP]]].tolist())) + int(CAPPED[POP].sum()),
            "reference_share_collapsed_m3_capping": round(1 - float(weight[POP][uniq_m3].sum()) / TOT, 4),
            "constant_share_collapsed_m3_capping": round(1 - float(uniq_m3.mean()), 4),
            "m3_published": {"distinct_type_skeletons": 26557, "occurrence_share_collapsed_type_only": 0.7964,
                             "constant_share_collapsed_type_only": 0.4489}}
log("M3 check", m3_check)

# ---- refinement --------------------------------------------------------------------------------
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
SLOT_OWNER = np.repeat(np.arange(N, dtype=np.int64), np.diff(SO))
SLOT_POS = (np.arange(len(SF), dtype=np.int64) - SO[:-1][SLOT_OWNER]).astype(np.uint64)
SLOT_POS[CAPPED[SLOT_OWNER]] = U(0)                       # a capped type's slots are a multiset
SLOT_TAG = np.where(CAPPED[SLOT_OWNER], U(1), U(0))
SLOT_N = np.diff(SO).astype(np.uint64)

def refine(col, n_col, classes):
    """one round: the 128-bit digest of (own colour, slots, tagged multisets) -> canonical ids"""
    c64 = col.astype(np.uint64)
    sc = np.where(SF >= 0, SF, 0)
    sval = np.where(SF >= 0, col[sc], n_col).astype(np.uint64)  # an unresolved slot: one fixed colour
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

def over_256(col, classes):
    """per relation class: how many constants' multisets hold > 256 distinct colours"""
    out = {}
    nc = int(col.max()) + 2
    for cls in classes:
        off, flat = RELS[cls]
        own = np.repeat(np.arange(N, dtype=np.int64), np.diff(off))
        u = np.unique(own * nc + col[flat])
        per = np.bincount(u // nc, minlength=N)
        out[cls] = {"constants_over_256": int((per > 256).sum()), "max_distinct": int(per.max()) if len(per) else 0,
                    "population_over_256": int((per[POP] > 256).sum())}
    return out

ROLES_SHOWN = ["instance", "definition", "inductive", "projection", "class", "premise", "constructor",
               "recursor", "quot", "axiom"]
POP_ROLE = ROLE[POP]
W = weight[POP]
def stats(col, k):
    cp = col[POP]
    u, inv, cnt = np.unique(cp, return_inverse=True, return_counts=True)
    uniq_pop = cnt[inv.reshape(-1)] == 1
    cnt_all = np.bincount(col)
    uniq_all = cnt_all[cp] == 1
    by_role = {}
    for r in ROLES_SHOWN:
        m = POP_ROLE == r
        if not m.any():
            continue
        by_role[r] = {"references": int(W[m].sum()), "constants": int(m.sum()),
                      "ref_share_unique": round(float(W[m & uniq_pop].sum()) / max(1, int(W[m].sum())), 4),
                      "const_share_unique": round(float(uniq_pop[m].mean()), 4)}
    return {"k": k, "classes_all": int(len(cnt_all.nonzero()[0])), "classes_population": int(len(u)),
            "ref_share_unique_population": round(float(W[uniq_pop].sum()) / TOT, 4),
            "ref_share_unique_all": round(float(W[uniq_all].sum()) / TOT, 4),
            "const_share_unique_population": round(float(uniq_pop.mean()), 4),
            "by_role": by_role}

PAIRS = [("Real", "Complex"), ("Nat", "Int"), ("ENNReal", "NNReal"), ("AddCommGroup", "CommGroup"),
         ("AddGroup", "Group"), ("AddMonoid", "Monoid"), ("AddCommMonoid", "CommMonoid"), ("Add", "Mul"),
         ("Zero", "One"), ("Neg", "Inv"), ("HAdd.hAdd", "HMul.hMul"), ("HSub.hSub", "HDiv.hDiv"),
         ("Add.add", "Mul.mul"), ("instHAdd", "instHMul"), ("AddSubgroup", "Subgroup"),
         ("AddMonoidHom", "MonoidHom"), ("NormedAddCommGroup", "NormedCommGroup"), ("LE.le", "LT.lt"),
         ("Max.max", "Min.min"), ("And", "Or"), ("True", "False"), ("Bool.true", "Bool.false"),
         ("add_comm", "mul_comm"), ("add_assoc", "mul_assoc"), ("Nat.add_comm", "Nat.mul_comm"),
         ("Finset.sum", "Finset.prod"), ("Real.sin", "Real.cos"), ("Real.exp", "Real.log"),
         ("Real.instAdd", "Real.instMul"), ("instAddNat", "instMulNat"), ("CommRing", "CommSemiring"),
         ("CommRing", "AddCommGroup"), ("Opposite", "Inhabited"), ("Ideal", "Subring"), ("Set.union", "Set.inter"),
         ("Nat.gcd", "Nat.lcm"), ("Function.Injective", "Function.Surjective"), ("Real.sqrt", "Real.exp"),
         ("List.map", "List.filter")]
by_full = {}
want = {x for p in PAIRS for x in p}
lasts = {w.rsplit(".", 1)[-1] for w in want}
for c in range(N):
    if parts[name_of[c]] in lasts:
        f = full(name_of[c])
        if f in want:
            by_full[f] = c
pairs = [(a, b) for a, b in PAIRS if a in by_full and b in by_full]
missing = [p for p in PAIRS if p not in pairs]

def largest_merged(col, top=12):
    cp = col[POP]
    groups = defaultdict(list)
    for c, x in zip(POP.tolist(), cp.tolist()):
        groups[x].append(c)
    out = []
    for x, ms in sorted(groups.items(), key=lambda kv: -int(weight[kv[1]].sum())):
        if len(ms) < 2:
            continue
        ms = sorted(ms, key=lambda c: -weight[c])
        out.append({"constants": len(ms), "references": int(weight[ms].sum()),
                    "roles": dict(Counter(role[c] for c in ms).most_common(4)),
                    "examples": [full(name_of[c]) for c in ms[:6]]})
        if len(out) == top:
            break
    return out

summary = {"database": "258bae4d (v5d-mathlibonly release)", "constants": N, "rounds": ROUNDS,
           "population": {"constants": int(len(POP)), "references": TOT,
                          "capped_in_population": int(CAPPED[POP].sum())},
           "capped_all": int(CAPPED.sum()), "skeleton_cap_nodes": CAP, "m3_check": m3_check,
           "relation_sizes": rel_sizes, "variants": {}, "pairs": {}, "pairs_missing": missing,
           "largest_merged_final": {}, "multisets_over_256_distinct_colours": {}}
k0 = stats(col0, 0)
log("k=0", {k: v for k, v in k0.items() if k != "by_role"})
for vname, classes in VARIANTS.items():
    col, ncol = col0, n0
    rounds = [k0]
    sep = {f"{a} / {b}": [bool(col[by_full[a]] != col[by_full[b]])] for a, b in pairs}
    for k in range(1, ROUNDS + 1):
        if k == ROUNDS:
            summary["multisets_over_256_distinct_colours"][vname] = over_256(col, classes)
        col, ncol = refine(col, ncol, classes)
        rounds.append(stats(col, k))
        for a, b in pairs:
            sep[f"{a} / {b}"].append(bool(col[by_full[a]] != col[by_full[b]]))
        log(vname, {kk: v for kk, v in rounds[-1].items() if kk != "by_role"})
    summary["variants"][vname] = {"classes": list(classes), "rounds": rounds}
    summary["pairs"][vname] = sep
    summary["largest_merged_final"][vname] = largest_merged(col)
json.dump(summary, open(f"{OUT}/{TAG}.json", "w"), indent=1, ensure_ascii=False)

def P_(*a):
    print(*a)
P_(f"\nE2 colour refinement over {N} constants; population {len(POP)} constants / {TOT} statement references (M3)")
P_("M3 check (k=0, M3's capping):", m3_check)
P_("capped skeletons: all", int(CAPPED.sum()), "population", int(CAPPED[POP].sum()))
P_("relation sizes:", rel_sizes)
for vname, d in summary["variants"].items():
    P_(f"\n== {vname} = slots" + "".join(f" + {c}" for c in d["classes"]))
    P_(f"  {'k':>2} {'classes all':>12} {'classes pop':>12} {'refs uniq(pop)':>15} {'refs uniq(all)':>15} {'consts uniq':>12}  refs unique by role")
    for r in d["rounds"]:
        br = "  ".join(f"{ro}={v['ref_share_unique']:.3f}" for ro, v in r["by_role"].items()
                       if ro in ("instance", "definition", "inductive", "projection", "class", "premise", "constructor"))
        P_(f"  {r['k']:>2} {r['classes_all']:>12} {r['classes_population']:>12} {r['ref_share_unique_population']:>15.4f} "
           f"{r['ref_share_unique_all']:>15.4f} {r['const_share_unique_population']:>12.4f}  {br}")
    P_("  multisets with > 256 distinct colours (input of the last round):", summary["multisets_over_256_distinct_colours"][vname])
    P_("  pairs, separated at k = 0..%d:" % ROUNDS)
    for pr, v in summary["pairs"][vname].items():
        P_(f"    {pr:<40} {''.join('S' if x else '.' for x in v)}")
    P_(f"  largest classes still merged at k={ROUNDS} (population):")
    for g in summary["largest_merged_final"][vname]:
        P_(f"    {g['constants']:>5} consts {g['references']:>8} refs {g['roles']}  {g['examples']}")
P_("pairs missing from the release:", missing)
log("done")
