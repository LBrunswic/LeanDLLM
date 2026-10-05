"""The encode-stage view's shape at the pilot geometry: slot, target and proof lengths in FITTED cst2k
tokens against Lt / Lp / Ly, the K bucket mix and index overflow per D7 arm, and real batches against
the model's collate contract (`check_v5e_batch`).

A seeded 2,048 of the `file` split's train rows, assembled (epoch 5, seed 0) with the spec's H, k_max,
buckets, c_max, draw and cutoff, bucketed by K, collated at the spec's geometry in batches of 32.
Usage (node1, repo root): python shape.py <view dir> <spec toml> > shape.json
"""
import collections, json, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import numpy as np
from scmd.data.view.shard2 import Shard2
from scmd.data.view.assemble2 import V5eAssembler, Arm, collate_v5e
from scmd.data.view.spec2 import ViewSpec2
from scmd.data.view.build2 import vocab_size
from scmd.data.view import core as C, splits2 as S


def q(xs):
    a = np.sort(np.asarray(xs))
    if not len(a):
        return None
    return {"n": int(len(a)), "q50": int(a[len(a) // 2]), "q90": int(a[int(.9 * len(a))]),
            "q99": int(a[min(len(a) - 1, int(.99 * len(a)))]), "max": int(a[-1])}


view, spec_path = sys.argv[1], sys.argv[2]
spec = ViewSpec2.load(spec_path)
s = Shard2(view); tok = s.tokenizer(); V = vocab_size(tok)
doc = json.load(open(f"{view}/splits.json"))
train = S.train_rows(doc, s, ["file"]); both = S.train_rows(doc, s, ["file", "novel_premises"])
out = {"view_id": s.manifest["view"]["view_id"], "tokenizer_id": s.manifest["tokenizer"]["tokenizer_id"],
       "V": V, "geometry": {"lt": spec.lt, "ly": spec.ly, "lp": spec.lp, "H": spec.index_pool, "k_max": spec.k_max},
       "n_examples": len(s), "train_file": len(train), "train_file_and_novel_premises": len(both)}
# ---- the shard's own lengths, in fitted tokens -------------------------------------------------------
tl = np.diff(s._ex["target"][1]); pl = np.diff(s._ex["proof"][1]); ul = s.u_len()
fam = s.family; uf = s.u_family
own = []
for c in s.u_ids.tolist():
    segs = s.segments(c)
    own.append(segs[0][1])            # the handle and the slot's own view, before any companion
own = np.asarray(own)
out["lengths"] = {
    "target": {**q(tl), "over_lt": round(float((tl > spec.lt).mean()), 6), "print": q(tl[fam == 0]), "term": q(tl[fam == 1]),
               "over_lt_print": round(float((tl[fam == 0] > spec.lt).mean()), 6),
               "over_lt_term": round(float((tl[fam == 1] > spec.lt).mean()), 6)},
    "proof": {**q(pl), "over_ly": round(float((pl > spec.ly).mean()), 6)},
    "universe_slot_with_companions": {**q(ul), "over_lp": round(float((ul > spec.lp).mean()), 6),
                                      "over_2lp": round(float((ul > 2 * spec.lp).mean()), 6),
                                      "print": q(ul[uf == 0]), "term": q(ul[uf == 1]),
                                      "over_lp_print": round(float((ul[uf == 0] > spec.lp).mean()), 6),
                                      "over_lp_term": round(float((ul[uf == 1] > spec.lp).mean()), 6)},
    "universe_slot_own_view_with_handle": {**q(own), "over_lp": round(float((own > spec.lp).mean()), 6),
                                           "over_lp_print": round(float((own[uf == 0] > spec.lp).mean()), 6),
                                           "over_lp_term": round(float((own[uf == 1] > spec.lp).mean()), 6)},
}
# ---- assembled, per arm ---------------------------------------------------------------------------------
by_name = {v["name"]: c for c, v in s.consts.items()}; uid = {c: v["uid"] for c, v in s.consts.items()}
sample = random.Random(1).sample(train, 2048)
out["arms"] = {}
for arm in ("none", "lean_core", "top100"):
    ids, _ = C.load_arm(arm).resolve(by_name, uid)
    a = V5eAssembler(s, Arm(arm, tuple(ids)), vocab_size=V, self_id=tok.self_id, pool_rows=train, H=spec.index_pool,
                     k_max=spec.k_max, buckets=spec.k_buckets, c_max=spec.c_max, draw=spec.draw, cutoff=spec.cutoff)
    by_k = collections.defaultdict(list); trunc = collections.Counter(); n = 0
    slot_len, cut_slots, ovf = [], 0, 0
    for i in sample:
        x = a.assemble(i, seed=0, epoch=5)
        by_k[x.k].append(x); ovf += x.diag.get("overflow_consts", 0) > 0
        slot_len += [len(p) for p in x.premises]
    for k, xs in by_k.items():
        for j in range(0, len(xs), 32):
            b = collate_v5e(xs[j:j + 32], lt=spec.lt, ly=spec.ly, lp=spec.lp, k=k, layout=a.layout)  # raises on a breach
            trunc.update(b["truncated"]); n += 1
            cut_slots += int(b["premise_cut"].sum())
    sl = np.asarray(slot_len)
    out["arms"][arm] = {"batches_checked": n, "k_buckets": {str(k): len(v) for k, v in sorted(by_k.items())},
                        "examples_with_index_overflow": ovf, "slots": int(len(sl)),
                        "assembled_slot_len": {**q(sl), "over_lp": round(float((sl > spec.lp).mean()), 6)},
                        "truncated": dict(trunc), "premise_cut_marked": cut_slots,
                        "v_out": a.layout.v_out, "index_base": a.layout.index_base, "overflow_id": a.layout.overflow_id,
                        "n_core": a.layout.n_core}
print(json.dumps(out, indent=1))
