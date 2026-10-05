"""Price slot-memory policies on REAL loads of the encode-stage view (arm `none`, train split, seeded sample).

For each sampled example: plan() -> its slots (gold + distractors + SYM-total@64 context), K bucket;
each slot's stream length (handle + own view [+ companions]) in fitted ids; then per policy the
encoder token count, sum of per-slot len^2 (encoder attention), and memory keys. [m] counts.
"""
import sys, json, random, numpy as np
sys.path.insert(0, "/home/maxbrain/LeanDLLM-v5e-train")
from scmd.data.view.shard2 import Shard2
from scmd.data.view.assemble2 import V5eAssembler, Arm
from scmd.train.v5e import view_spec
VIEW = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 4000
sh = Shard2(VIEW); spec = view_spec(sh.manifest); T = sh.manifest['tokenizer']
from scmd.train.v5e import train_universe
train = list(train_universe(VIEW, sh, ("file", "novel_premises"))[0])
asm = V5eAssembler(sh, Arm("none", ()), vocab_size=int(T['vocab_size']), self_id=int(T['self_id']), pool_rows=train,
                   H=spec.index_pool, k_max=spec.k_max, buckets=spec.k_buckets, c_max=spec.c_max,
                   draw=spec.draw, strict=False, cutoff=spec.cutoff)
own, full = {}, {}
def lens(c):
    if c not in own:
        segs = sh.segments(c); full[c] = len(sh.u("view", c)); own[c] = segs[0][1]  # handle..end of own view
    return own[c], full[c]
rng = random.Random(0); sample = rng.sample(train, min(N, len(train)))
recs = []
for i in sample:
    p = asm.plan(i, seed=0, epoch=0)
    L = [lens(c) for c in p.slots]
    recs.append(dict(K=p.k, n=len(p.slots), gold=p.n_gold, ctx=p.n_context,
                     own=[a for a, _ in L], full=[b for _, b in L],
                     lt=len(sh.ex("target", i)), ly=len(sh.ex("proof", i)), fam=int(sh.family[i])))
json.dump(dict(view=VIEW, view_id=sh.manifest.get("view", {}).get("view_id"), n=len(recs), k_buckets=list(spec.k_buckets), recs=recs),
          open(sys.argv[3] if len(sys.argv) > 3 else "geom_view.json", "w"))
print("sampled", len(recs), "of train", len(train))
