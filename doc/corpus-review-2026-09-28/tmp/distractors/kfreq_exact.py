"""Exact `k_freq_maxdev` / `k_drawn_maxdev` for corpus_v5c at run_seed 0, epoch 0, example_id = shard row
(what ShardSource/ScmdDataset pass), with the repo's own `choose_k`; |gold| from atlas n_premises. The [S8b]
row, never re-inherited by [S21]/[S43c]."""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path.cwd()))
from scmd.data.assemble import choose_k
from scmd.common.schemas import K_CHOICES
z = np.load('/data/scmd/shards/corpus_v5c/atlas.npz'); g = z['n_premises'].astype(int)
drawn = np.array([choose_k(0, 0, i) for i in range(len(g))])
k = drawn.copy()
for c in K_CHOICES:
    k = np.where((k < g) & (g <= c), np.maximum(k, c), k)
refused = g > max(K_CHOICES)
ok = ~refused
kf = {c: round(float((k[ok] == c).mean()), 6) for c in K_CHOICES}
kd = {c: round(float((drawn == c).mean()), 6) for c in K_CHOICES}
res = {'rows': int(len(g)), 'refused_gt_64': int(refused.sum()),
       'k_freq': kf, 'k_freq_maxdev': round(max(abs(v - 0.25) for v in kf.values()), 6),
       'k_drawn_freq': kd, 'k_drawn_maxdev': round(max(abs(v - 0.25) for v in kd.values()), 6),
       'n_k_raised': int(((k != drawn) & ok).sum()),
       'closed_form_P(K=8)=P(|gold|<=8)/4': round(float((g <= 8).mean()) / 4, 6),
       'gate_S8b_k_freq_maxdev_max': 0.0041, 'v2_measured': 0.012705}
json.dump(res, open('/data/scmd/scratch/v5c-review/tmp/distractors/kfreq_exact.json', 'w'), indent=1)
print(json.dumps(res, indent=1))
