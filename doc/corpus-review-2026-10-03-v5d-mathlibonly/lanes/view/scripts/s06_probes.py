"""s06_probes: [S43d]'s surface probes on the dev view (brief item 4). The view's audit did not run them
(`cli.py cmd_build` never calls `scmd.data.view.probes`, and the shard has no surface_probes.json).

The pre-registered measurement (`config/gates.toml` [S43d].surface_probe_auc_max = 0.55): assembled
instances from the TRAINING path (`ScmdDataset` over the shard and its universe sidecar), curriculum
endpoint epoch 99 of 100, seed 0, the first 20,000 rows, default K draw U{8,16,32,64}; per probe the
AUC of gold vs distractor slots and max(AUC, 1-AUC). This script runs exactly `probes.main`'s setup
and `surface_probes`'s per-slot values (its loop is reproduced so extra probes ride the same pass;
the four official values are checked equal to `probes.surface_probes` on the first 300 rows).

Extra probes (report-only, not pre-registered), keyed by the slot's REAL constant (`Assembled.names`):
- `role`: the constant's v2 role (gold vs distractor composition, and the AUC of `role == premise`);
- `in_slot_names`: denoting references inside the slot's signature, which this dev view writes as
  TEXT (ms16k has no `⟨c⟩`), from out/replay_slots.jsonl;
- `cut_at_lp`: the slot text hit the Lp cut (full signature longer than Lp - NAME_LP tokens);
- `occurrence_freq`: how many view rows hold the constant as gold (log), a popularity tell.
Writes out/surface_probes.json.
"""
from __future__ import annotations

import collections
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, "/home/maxbrain/LeanDLLM-v5d-view")
import numpy as np  # noqa: E402
from scmd.data.dataset import EpochSpec, ScmdDataset  # noqa: E402
from scmd.data.distractors import PremisePools  # noqa: E402
from scmd.data.names import NamePool  # noqa: E402
from scmd.data.shard import ShardReader  # noqa: E402
from scmd.data.view import universe as U  # noqa: E402
from scmd.data.view.build import ANON  # noqa: E402
from scmd.data.view.probes import BANK_REGEX, auc, surface_probes  # noqa: E402
from scmd.tok.pure import PureTokenizer  # noqa: E402

T0 = time.time()
LANE = Path("/data/scmd/scratch/v5d/ml-review/lanes/view")
SH = LANE / "shard"
OUT = LANE / "out"
N_ROWS = 20000


def log(*a):
    print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)


tok = PureTokenizer.from_artifact("ms16k")
r = ShardReader(SH)
view = (r.manifest.extra or {}).get("view") or {}
uni = U.load(SH, expect_database_id=view.get("database_id"))
pools = PremisePools.build(uni.module_of, drawable=uni.drawable, namespace_of=uni.namespace_of)
names = NamePool.build(tok, size=65536, seed=0, taken=uni.taken or set(uni.name_of.values()))
ds = ScmdDataset(r, pools=pools, slot_tokens=uni.rests, deps_by_decl={}, names=names,
                 hard_by_decl={}, spec=EpochSpec(0, 99, 100), k_choices=None)
anon_id = tok.token_to_id(ANON)
log("dataset", len(ds), "anon id", anon_id)

# official values on a small prefix, through the official function
check = surface_probes(ds, tok, anon_id=anon_id, n_rows=300)

slots = {}
for line in open(OUT / "replay_slots.jsonl", encoding="utf-8"):
    o = json.loads(line)
    if "full" in o:
        slots[str(o["c"])] = o
go = r._o["gold"]
gu = np.asarray(r._a["gold"], dtype=np.int64)
freq = collections.Counter()
for i in range(len(r)):
    g = gu[go[i]:go[i + 1]]
    freq.update(str(x) for x in ((g[0::2] << 16) | g[1::2]).tolist())
LPB = 80 - 8
P = ("bank_regex", "rest_begins_colon", "slot_len", "n_reference_tokens",
     "role_is_premise", "in_slot_names", "cut_at_lp", "log_occurrence_freq")
vals = {p: {True: [], False: []} for p in P}
roles = {True: collections.Counter(), False: collections.Counter()}
tiers = collections.Counter()
name_ix = {nm: k for k, nm in enumerate(ds.names.names)}
n = min(len(ds), N_ROWS)
n_slots = 0
for i in range(n):
    a = ds[i]
    for j, toks in enumerate(a.premises):
        gold = a.tiers[j] == "gold"
        tiers[a.tiers[j]] += 1
        name_len = len(ds.names.tokens[name_ix[a.slot_names[j]]]) if a.slot_names[j] else 0
        rest = list(toks)[name_len:]
        text = tok.decode_codec([int(t) for t in rest])
        vals["bank_regex"][gold].append(float(bool(BANK_REGEX.search(text))))
        vals["rest_begins_colon"][gold].append(float(text.startswith(" : ")))
        vals["slot_len"][gold].append(float(len(toks)))
        vals["n_reference_tokens"][gold].append(float(sum(1 for t in rest if anon_id is not None and int(t) == anon_id)))
        c = a.names[j]
        rl = uni.role_of.get(c, "?")
        roles[gold][rl] += 1
        s = slots.get(c, {})
        vals["role_is_premise"][gold].append(float(rl == "premise"))
        vals["in_slot_names"][gold].append(float(s.get("n_den_written", 0)))
        vals["cut_at_lp"][gold].append(float(s.get("full", 0) > LPB))
        vals["log_occurrence_freq"][gold].append(math.log1p(freq.get(c, 0)))
        n_slots += 1
    if (i + 1) % 5000 == 0:
        log("rows", i + 1)
out = {"n_rows": n, "n_slots": n_slots, "epoch": 99, "seed": 0, "k_choices": "default U{8,16,32,64}",
       "tiers": dict(tiers), "view_id": view.get("view_id"), "probes": {}}
for p in P:
    x = auc(vals[p][True], vals[p][False])
    out["probes"][p] = {"auc": round(x, 6), "separation": round(max(x, 1 - x), 6),
                        "mean_gold": round(float(np.mean(vals[p][True])), 4),
                        "mean_distractor": round(float(np.mean(vals[p][False])), 4),
                        "n_gold": len(vals[p][True]), "n_distractor": len(vals[p][False]),
                        "preregistered": p in ("bank_regex", "rest_begins_colon", "slot_len", "n_reference_tokens")}
out["max_separation_preregistered"] = max(out["probes"][p]["separation"] for p in P if out["probes"][p]["preregistered"])
out["role_mix"] = {("gold" if g else "distractor"): {k: round(v / sum(c.values()), 4) for k, v in c.most_common()}
                   for g, c in roles.items()}
# equivalence with the official function on the first 300 rows
mine300 = {}
cnt = 0
v300 = {p: {True: [], False: []} for p in ("bank_regex", "rest_begins_colon", "slot_len", "n_reference_tokens")}
for i in range(min(300, len(ds))):
    a = ds[i]
    for j, toks in enumerate(a.premises):
        gold = a.tiers[j] == "gold"
        name_len = len(ds.names.tokens[name_ix[a.slot_names[j]]]) if a.slot_names[j] else 0
        rest = list(toks)[name_len:]
        text = tok.decode_codec([int(t) for t in rest])
        v300["bank_regex"][gold].append(float(bool(BANK_REGEX.search(text))))
        v300["rest_begins_colon"][gold].append(float(text.startswith(" : ")))
        v300["slot_len"][gold].append(float(len(toks)))
        v300["n_reference_tokens"][gold].append(0.0 if anon_id is None else float(sum(1 for t in rest if int(t) == anon_id)))
out["official_function_first300"] = check["probes"]
out["equal_to_official_first300"] = all(round(auc(v300[p][True], v300[p][False]), 6) == check["probes"][p]["auc"]
                                        for p in v300)
(OUT / "surface_probes.json").write_text(json.dumps(out, indent=1) + "\n")
log("done", json.dumps({p: out["probes"][p]["separation"] for p in P}), out["equal_to_official_first300"])
