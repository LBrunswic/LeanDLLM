"""probe: print one row's pointers against its .ilean references (verifier's own join)."""
import json, pickle, sys
import numpy as np
sys.path.insert(0, "/data/scmd/scratch/v5c-review/tmp/verify_pointers")
import vplib as L

meta = json.load(open("/data/scmd/scratch/v5c-review/tmp/verify_pointers/rows/prep_meta.json"))
bounds = meta["bounds"]


def rec_of(i):
    k = int(np.searchsorted(bounds, i, side="right") - 1)
    for r in pickle.load(open(f"/data/scmd/scratch/v5c-review/tmp/verify_pointers/rows/chunk_{k:02d}.pkl", "rb")):
        if r["row"] == i:
            return r


def show(i, ctx=40, only_unbacked=False):
    r = rec_of(i)
    ex = L.reader().example(i)
    dec = L.decode_marked(ex["proof"])
    occ, ok, why = L.align(r["proof_source"] or "", dec, r["deps"])
    pr, sr = L.refs_of(r["ord"])
    starts = {}
    for a, b, c, fp in pr:
        starts.setdefault(a, []).append((b, c, fp))
    print(f"== row {i} {r['full_name']} [{r['lib']}] deps={len(r['deps'])} ptrs={len(occ)} aligned={ok} {why}")
    for j, s, e, w in occ:
        src = r["proof_source"]
        cand = [(a, b, c, fp) for (a, b, c, fp) in pr if a <= s < b or s <= a < e]
        backed = any(c == r["deps"][j] for (a, b, c, fp) in cand)
        if only_unbacked and backed:
            continue
        ctxt = src[max(0, s - ctx):s] + "⟦" + src[s:e] + "⟧" + src[e:e + ctx]
        print(f"  slot {j:3d} {r['deps'][j]:40s} [{s},{e}) backed={backed} refs_here={cand[:2]} "
              f"patctx={L.rcases_pattern_context(src, s)!r}\n      {ctxt!r}")
    return r, occ, pr, sr


if __name__ == "__main__":
    for a in sys.argv[1:]:
        show(int(a), only_unbacked=True)
