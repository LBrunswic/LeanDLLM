"""Real batches of a v5e view (the 4A stand-in view, then build 5's two) against the v5e model's
collate contract, per D7 arm (the lists in config/views/cores/).

A seeded 2,048 of the `file` split's train rows, assembled (epoch 5, seed 0), bucketed by K, and
collated at the pilot geometry (Lt 256, Ly 384, Lp 80) in batches of 32 with `check_v5e_batch` on.
Usage (node1, from the repo root): python batch_contract.py <view dir> > batch_contract.json
"""
import json, random, sys, collections
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scmd.data.view.shard2 import Shard2
from scmd.data.view.assemble2 import V5eAssembler, Arm, collate_v5e
from scmd.data.view import core as C
from scmd.data.view import splits2 as S
view = sys.argv[1]
s = Shard2(view); tok = s.tokenizer()
doc = json.load(open(f"{view}/splits.json")); train = S.train_rows(doc, s, ["file"])
by_name = {v["name"]: c for c, v in s.consts.items()}; uid = {c: v["uid"] for c, v in s.consts.items()}
sample = random.Random(1).sample(train, 2048)
out = {"view_id": s.manifest["view"]["view_id"], "rows": len(sample), "geometry": {"lt": 256, "ly": 384, "lp": 80},
       "batch": 32, "epoch": 5, "seed": 0, "arms": {}}
for arm in ("none", "lean_core", "top100"):
    ids, _ = C.load_arm(arm).resolve(by_name, uid)
    a = V5eAssembler(s, Arm(arm, tuple(ids)), vocab_size=s.manifest["tokenizer"]["vocab_size"],
                     self_id=tok.self_id, pool_rows=train)
    trunc = collections.Counter(); n = 0; by_k = collections.defaultdict(list); slots = 0; cut_slots = 0
    for i in sample:
        x = a.assemble(i, seed=0, epoch=5); by_k[x.k].append(x); slots += len(x.slot_consts)
    for k, xs in by_k.items():
        for j in range(0, len(xs), 32):
            b = collate_v5e(xs[j:j + 32], lt=256, ly=384, lp=80, k=k, layout=a.layout)   # raises on a breach
            trunc.update(b["truncated"]); n += 1
            cut_slots += int(b["premise_cut"].sum()) if "premise_cut" in b else 0
    out["arms"][arm] = {"batches_checked": n, "k_buckets": {str(k): len(v) for k, v in sorted(by_k.items())},
                        "slots": slots, "truncated": dict(trunc), "premise_cut_marked": cut_slots,
                        "v_out": a.layout.v_out,
                        "index_base": a.layout.index_base, "overflow_id": a.layout.overflow_id}
print(json.dumps(out, indent=1))
