"""Keyword-leak by slot class, and slot-position uniformity (chi-square per K) over the assembled rows."""
import json, pickle, re
from collections import Counter, defaultdict
import numpy as np
A = json.load(open('/data/scmd/scratch/v5c-review/tmp/distractors/assembled.json'))
U = pickle.load(open('/data/scmd/scratch/v5c-review/tmp/distractors/universe.pkl', 'rb'))
rests, bank_rests = U['rests'], U['bank_rests']
KW = re.compile(r'^\s*(?:(?:private|protected|scoped|local|nonrec|noncomputable|partial|unsafe)\s+)*'
                r'(?:theorem|lemma|def|abbrev|instance|structure|class|inductive|opaque|axiom|irreducible_def)\b')
c = Counter()
for r in A['rows']:
    if r['how'] != 'uniform':
        continue
    for s in r['slots']:
        k = ('gold_target' if s['t'] else 'gold_proof_only' if s['p'] else 'gold_unpointed') if s['gold'] else 'dis_' + s['tier']
        txt = rests.get(s['name']) or bank_rests.get(s['name']) or ''
        kw = bool(KW.match(txt))
        c[k] += 1; c[k + '|kw'] += kw
        c['all|kw'] += kw; c['gold|kw'] += kw and s['gold']
out = {'kw_leak_rate': {k: round(c[k + '|kw'] / c[k], 4) for k in ('gold_target', 'gold_proof_only', 'dis_random', 'dis_sibling')},
       'P_gold_given_kw_leak': round(c['gold|kw'] / max(1, c['all|kw']), 4)}
# slot uniformity: gold positions per K, one progress point (the permutation does not depend on progress)
hist = defaultdict(lambda: None)
for r in A['rows']:
    if r['prog'] != 0.0:
        continue
    k = r['k']
    if hist[k] is None:
        hist[k] = np.zeros(k, int)
    for s_idx, s in enumerate(r['slots']):
        if s['gold']:
            hist[k][s_idx] += 1
chi = {}
for k, h in sorted(hist.items()):
    n = h.sum(); e = n / k
    chi[k] = {'gold_slots': int(n), 'chi2': round(float(((h - e) ** 2 / e).sum()), 2), 'df': k - 1}
out['gold_slot_chi2_by_K'] = chi
# target-pointed slot positions too (the remap must keep them uniform)
json.dump(out, open('/data/scmd/scratch/v5c-review/tmp/distractors/analysis3.json', 'w'), indent=1)
print(json.dumps(out, indent=1))
