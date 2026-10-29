"""s06b: the same surface probes (s06 / probes.surface_probes per-slot values) on 20,000 rows drawn
(a) seeded uniformly at random (seed 20261003) and (b) evenly strided over the view, instead of the
pre-registered FIRST 20,000 rows, which in this view are a name-ordered slice (ADE… to CategoryTheory.unmop_comp,
44% CategoryTheory). Writes out/surface_probes_resampled.json."""
import json, random, sys
from pathlib import Path
sys.path.insert(0, "/home/maxbrain/LeanDLLM-v5d-view")
from scmd.data.dataset import EpochSpec, ScmdDataset
from scmd.data.distractors import PremisePools
from scmd.data.names import NamePool
from scmd.data.shard import ShardReader
from scmd.data.view import universe as U
from scmd.data.view.build import ANON
from scmd.data.view.probes import BANK_REGEX, auc
from scmd.tok.pure import PureTokenizer
L = Path("/data/scmd/scratch/v5d/ml-review/lanes/view"); SH = L / "shard"
tok = PureTokenizer.from_artifact("ms16k"); r = ShardReader(SH)
uni = U.load(SH, expect_database_id=r.manifest.extra["view"]["database_id"])
pools = PremisePools.build(uni.module_of, drawable=uni.drawable, namespace_of=uni.namespace_of)
names = NamePool.build(tok, size=65536, seed=0, taken=uni.taken)
ds = ScmdDataset(r, pools=pools, slot_tokens=uni.rests, deps_by_decl={}, names=names, hard_by_decl={},
                 spec=EpochSpec(0, 99, 100), k_choices=None)
anon = tok.token_to_id(ANON); name_ix = {nm: k for k, nm in enumerate(ds.names.names)}
N = len(ds); out = {}
for label, idx in (("random_seed20261003", sorted(random.Random(20261003).sample(range(N), 20000))),
                   ("strided", [int(k * N / 20000) for k in range(20000)])):
    v = {p: {True: [], False: []} for p in ("bank_regex", "rest_begins_colon", "slot_len", "n_reference_tokens", "role_is_premise")}
    for i in idx:
        a = ds[i]
        for j, toks in enumerate(a.premises):
            g = a.tiers[j] == "gold"
            nl = len(ds.names.tokens[name_ix[a.slot_names[j]]]) if a.slot_names[j] else 0
            text = tok.decode_codec([int(t) for t in list(toks)[nl:]])
            v["bank_regex"][g].append(float(bool(BANK_REGEX.search(text))))
            v["rest_begins_colon"][g].append(float(text.startswith(" : ")))
            v["slot_len"][g].append(float(len(toks)))
            v["n_reference_tokens"][g].append(0.0 if anon is None else float(sum(1 for t in list(toks)[nl:] if int(t) == anon)))
            v["role_is_premise"][g].append(float(uni.role_of.get(a.names[j]) == "premise"))
    out[label] = {p: {"auc": round(auc(x[True], x[False]), 6), "separation": round(max(auc(x[True], x[False]), 1 - auc(x[True], x[False])), 6),
                      "mean_gold": round(sum(x[True]) / len(x[True]), 4), "mean_distractor": round(sum(x[False]) / len(x[False]), 4)}
                  for p, x in v.items()}
(L / "out" / "surface_probes_resampled.json").write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps({k: {p: x["separation"] for p, x in v.items()} for k, v in out.items()}))
