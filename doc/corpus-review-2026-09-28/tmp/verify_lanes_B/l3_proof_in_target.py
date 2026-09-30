"""verify_lanes_B L3: target pointers inside the body text a statement carries.

Instrument (different from the labels lane's pass_h, which cut the FLATTENED target at a bracket-depth
`:=`/` where ` scan without comment handling and approximated each pointer as one character):
  * exact target-pointer spans from my aligner (t1_ptrs.npz), mapped back to stmt_source coordinates
    through the inverse of from_source_with_map;
  * the body boundary = first depth-0 `:=` or `where` token of stmt_source under my comment/string-aware
    lexer (leanlex.top_level_assign);
  * rows selected by the ledger's own rule `:=\s*by\s*\n` on stmt_source (GAP-M2-032), and, separately,
    every row whose statement has a depth-0 boundary at all.
"""
import sys, os, re, json, pickle, time, random
import numpy as np
import multiprocessing as mp
from collections import Counter

sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
OUT = os.path.dirname(os.path.abspath(__file__))
SH = "/data/scmd/shards/corpus_v5c"
GAP = re.compile(r":=\s*by\s*\n")


def work(args):
    rows, ptr_rows = args
    from scmd.data.premise import from_source_with_map
    import leanlex
    c = Counter()
    ex = []
    per = []
    for (row, name, stmt, lib) in rows:
        gap = bool(GAP.search(stmt))
        cut = leanlex.body_start(stmt)
        tp = ptr_rows.get(row, ())
        if not gap and cut < 0:
            continue
        _t, m = from_source_with_map(name, stmt)
        inv = {ti: si for si, ti in enumerate(m) if ti >= 0}
        n_all = len(tp)
        n_after = 0
        for (cs, ce) in tp:
            si = inv.get(cs)
            if si is None:
                c["unmapped"] += 1
                continue
            if cut >= 0 and si > cut:
                n_after += 1
        kind = ("where" if cut >= 0 and stmt.startswith("where", cut) else ":=" if cut >= 0 else "none")
        key = "gap" if gap else "nogap"
        c[f"{key}_rows"] += 1
        c[f"{key}_rows_cut_{kind}"] += 1
        c[f"{key}_target_ptrs"] += n_all
        c[f"{key}_target_ptrs_after_cut"] += n_after
        c[f"{key}_rows_with_ptr_after_cut"] += bool(n_after)
        c[f"{key}_{lib}_rows"] += 1
        c[f"{key}_{lib}_ptrs_after_cut"] += n_after
        per.append((row, int(gap), n_all, n_after, cut, len(stmt)))
        if gap and len(ex) < 200:
            ex.append((row, name, lib, kind, n_all, n_after, stmt[max(0, cut - 80):cut + 160] if cut >= 0 else stmt[-200:]))
    return c, per, ex


def main():
    t0 = time.time()
    blocks = pickle.load(open(f"{OUT}/idx_blocks.pkl", "rb"))
    pa = np.fromfile(f"{SH}/prov.u16", dtype=np.uint16)
    ords = (pa[0::2].astype(np.int64) << 16) | pa[1::2].astype(np.int64)
    n = len(ords)
    P = np.load(f"{OUT}/t1_ptrs.npz")["ptrs"]
    P = P[P[:, 1] == 0]
    P = P[np.argsort(P[:, 0], kind="stable")]
    rs = np.searchsorted(P[:, 0], np.arange(n + 1))

    def jobs(size=5000):
        for a in range(0, n, size):
            rows, pr = [], {}
            for r in range(a, min(n, a + size)):
                b = blocks[int(ords[r])]
                rows.append((r, b[1], b[4], b[3]))
                seg = P[rs[r]:rs[r + 1]]
                if len(seg):
                    pr[r] = [(int(x[3]), int(x[4])) for x in seg]
            yield rows, pr

    tot = Counter()
    per, ex = [], []
    with mp.get_context("fork").Pool(12) as pool:
        for c, p, e in pool.imap(work, jobs()):
            tot.update(c)
            per.extend(p)
            ex.extend(e)
    print(json.dumps(dict(sorted(tot.items())), indent=1))
    rng = random.Random(20260928)
    json.dump({"counts": dict(tot), "examples": rng.sample(ex, min(40, len(ex)))},
              open(f"{OUT}/l3.json", "w"), indent=1, ensure_ascii=False)
    np.save(f"{OUT}/l3_rows.npy", np.array(per, dtype=np.int64))
    print("done", round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
