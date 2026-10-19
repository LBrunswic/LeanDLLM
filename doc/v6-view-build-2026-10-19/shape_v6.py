"""The v6 view's shape at a candidate geometry: slot, target and proof lengths in the view's ids
against Lt / Lp / Ly, the K bucket mix and index overflow per arm, assembled under `core_shown` for
the v6 `ambient500` arm (`doc/v5e-view-build-2026-10-04/b5-encode/shape.py` adapted: the split list
is the view's own, the arms are named on the command line with their cores directory, and a shown
arm is assembled with `core_shown=True`).

A seeded 2,048 of the rows train-side in EVERY split, assembled (epoch 5, seed 0) with the spec's H,
k_max, buckets, c_max, draw and cutoff, bucketed by K, collated at the spec's geometry in batches of 32;
`index_overflow_share_by_H` is read off each load's distinct-constant count.
Usage (node1, repo root):
  python doc/v6-view-build-2026-10-19/shape_v6.py <view> <spec> <cores dir> <arm[,arm…]> [n_rows] > shape.json
"""
import collections, json, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import numpy as np
from scmd.data.view.shard2 import Shard2
from scmd.data.view.assemble2 import V5eAssembler, Arm, collate_v5e
from scmd.data.view.spec2 import ViewSpec2
from scmd.data.view.build2 import vocab_size
from scmd.data.view import core as C, splits2 as S
from scmd.data.view.audit2 import SHOWN_ARMS
from scmd.data.view.index import power_of_two_rule


def q(xs):
    a = np.sort(np.asarray(xs))
    if not len(a):
        return None
    return {"n": int(len(a)), "q50": int(a[len(a) // 2]), "q90": int(a[int(.9 * len(a))]),
            "q99": int(a[min(len(a) - 1, int(.99 * len(a)))]), "max": int(a[-1])}


view, spec_path, cores_dir, arms_arg = sys.argv[1:5]
n_rows = int(sys.argv[5]) if len(sys.argv) > 5 else 2048
spec = ViewSpec2.load(spec_path)
s = Shard2(view); tok = s.tokenizer(); V = vocab_size(tok)
doc = json.load(open(f"{view}/splits.json"))
splits = list(S.splits_of(doc))
train = S.train_rows(doc, s, splits)
out = {"view_id": s.manifest["view"]["view_id"], "tokenizer_id": s.manifest["tokenizer"]["tokenizer_id"],
       "stage": s.manifest.get("stage"), "V": V, "splits": splits,
       "geometry": {"lt": spec.lt, "ly": spec.ly, "lp": spec.lp, "H": spec.index_pool, "k_max": spec.k_max},
       "n_examples": len(s), "train_in_every_split": len(train), "n_rows_sampled": min(n_rows, len(train))}
tl = np.diff(s._ex["target"][1]); pl = np.diff(s._ex["proof"][1]); ul = s.u_len()
fam = s.family; uf = s.u_family
own = np.asarray([s.segments(c)[0][1] for c in s.u_ids.tolist()])
def cov(a, cuts):
    a = np.asarray(a)
    return {str(c): round(float((a > c).mean()), 6) for c in cuts}
out["lengths"] = {
    "target": {**q(tl), "over_lt": round(float((tl > spec.lt).mean()), 6), "print": q(tl[fam == 0]), "term": q(tl[fam == 1]),
               "share_over": cov(tl, [256, 384, 512, 768, 1024, 1536, 2048])},
    "proof": {**q(pl), "over_ly": round(float((pl > spec.ly).mean()), 6), "share_over": cov(pl, [128, 192, 256, 384, 512, 768, 1024])},
    "universe_slot_with_companions": {**q(ul), "over_lp": round(float((ul > spec.lp).mean()), 6),
                                      "print": q(ul[uf == 0]), "term": q(ul[uf == 1]), "share_over": cov(ul, [80, 128, 192, 256, 384, 512])},
    "universe_slot_own_view_with_handle": {**q(own), "over_lp": round(float((own > spec.lp).mean()), 6),
                                           "share_over": cov(own, [80, 128, 192, 256, 384, 512])},
}
by_name = {v["name"]: c for c, v in s.consts.items()}; uid = {c: v["uid"] for c, v in s.consts.items()}
sample = random.Random(1).sample(train, min(n_rows, len(train)))
out["arms"] = {}
for arm in [a for a in arms_arg.split(",") if a]:
    ids, missing = C.load_arm(arm, cores_dir).resolve(by_name, uid)
    shown = arm in SHOWN_ARMS
    a = V5eAssembler.from_spec(s, Arm(arm, tuple(ids)), spec, vocab_size=V, self_id=tok.self_id, pool_rows=train,
                               strict=False, core_shown=shown)
    by_k = collections.defaultdict(list); trunc = collections.Counter(); n = 0
    slot_len, cut_slots, ovf, nconst, nslots, ngold = [], 0, 0, [], [], []
    for i in sample:
        x = a.assemble(i, seed=0, epoch=5)
        by_k[x.k].append(x); ovf += x.diag.get("overflow", 0) > 0
        slot_len += [len(p) for p in x.premises]
        nslots.append(len(x.slot_consts))
        # distinct constants an index token could be asked for: every hole of the target and the slots
        cs = set(int(h) for h in s.ex("target_holes", i).tolist())
        for c in x.slot_consts:
            cs.update(int(h) for h in s.u("view_holes", c).tolist())
        cs -= set(a.core)
        nconst.append(len(cs))
    for k, xs in by_k.items():
        for j in range(0, len(xs), 32):
            b = collate_v5e(xs[j:j + 32], lt=spec.lt, ly=spec.ly, lp=spec.lp, k=k, layout=a.layout)
            trunc.update(b["truncated"]); n += 1
            cut_slots += int(b["premise_cut"].sum())
    sl = np.asarray(slot_len); nc = np.asarray(nconst)
    shares = {h: round(float((nc > h).mean()), 6) for h in (256, 384, 400, 512, 1024, 2048)}
    out["arms"][arm] = {"core_shown": shown, "n_core": a.layout.n_core, "n_unresolved_core": len(missing),
                        "batches_checked": n, "k_buckets": {str(k): len(v) for k, v in sorted(by_k.items())},
                        "examples_with_index_overflow": ovf, "slots": int(len(sl)),
                        "slots_per_example": q(nslots),
                        "assembled_slot_len": {**q(sl), "over_lp": round(float((sl > spec.lp).mean()), 6),
                                               "share_over": cov(sl, [80, 128, 192, 256, 384, 512])},
                        "distinct_non_core_constants_per_load": q(nc),
                        "index_overflow_share_by_H": shares,
                        "H_rule": power_of_two_rule({h: v for h, v in shares.items() if h & (h - 1) == 0}),
                        "truncated": dict(trunc), "premise_cut_marked": cut_slots,
                        "v_out": a.layout.v_out, "index_base": a.layout.index_base, "overflow_id": a.layout.overflow_id}
print(json.dumps(out, indent=1))
