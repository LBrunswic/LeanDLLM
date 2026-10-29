"""K census for corpus_v5c under the SHIPPED assembly rule (scmd/data/assemble.py:200-212).
K ~ U{8,16,32,64} (schemas.K_CHOICES), raised to the smallest choice >= |gold|, DistractorError if |gold| > 64.
Reads only atlas.npz (n_premises == |deps|, the gold slot count). Exact expectation over the 4 draws."""
import json, numpy as np, sys
sh = '/data/scmd/shards/corpus_v5c'
a = json.load(open(f'{sh}/atlas.json')); z = np.load(f'{sh}/atlas.npz')
assert a['corpus_id'].startswith('d8edcd7502f2560e')
role = z['role'].astype(int); g = z['n_premises'].astype(int)
names = {1:'solution',2:'solution_helper',3:'theorem_shim',4:'definition_support',5:'library'}
KC = (8,16,32,64)
out = {}
def census(mask, label):
    gg = g[mask]; n = len(gg)
    d = {'rows': n, 'gold_mean': round(float(gg.mean()),3), 'gold_p50': int(np.median(gg)),
         'gold_p90': int(np.percentile(gg,90)), 'gold_p99': int(np.percentile(gg,99)), 'gold_max': int(gg.max()),
         'zero_gold': int((gg==0).sum()),
         'gt8': int((gg>8).sum()), 'gt16': int((gg>16).sum()), 'gt32': int((gg>32).sum()), 'gt64_refused': int((gg>64).sum())}
    ok = gg <= 64
    # expected K and distractors over the uniform draw, for assemblable rows
    Ks = []
    for kd in KC:
        k = np.where(gg[ok] <= kd, kd, 0)
        for c in KC:
            k = np.where((k==0) & (gg[ok] <= c), c, k)
        Ks.append(k)
    K = np.stack(Ks)  # 4 x n_ok
    dis = K - gg[ok][None,:]
    d['E_K'] = round(float(K.mean()),3)
    d['E_distractors'] = round(float(dis.mean()),3)
    d['E_gold_share_of_K'] = round(float((gg[ok][None,:]/K).mean()),4)
    d['P_K_raised'] = round(float((K != np.array(KC)[:,None]).mean()),4)
    # share of draws where distractors < gold
    d['P_distractors_lt_gold'] = round(float((dis < gg[ok][None,:]).mean()),4)
    d['P_zero_distractors'] = round(float((dis==0).mean()),4)
    # hypothetical rules at k_max 208 [d]
    kfix = 208 - gg
    d['hyp_K208_fixed_E_distractors'] = round(float(kfix.mean()),3)
    return d
out['ALL'] = census(np.ones_like(g,bool), 'ALL')
for r,nm in names.items():
    out[nm] = census(role==r, nm)
json.dump(out, open('/data/scmd/scratch/v5c-review/tmp/distractors/k_census.json','w'), indent=1)
for k,v in out.items(): print(k, v)
