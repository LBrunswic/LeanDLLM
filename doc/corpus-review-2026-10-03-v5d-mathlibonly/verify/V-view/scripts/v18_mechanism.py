"""VIEW-18's mechanism, on the training path the pre-registered probe uses (probes.main's setup,
re-built here): epoch 99 of 100, seed 0, default K draw.

Per slot of the first 20,000 rows (and of a random 20,000-row sample, seed 99173): its tier, its
constant, its slot length in tokens, its role, and its popularity (rows of the shard citing the
constant as gold). Then:
- the distractor tier mix at the endpoint (retrieval_hard has no supply in a view: `hard_by_decl`
  is empty, so `_redistribute` moves its share to sibling, then random);
- slot_len AUC of gold against each tier, role mix, popularity AUC;
- CONTROL: the same gold slots against distractors drawn from the GOLD OCCURRENCE distribution
  (an occurrence of another row's gold, uniformly over all gold occurrences in the shard, not in the
  row's own gold): if the mechanism is "gold is occurrence-weighted, distractors are
  constant-uniform", this control reads near 0.5."""
import collections
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, "/home/maxbrain/LeanDLLM-v5d-view")
import numpy as np  # noqa: E402
from scmd.data.dataset import EpochSpec, ScmdDataset  # noqa: E402
from scmd.data.distractors import PremisePools  # noqa: E402
from scmd.data.names import NamePool  # noqa: E402
from scmd.data.shard import ShardReader  # noqa: E402
from scmd.data.view import universe as U  # noqa: E402
from scmd.data.view.probes import auc  # noqa: E402
from scmd.tok.pure import PureTokenizer  # noqa: E402

SH = "/data/scmd/scratch/v5d/ml-review/lanes/view/shard"
O = "/data/scmd/scratch/v5d/ml-review/verify/V-view/out"
tok = PureTokenizer.from_artifact("ms16k")
r = ShardReader(SH)
view = (r.manifest.extra or {}).get("view") or {}
uni = U.load(SH, expect_database_id=view.get("database_id"))
pools = PremisePools.build(uni.module_of, drawable=uni.drawable, namespace_of=uni.namespace_of)
names = NamePool.build(tok, size=65536, seed=0, taken=uni.taken or set(uni.name_of.values()))
ds = ScmdDataset(r, pools=pools, slot_tokens=uni.rests, deps_by_decl={}, names=names, hard_by_decl={},
                 spec=EpochSpec(0, 99, 100), k_choices=None)
# popularity: rows citing each constant as gold; and the gold occurrence list (for the control)
g = np.fromfile(f"{SH}/gold.u16", dtype=np.uint16).astype(np.int64)
occ = ((g[0::2] << 16) | g[1::2])
pop = collections.Counter(occ.tolist())
occ_list = [str(x) for x in occ.tolist()]
cids = [str(x) for x in r.const_ids().tolist()]


def run(rows, label, rng):
    by_tier = collections.defaultdict(list)
    roles = {"gold": collections.Counter(), "distractor": collections.Counter()}
    popv = {True: [], False: []}
    ctrl = {True: [], False: []}
    rest_len = {k: len(v) for k, v in uni.rests.items()}
    for i in rows:
        a = ds[i]
        gold_set = set()
        for j, toks in enumerate(a.premises):
            t = a.tiers[j]
            c = a.names[j]
            by_tier[t].append(len(toks))
            isg = t == "gold"
            if isg:
                gold_set.add(c)
            roles["gold" if isg else "distractor"][uni.role_of.get(c, "?")] += 1
            popv[isg].append(math.log(pop.get(int(c), 0) + 1))
            if isg:
                ctrl[True].append(len(toks))
        # control distractors: as many as this row's real distractors, from the occurrence list
        n_d = sum(1 for t in a.tiers if t != "gold")
        got = 0
        while got < n_d:
            c = occ_list[rng.randrange(len(occ_list))]
            if c in gold_set or c == cids[i]:
                continue
            # slot = a randomised name (NamePool, <= NAME_LP tokens) + the constant's rest, cut at Lp
            nm_len = len(names.tokens[rng.randrange(len(names.tokens))])
            ctrl[False].append(min(nm_len + rest_len[c], 80))
            got += 1
    gold_len = by_tier["gold"]
    out = {"rows": len(rows), "slots": sum(len(v) for v in by_tier.values()),
           "tier_slots": {t: len(v) for t, v in by_tier.items()},
           "tier_mean_len": {t: round(sum(v) / len(v), 2) for t, v in by_tier.items() if v},
           "slot_len_auc_gold_vs": {t: round(auc(gold_len, v), 6) for t, v in by_tier.items() if t != "gold"},
           "slot_len_auc_gold_vs_all_distractors": round(auc(gold_len, [x for t, v in by_tier.items()
                                                                           if t != "gold" for x in v]), 6),
           "popularity_auc": round(auc(popv[True], popv[False]), 6),
           "control_occurrence_matched_slot_len_auc": round(auc(ctrl[True], ctrl[False]), 6),
           "role_mix": {k: {r2: round(v / sum(c.values()), 4) for r2, v in c.most_common()} for k, c in roles.items()}}
    print(label, json.dumps(out), flush=True)
    return out


doc = {"setup": "probes.main: PremisePools over uni.drawable, NamePool(size 65536, seed 0), hard_by_decl {}, "
                "EpochSpec(0, 99, 100), k_choices None"}
doc["first_20000"] = run(range(20000), "first", random.Random(5501))
rs = random.Random(99173)
doc["random_20000_seed99173"] = run(sorted(rs.sample(range(len(r)), 20000)), "random", random.Random(5502))
json.dump(doc, open(f"{O}/v18_mechanism.json", "w"), indent=1)
