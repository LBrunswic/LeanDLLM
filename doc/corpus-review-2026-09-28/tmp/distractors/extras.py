"""The one-off measurements quoted in lanes/distractors.md that were first computed inline, as one
re-runnable script. Needs universe.pkl (universe.py) and assembled.json (assemble_offline.py 400 2000)."""
import json, pickle, re, sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path.cwd()))
from scmd.data.assemble import choose_k
from scmd.common.schemas import K_CHOICES
S = Path('/data/scmd/scratch/v5c-review/tmp/distractors')
U = pickle.load(open(S / 'universe.pkl', 'rb'))
rests, bank_rests, module_of = U['rests'], U['bank_rests'], U['module_of']
A = json.load(open(S / 'assembled.json'))
z = np.load('/data/scmd/shards/corpus_v5c/atlas.npz'); role = z['role'].astype(int); g = z['n_premises'].astype(int)
out = {}
# 1. the zero-parameter HYP-form regex over the universe
HYP = re.compile(r'^ : (?:∀ |[({\[⦃][^)}\]⦄]*[)}\]⦄] → )|Type u_\d|Sort u_\d|nat_lit|\binst : |\bself : ')
out['hypform'] = {'tpr_on_bank': round(sum(bool(HYP.search(v)) for v in bank_rests.values()) / len(bank_rests), 4),
                  'fpr_on_drawable': round(sum(bool(HYP.search(v)) for v in rests.values()) / len(rests), 5)}
# 2. foreign-P2M share per tier, and rows carrying one
c = defaultdict(Counter); per = defaultdict(list)
for r in A['rows']:
    key = f"{'uniform' if r['how'] == 'uniform' else r['role']}@{r['prog']}"
    nf = nd = 0
    for s in r['slots']:
        if s['gold']:
            continue
        nd += 1; f = s['lib'] == 'p2m' and not s['same_mod']; nf += f
        c[key][s['tier']] += 1; c[key][s['tier'] + '|f'] += f
    if nd:
        per[key].append(nf > 0)
out['foreign_p2m'] = {k: {**{t: round(v[t + '|f'] / v[t], 4) for t in ('random', 'sibling') if v[t]},
                          'rows_with_one': round(float(np.mean(per[k])), 4)} for k, v in sorted(c.items())}
# 3. latent LP=80 asymmetry (uniform rows, progress 0)
cc = Counter()
for r in A['rows']:
    if r['how'] != 'uniform' or r['prog'] != 0.0:
        continue
    for s in r['slots']:
        n, L = s['nlen'], s['rest_len']
        hl = min(n + L, 80) if s['gold'] else min(n + min(L, 72), 80)
        k = 'gold' if s['gold'] else 'dis'
        cc[k] += 1; cc[k + '|80'] += hl == 80
out['lp80'] = {'gold_at_80': round(cc['gold|80'] / cc['gold'], 4), 'dis_at_80': round(cc['dis|80'] / cc['dis'], 4),
               'P_gold_given_80': round(cc['gold|80'] / (cc['gold|80'] + cc['dis|80']), 4)}
# 4. exact per-row distractor counts at seed 0 / epoch 0
drawn = np.array([choose_k(0, 0, i) for i in range(len(g))]); k = drawn.copy()
for ch in K_CHOICES:
    k = np.where((k < g) & (g <= ch), np.maximum(k, ch), k)
ok = g <= 64; d = (k - g)[ok]
out['distractors_exact'] = {'mean': round(float(d.mean()), 3), 'p10_p50_p90': [int(x) for x in np.percentile(d, [10, 50, 90])],
                            'zero': int((d == 0).sum()), 'lt_gold': round(float((d < g[ok]).mean()), 4)}
# 5. sibling pool source, want vs ceiling, pointers on gold, failures
src = Counter(); w = defaultdict(Counter); ce = defaultdict(Counter); ptr = Counter()
for r in A['rows']:
    for s in r['slots']:
        if s['tier'] == 'sibling' and r['how'] == 'uniform' and r['prog'] == 1.0:
            src[s['sib']] += 1
        if s['t']: ptr['t_gold' if s['gold'] else 't_DIS'] += 1
        if s['p']: ptr['p_gold' if s['gold'] else 'p_DIS'] += 1
    if r['how'] == 'uniform':
        for t, v in r['want'].items(): w[r['prog']][t] += v
        for t, v in r['ceil'].items(): ce[r['prog']][t] += v
out['sibling_source_uniform_end'] = {kk: round(v / sum(src.values()), 3) for kk, v in src.items()}
out['want_vs_ceiling'] = {str(p): {t: [round(w[p][t] / sum(w[p].values()), 4), round(ce[p][t] / sum(w[p].values()), 4)]
                                   for t in w[p]} for p in w}
out['pointer_incidences'] = dict(ptr)
out['fails_are_all_gt64'] = A['fails']
json.dump(out, open(S / 'extras.json', 'w'), indent=1)
print(json.dumps(out, indent=1))
