"""Second-pass analysis of assembled.json: corpus-weighted (uniform sample) BASE composition, and how far
a ZERO-PARAMETER surface rule finds the gold slots the proof must select without reading them."""
import json, sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
A = json.load(open('/data/scmd/scratch/v5c-review/tmp/distractors/assembled.json'))
rows = A['rows']
def auc(pos, neg):
    pos = np.asarray(pos, float); neg = np.asarray(neg, float)
    if not len(pos) or not len(neg):
        return None
    allv = np.concatenate([pos, neg])
    vals, inv, cnt = np.unique(allv, return_inverse=True, return_counts=True)
    cum = np.cumsum(cnt) - cnt  # number strictly below
    rank = cum + (cnt + 1) / 2.0
    r = rank[inv]
    rp = r[:len(pos)].sum()
    return round(float((rp - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))), 4)
def cls(s):
    if s['gold']:
        return 'gold_target' if s['t'] else ('gold_proof_only' if s['p'] else 'gold_unpointed')
    return 'dis_' + s['tier']
out = {'corpus_id': A['corpus_id'][:16], 'n_rows': len(rows)}
for how in ('uniform', 'strat'):
    for prog in (0.0, 1.0):
        R = [r for r in rows if r['how'] == how and r['prog'] == prog]
        tiers = Counter(); nd = 0; ks = Counter(); g = 0; kk = 0; raised = 0; ndis = []
        for r in R:
            ks[r['k']] += 1; raised += r['k'] != r['k_drawn']; kk += r['k']
            ng = sum(1 for s in r['slots'] if s['gold']); g += ng; ndis.append(r['k'] - ng)
            for s in r['slots']:
                if not s['gold']:
                    tiers[s['tier']] += 1; nd += 1
        out[f'{how}@{prog}'] = {'rows': len(R), 'realised_mix': {t: round(v / nd, 4) for t, v in sorted(tiers.items())},
                                'k_freq': {k: round(v / len(R), 4) for k, v in sorted(ks.items())},
                                'k_raised_frac': round(raised / len(R), 4), 'mean_K': round(kk / len(R), 2),
                                'gold_share_of_slots': round(g / kk, 4),
                                'distractors_per_row_mean': round(float(np.mean(ndis)), 2),
                                'distractors_per_row_p10_p50_p90': [int(x) for x in np.percentile(ndis, [10, 50, 90])],
                                'rows_zero_distractors': round(float(np.mean(np.asarray(ndis) == 0)), 4)}
# ---- separability over the uniform sample, both curriculum ends ----
def sep(R, label):
    feats = defaultdict(lambda: defaultdict(list))
    c = Counter()
    for r in R:
        for s in r['slots']:
            k = cls(s)
            c[k] += 1
            c[k + '|hypform'] += s['hypform']
            c[k + '|bank'] += s['bank']
            c[k + '|at_cap'] += s['at_cap']
            c[k + '|p2m_lib'] += s['lib'] == 'p2m'
            for f in ('cont', 'rest_len'):
                feats[f][k].append(s[f])
    res = {'counts': {k: v for k, v in c.items() if '|' not in k}}
    res['hypform_rate'] = {k: round(c[k + '|hypform'] / c[k], 4) for k in res['counts']}
    res['bank_rate'] = {k: round(c[k + '|bank'] / c[k], 4) for k in res['counts']}
    res['p2m_lib_rate'] = {k: round(c[k + '|p2m_lib'] / c[k], 4) for k in res['counts']}
    res['at_cap_rate'] = {k: round(c[k + '|at_cap'] / c[k], 5) for k in res['counts']}
    hyp_all = sum(c[k + '|hypform'] for k in res['counts'])
    hyp_gold = sum(c[k + '|hypform'] for k in res['counts'] if k.startswith('gold'))
    res['P_gold_given_hypform'] = round(hyp_gold / max(1, hyp_all), 4)
    for f in ('cont', 'rest_len'):
        pos = feats[f]['gold_proof_only']
        res[f'auc_{f}'] = {'vs_random': auc(pos, feats[f]['dis_random']), 'vs_sibling': auc(pos, feats[f]['dis_sibling']),
                           'vs_all_distractors': auc(pos, feats[f]['dis_random'] + feats[f]['dis_sibling'])}
        res[f'median_{f}'] = {k: float(np.median(v)) for k, v in feats[f].items() if v}
    return res
for prog in (0.0, 1.0):
    out[f'separability_uniform@{prog}'] = sep([r for r in rows if r['how'] == 'uniform' and r['prog'] == prog], prog)
# ---- a zero-parameter surface ranker for the proof's residual selection ----
# Among the slots the TARGET does not point at, rank by (hypform, cont) and take the top m, m = number of
# proof-only gold slots in that row (R-precision). Chance = m / candidates.
def rprec(R, key):
    hit = tot = 0; chance = []
    for r in R:
        cand = [s for s in r['slots'] if not s['t']]
        pos = [s for s in cand if s['gold'] and s['p']]
        m = len(pos)
        if not m or m == len(cand):
            continue
        ranked = sorted(cand, key=key, reverse=True)[:m]
        hit += sum(1 for s in ranked if s['gold'] and s['p']); tot += m
        chance.append(m / len(cand))
    return round(hit / tot, 4), round(float(np.mean(chance)), 4)
rp = {}
for prog in (0.0, 1.0):
    R = [r for r in rows if r['how'] == 'uniform' and r['prog'] == prog]
    rp[f'@{prog}'] = {'hypform_then_cont': rprec(R, lambda s: (s['hypform'], s['cont'])),
                      'cont_only': rprec(R, lambda s: s['cont']),
                      'hypform_only': rprec(R, lambda s: (s['hypform'], 0)),
                      'shorter_first': rprec(R, lambda s: -s['rest_len'])}
    for role in ('library', 'solution_helper', 'solution', 'theorem_shim', 'definition_support'):
        Rr = [r for r in rows if r['how'] == 'strat' and r['prog'] == prog and r['role'] == role]
        rp[f'@{prog}|{role}'] = {'hypform_then_cont': rprec(Rr, lambda s: (s['hypform'], s['cont'])),
                                 'cont_only': rprec(Rr, lambda s: s['cont'])}
out['r_precision_(surface, chance)'] = rp
json.dump(out, open('/data/scmd/scratch/v5c-review/tmp/distractors/analysis2.json', 'w'), indent=1)
print(json.dumps(out, indent=1)[:30000])
