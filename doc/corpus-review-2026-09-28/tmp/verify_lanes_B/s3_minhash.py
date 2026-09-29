"""verify_lanes_B S3: the near-dup rows with and without the declaration's own name, by MinHash-LSH.

Statements: the build's rule re-implemented from my own index -- the FIRST candidate block per emitted
name in records order (skipping a block whose name another LIBRARY's emitted block owns: mathlib_wins),
rendered by target_text (= _from_source). Basis A = that text (what cli.py:2505 passes); basis B = the
same text minus its leading `name `. Shingles: the build's own scmd.data.splits.shingles.
Search: exact-equality index (J >= 0.9 with min(|a|,|b|) < 9 forces a == b), plus MinHash (128 hashes,
32 bands x 4 rows) candidates for sets >= 9, filtered on estimated J >= 0.7, verified by exact Jaccard.
Per split: test names with a train-side (same split) twin at J >= 0.9.
"""
import sys, os, json, pickle, time
import numpy as np
from collections import defaultdict

sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
OUT = os.path.dirname(os.path.abspath(__file__))
SH = "/data/scmd/shards/corpus_v5c"
K, BANDS, ROWS = 128, 32, 4
M64 = np.uint64(0xFFFFFFFFFFFFFFFF)


def main():
    from scmd.data.premise import _from_source
    from scmd.data.splits import shingles, jaccard
    t0 = time.time()
    blocks = pickle.load(open(f"{OUT}/idx_blocks.pkl", "rb"))
    pa = np.fromfile(f"{SH}/prov.u16", dtype=np.uint16)
    ords = (pa[0::2].astype(np.int64) << 16) | pa[1::2].astype(np.int64)
    emitted_ord = set(ords.tolist())
    lib_of_emitted_name = defaultdict(set)
    for o in ords.tolist():
        b = blocks[o]
        lib_of_emitted_name[b[1]].add(b[3])
    stmt = {}
    for o in sorted(blocks):
        b = blocks[o]
        if not b[6] or b[1] not in lib_of_emitted_name or b[1] in stmt:
            continue
        if o not in emitted_ord and b[3] not in lib_of_emitted_name[b[1]]:
            continue      # a cross-library loser: the build's keep_files skips it
        stmt[b[1]] = _from_source(b[1], b[4])
    names = sorted(stmt)
    print("statements", len(names), round(time.time() - t0, 1), flush=True)
    sp = json.load(open(f"{SH}/splits.json"))["assignment"]
    res = {}
    for basis in ("A", "B"):
        sets = []
        for n in names:
            s = stmt[n]
            if basis == "B" and s.startswith(n):
                s = s[len(n):].lstrip()
            sets.append(np.unique(np.fromiter((hash(x) & 0xFFFFFFFFFFFFFFFF for x in shingles(s)),
                                              dtype=np.uint64)))
        print(basis, "shingled", round(time.time() - t0, 1), flush=True)

        def jac(a, b):
            if len(a) == 0 and len(b) == 0:
                return 1.0
            inter = len(np.intersect1d(a, b, assume_unique=True))
            return inter / (len(a) + len(b) - inter)
        # exact-equality index
        eq = defaultdict(list)
        for i, st in enumerate(sets):
            eq[st.tobytes()].append(i)
        # minhash for |s| >= 9
        big = [i for i, st in enumerate(sets) if len(st) >= 9]
        lens = np.array([len(sets[i]) for i in big], dtype=np.int64)
        flat = np.concatenate([sets[i] for i in big])
        starts = np.concatenate([[0], np.cumsum(lens)[:-1]])
        rng = np.random.default_rng(12345)
        xs = rng.integers(0, 2 ** 63, size=K, dtype=np.uint64) * np.uint64(2) + np.uint64(1)
        cs = rng.integers(0, 2 ** 63, size=K, dtype=np.uint64)
        sig = np.empty((len(big), K), dtype=np.uint64)
        with np.errstate(over="ignore"):
            for k in range(K):
                h = (flat ^ cs[k]) * xs[k]
                h ^= (h >> np.uint64(29))
                sig[:, k] = np.minimum.reduceat(h, starts)
        pos = {i: r for r, i in enumerate(big)}
        bandkeys = np.empty((len(big), BANDS), dtype=np.uint64)
        with np.errstate(over="ignore"):
            for bnd in range(BANDS):
                blk = sig[:, bnd * ROWS:(bnd + 1) * ROWS]
                kk = np.zeros(len(big), dtype=np.uint64)
                for c in range(ROWS):
                    kk = (kk * np.uint64(0x9E3779B97F4A7C15)) ^ blk[:, c]
                bandkeys[:, bnd] = kk
        buckets = [defaultdict(list) for _ in range(BANDS)]
        for r in range(len(big)):
            for bnd in range(BANDS):
                buckets[bnd][int(bandkeys[r, bnd])].append(r)
        print(basis, "minhash built", len(big), round(time.time() - t0, 1), flush=True)
        out = {}
        for split in ("file", "temporal", "novel_premises"):
            train = np.zeros(len(names), dtype=bool)
            test_idx = []
            for i, n in enumerate(names):
                a = sp.get(n)
                if a is None:
                    continue
                if a[split] == "train":
                    train[i] = True
                else:
                    test_idx.append(i)
            flagged = []
            n_cand_checks = 0
            for i in test_idx:
                st = sets[i]
                hit = any(train[j] for j in eq[st.tobytes()] if j != i)
                if not hit and len(st) >= 9:
                    r = pos[i]
                    cand = set()
                    for bnd in range(BANDS):
                        cand.update(buckets[bnd][int(bandkeys[r, bnd])])
                    cand.discard(r)
                    cl = np.fromiter((c for c in cand if train[big[c]]), dtype=np.int64)
                    if len(cl):
                        est = (sig[cl] == sig[r]).mean(axis=1)
                        for c in cl[est >= 0.7]:
                            n_cand_checks += 1
                            if jac(st, sets[big[c]]) >= 0.9:
                                hit = True
                                break
                if hit:
                    flagged.append(names[i])
            out[split] = {"n_test": len(test_idx), "n_near_dup": len(flagged),
                          "frac": round(len(flagged) / max(1, len(test_idx)), 6), "checks": n_cand_checks}
            res.setdefault(basis, {})[split] = out[split]
            with open(f"{OUT}/s3_flagged_{basis}_{split}.txt", "w") as fh:
                fh.write("\n".join(flagged))
            print(basis, split, out[split], round(time.time() - t0, 1), flush=True)
        # ceiling census: statements whose name-prefixed shingle count m < 19 (J=(m-1)/(m+1) < 0.9)
        if basis == "A":
            res["A_sets_below_19"] = sum(1 for st in sets if len(st) < 19)
        del sig, bandkeys, buckets, flat
    json.dump(res, open(f"{OUT}/s3_minhash.json", "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
