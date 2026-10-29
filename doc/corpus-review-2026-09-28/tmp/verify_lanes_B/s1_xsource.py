"""verify_lanes_B S1 (last clause): cross-source statement pairs involving mathlib, J >= 0.9, my
MinHash-LSH search (same construction as s3_minhash.py), on the build's name-prefixed basis (A) and
name-free (B). Library of a name = the library of its statement's block."""
import sys, os, json, pickle, time
import numpy as np
from collections import defaultdict
sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
OUT = os.path.dirname(os.path.abspath(__file__)); SH = "/data/scmd/shards/corpus_v5c"
K, BANDS, ROWS = 128, 32, 4
def main():
    from scmd.data.premise import _from_source
    from scmd.data.splits import shingles
    blocks = pickle.load(open(f"{OUT}/idx_blocks.pkl", "rb"))
    pa = np.fromfile(f"{SH}/prov.u16", dtype=np.uint16)
    ords = (pa[0::2].astype(np.int64) << 16) | pa[1::2].astype(np.int64)
    em = set(ords.tolist()); libs = defaultdict(set)
    for o in ords.tolist(): libs[blocks[o][1]].add(blocks[o][3])
    stmt, lib = {}, {}
    for o in sorted(blocks):
        b = blocks[o]
        if not b[6] or b[1] not in libs or b[1] in stmt: continue
        if o not in em and b[3] not in libs[b[1]]: continue
        stmt[b[1]] = _from_source(b[1], b[4]); lib[b[1]] = b[3]
    names = sorted(stmt)
    out = {}
    for basis in ("A", "B"):
        sets = []
        for n in names:
            s = stmt[n]
            if basis == "B" and s.startswith(n): s = s[len(n):].lstrip()
            sets.append(np.unique(np.fromiter((hash(x) & 0xFFFFFFFFFFFFFFFF for x in shingles(s)), dtype=np.uint64)))
        def jac(a, b):
            if len(a) == 0 and len(b) == 0: return 1.0
            i = len(np.intersect1d(a, b, assume_unique=True)); return i / (len(a) + len(b) - i)
        eq = defaultdict(list)
        for i, st in enumerate(sets): eq[st.tobytes()].append(i)
        big = [i for i, st in enumerate(sets) if len(st) >= 9]
        lens = np.array([len(sets[i]) for i in big]); flat = np.concatenate([sets[i] for i in big])
        starts = np.concatenate([[0], np.cumsum(lens)[:-1]])
        rng = np.random.default_rng(12345)
        xs = rng.integers(0, 2**63, size=K, dtype=np.uint64) * np.uint64(2) + np.uint64(1)
        cs = rng.integers(0, 2**63, size=K, dtype=np.uint64)
        sig = np.empty((len(big), K), dtype=np.uint64)
        with np.errstate(over="ignore"):
            for k in range(K):
                h = (flat ^ cs[k]) * xs[k]; h ^= (h >> np.uint64(29)); sig[:, k] = np.minimum.reduceat(h, starts)
        pos = {i: r for r, i in enumerate(big)}
        bk = np.empty((len(big), BANDS), dtype=np.uint64)
        with np.errstate(over="ignore"):
            for bnd in range(BANDS):
                kk = np.zeros(len(big), dtype=np.uint64)
                for c in range(ROWS): kk = (kk * np.uint64(0x9E3779B97F4A7C15)) ^ sig[:, bnd*ROWS + c]
                bk[:, bnd] = kk
        buckets = [defaultdict(list) for _ in range(BANDS)]
        for r in range(len(big)):
            for bnd in range(BANDS): buckets[bnd][int(bk[r, bnd])].append(r)
        pairs = set()
        for i, n in enumerate(names):
            if lib[n] != "mathlib": continue
            st = sets[i]
            for j in eq[st.tobytes()]:
                if lib[names[j]] != "mathlib": pairs.add((n, names[j]))
            if len(st) >= 9:
                r = pos[i]; cand = set()
                for bnd in range(BANDS): cand.update(buckets[bnd][int(bk[r, bnd])])
                cl = np.fromiter((c for c in cand if lib[names[big[c]]] != "mathlib"), dtype=np.int64)
                if len(cl):
                    est = (sig[cl] == sig[r]).mean(axis=1)
                    for c in cl[est >= 0.7]:
                        if jac(st, sets[big[c]]) >= 0.9: pairs.add((n, names[big[c]]))
        ml = {a for a, b in pairs}
        out[basis] = {"mathlib_pairs": len(pairs), "mathlib_names_in_a_pair": len(ml),
                      "by_other_lib": dict(__import__("collections").Counter(lib[b] for a, b in pairs)),
                      "examples": sorted(pairs)[:12]}
        print(basis, json.dumps(out[basis])[:700], flush=True)
    json.dump(out, open(f"{OUT}/s1_xsource.json", "w"), indent=1)
main()
