"""verify_lanes_B T1: decode EVERY row's target and proof with mydec (no scmd.tok code), align onto
the build's reference texts (target_text := scmd.data.premise._from_source, the definition the claim
names; proof_source from my own records index), and check every pointer consumes a written form of
deps[j] with identifier boundaries.

Writes t1_summary.json and t1_ptrs.npz (row, stream[0 tgt/1 proof], j, cs, ce, cls).
"""
import json, sys, pickle, time, os
import numpy as np
import multiprocessing as mp
from collections import Counter

sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
sys.path.insert(0, os.path.dirname(__file__))
import mydec

SH = "/data/scmd/shards/corpus_v5c"
OUT = os.path.dirname(os.path.abspath(__file__))
DEPS = "/data/scmd/data/v5c/deps_ilean_v5c.jsonl"
CLS = {"exact": 0, "suffix": 1, "at_exact": 2, "at_suffix": 3}


def arr(name):
    a = np.fromfile(f"{SH}/{name}.u16", dtype=np.uint16)
    o = np.fromfile(f"{SH}/{name}.off", dtype=np.int64)
    return a, o


def is_id(c):
    return c.isalnum() or c in "_'!?" or ("₀" <= c <= "ₜ") or c in "ᵢᵣᵤᵥᵦᵧᵨᵩᵪ"


PIECES = None


def init():
    global PIECES
    PIECES = mydec.load_pieces("ms16k")


def work(chunk):
    from scmd.data.premise import _from_source
    c = Counter()
    spans = []
    fails = []
    for (row, tids, pids, name, stmt, proof, deps) in chunk:
        for stream, ids, ref in ((0, tids, None), (1, pids, proof)):
            if stream == 0:
                ref = _from_source(name, stmt)
            text, nsp, nunk = mydec.decode_ids(ids, PIECES)
            c[f"special_{stream}"] += nsp
            c[f"unk_{stream}"] += nunk
            els = mydec.split_ptr(text)
            ok, res = mydec.align(els, ref, deps)
            if not ok:
                c[f"fail_{stream}"] += 1
                if len(fails) < 30:
                    fails.append({"row": row, "stream": stream, "why": list(res), "name": name,
                                  "ref": ref[:300], "dec": text[:300]})
                continue
            c[f"ok_{stream}"] += 1
            for (j, cs, ce, cls) in res:
                c[f"ptr_{stream}_{cls}"] += 1
                before = ref[cs - 1] if cs > 0 else " "
                after = ref[ce] if ce < len(ref) else " "
                root = cs >= 7 and ref[cs - 7:cs] == "_root_."
                if root:
                    c[f"ptr_{stream}_after_root"] += 1
                if is_id(before) or (before == "." and not root) or is_id(after):
                    c[f"ptr_{stream}_boundary_bad"] += 1
                    if len(fails) < 60:
                        fails.append({"row": row, "stream": stream, "boundary": ref[max(0, cs - 20):ce + 20],
                                      "dep": deps[j]})
                spans.append((row, stream, j, cs, ce, CLS[cls]))
    return c, np.array(spans, dtype=np.int32).reshape(-1, 6), fails


def main():
    t0 = time.time()
    nw = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    stride = int(sys.argv[2]) if len(sys.argv) > 2 else 1  # 1 = every row
    blocks = pickle.load(open(f"{OUT}/idx_blocks.pkl", "rb"))
    pa, po = arr("prov")
    n = len(po) - 1
    ords = (pa[0::2].astype(np.int64) << 16) | pa[1::2].astype(np.int64)
    assert len(ords) == n
    decls = open(f"{SH}/decls.txt", encoding="utf-8").read().split("\n")[:n]
    rows = list(range(0, n, stride))
    need = {}
    bad_name = 0
    for r in rows:
        b = blocks[int(ords[r])]
        if b[1] != decls[r]:
            bad_name += 1
        need[(b[0], b[1])] = None
    print("rows", len(rows), "decls.txt name mismatches vs my ordinal join:", bad_name, flush=True)
    deps = {}
    with open(DEPS, encoding="utf-8") as fh:
        for line in fh:
            rec = json.loads(line)
            mod = rec.get("module") or ""
            for d in rec.get("decls") or ():
                k = (d.get("module") or mod, d["full_name"])
                if k in need:
                    deps[k] = tuple(d.get("deps") or ())
    print("deps loaded", len(deps), "of", len(need), round(time.time() - t0, 1), flush=True)
    ta, to = arr("target")
    pra, pro = arr("proof")

    def chunks(size=4000):
        for a in range(0, len(rows), size):
            ch = []
            for r in rows[a:a + size]:
                b = blocks[int(ords[r])]
                ch.append((r, ta[to[r]:to[r + 1]].copy(), pra[pro[r]:pro[r + 1]].copy(),
                           b[1], b[4], b[5], deps[(b[0], b[1])]))
            yield ch

    tot = Counter()
    allsp = []
    fails = []
    with mp.get_context("fork").Pool(nw, initializer=init) as pool:
        for c, sp, fl in pool.imap(work, chunks()):
            tot.update(c)
            allsp.append(sp)
            fails.extend(fl[:10])
    print(dict(tot), round(time.time() - t0, 1), flush=True)
    a = np.concatenate(allsp)
    np.savez_compressed(f"{OUT}/t1_ptrs.npz", ptrs=a)
    json.dump({"counts": dict(tot), "rows": len(rows), "stride": stride, "bad_name": bad_name,
               "fails": fails[:80]}, open(f"{OUT}/t1_summary.json", "w"), indent=1, ensure_ascii=False)
    print("done", round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
