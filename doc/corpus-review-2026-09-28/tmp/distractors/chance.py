"""The CHANCE baseline of the selection problem, exact over the shipped K rule, corpus_v5c vs corpus_v2.
For v5c the proof's residual problem is: pick the |P\\T| proof-only gold slots among the K-|T| slots the
target does not already point at. For v2 (no target pointers) it is |gold| among K.
K ~ U{8,16,32,64} raised to the smallest choice >= |gold| (scmd/data/assemble.py:200-212); |gold|>64 refused."""
import json, numpy as np
KC = np.array([8, 16, 32, 64])
def kgrid(g):
    K = np.tile(KC[:, None], (1, len(g)))
    for c in KC[::-1]:
        pass
    out = np.empty_like(K)
    for a, kd in enumerate(KC):
        k = np.full(len(g), kd)
        need = g > k
        for c in KC:
            k = np.where(need & (g <= c), c, k); need = g > k
        out[a] = k
    return out
res = {}
# v5c
R = np.load('/data/scmd/scratch/v5c-review/tmp/distractors/target_reveal_rows.npz')
z = np.load('/data/scmd/shards/corpus_v5c/atlas.npz'); role = z['role'].astype(int); g = z['n_premises'].astype(np.int64)
T, P, B = R['T'].astype(np.int64), R['P'].astype(np.int64), R['B'].astype(np.int64)
ok = g <= 64
K = kgrid(g[ok])
cand = K - T[ok][None, :]
pos = np.tile((P - B)[ok][None, :], (4, 1))
names = {0: 'ALL', 1: 'solution', 2: 'solution_helper', 3: 'theorem_shim', 4: 'definition_support', 5: 'library'}
for r, nm in names.items():
    m = np.ones(ok.sum(), bool) if r == 0 else role[ok] == r
    has = (pos > 0) & m[None, :]
    res['v5c_' + nm] = {
        'E_gold_share_of_K': round(float((g[ok][None, :] / K)[:, m].mean()), 4),
        'E_positive_rate_among_untargeted_slots': round(float((pos / np.maximum(cand, 1))[has].mean()), 4),
        'E_untargeted_candidates': round(float(cand[:, m].mean()), 2),
        'E_proof_only_positives': round(float(pos[:, m].mean()), 2)}
# v2 baseline
off = np.fromfile('/data/scmd/shards/corpus_v2/premise_len.off', dtype=np.int64)
g2 = np.diff(off)
man2 = json.load(open('/data/scmd/shards/corpus_v2/manifest.json'))
K2 = kgrid(g2[g2 <= 64])
has2 = g2[g2 <= 64] > 0
res['v2_ALL'] = {'corpus_id': man2['corpus_id'][:16], 'rows': int(len(g2)), 'gold_mean': round(float(g2.mean()), 3),
                 'E_gold_share_of_K': round(float((g2[g2 <= 64][None, :] / K2).mean()), 4),
                 'E_positive_rate_rows_with_gold': round(float((g2[g2 <= 64][None, :] / K2)[:, has2].mean()), 4),
                 'zero_gold_frac': round(float((g2 == 0).mean()), 4)}
json.dump(res, open('/data/scmd/scratch/v5c-review/tmp/distractors/chance.json', 'w'), indent=1)
print(json.dumps(res, indent=1))
