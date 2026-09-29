"""Read assembled.json (repo `assemble()` over corpus_v5c rows) and measure what BASE is."""
import json, sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path.cwd()))
from scmd.tok.hf import LeanTokenizer
tok = LeanTokenizer.from_artifact('ms16k')
A = json.load(open('/data/scmd/scratch/v5c-review/tmp/distractors/assembled.json'))
rows = A['rows']
def auc(pos, neg):
    """P(score(pos) > score(neg)) + 0.5 P(tie), exact by ranks."""
    pos = np.asarray(pos, float); neg = np.asarray(neg, float)
    if not len(pos) or not len(neg):
        return None
    allv = np.concatenate([pos, neg])
    order = allv.argsort(kind='mergesort')
    ranks = np.empty(len(allv)); ranks[order] = np.arange(1, len(allv) + 1)
    # average ties
    vals, inv, cnt = np.unique(allv, return_inverse=True, return_counts=True)
    sums = np.zeros(len(vals)); np.add.at(sums, inv, ranks)
    ranks = (sums / cnt)[inv]
    rp = ranks[:len(pos)].sum()
    return round(float((rp - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))), 4)
out = {'corpus_id': A['corpus_id'][:16], 'n_rows_assembled': len(rows), 'fails': A['fails']}
for prog in (0.0, 1.0):
    R = [r for r in rows if r['prog'] == prog]
    tiers = Counter(); want = Counter(); sib_src = Counter(); ks = Counter(); raised = 0
    for r in R:
        for s in r['slots']:
            if not s['gold']:
                tiers[s['tier']] += 1
                if s['tier'] == 'sibling':
                    sib_src[s['sib']] += 1
        for t, v in r['want'].items():
            want[t] += v
        ks[r['k']] += 1; raised += r['k'] != r['k_drawn']
    nd = sum(tiers.values())
    out[f'prog{prog}'] = {'distractor_slots': nd,
                          'realised_mix': {t: round(v / nd, 4) for t, v in sorted(tiers.items())},
                          'nominal_want_mix': {t: round(v / sum(want.values()), 4) for t, v in sorted(want.items())},
                          'sibling_pool_source': dict(sib_src), 'k_freq': dict(sorted(ks.items())),
                          'k_raised_frac': round(raised / len(R), 4)}
# per-role composition at the END of the curriculum (progress 1.0)
role_stats = {}
for prog in (0.0, 1.0):
    for role in sorted({r['role'] for r in rows}):
        R = [r for r in rows if r['prog'] == prog and r['role'] == role]
        g = sum(len([s for s in r['slots'] if s['gold']]) for r in R)
        k = sum(r['k'] for r in R)
        tiers = Counter(s['tier'] for r in R for s in r['slots'])
        libs = defaultdict(Counter)
        for r in R:
            for s in r['slots']:
                libs[s['tier']][s['lib']] += 1
        role_stats[f'{role}@{prog}'] = {'rows': len(R), 'mean_K': round(k / len(R), 2), 'gold_share': round(g / k, 4),
                                       'tiers': dict(tiers),
                                       'lib_by_tier': {t: dict(c.most_common()) for t, c in libs.items()}}
out['by_role'] = role_stats
# separability: gold vs distractor, and PROOF-ONLY gold (not target-pointed) vs distractor
feat = defaultdict(lambda: {'pos': [], 'neg': []})
first_tok = defaultdict(Counter)
bank_gold = Counter()
for r in rows:
    for s in r['slots']:
        cls = 'proof_only_gold' if (s['gold'] and s['p'] and not s['t']) else ('target_gold' if s['gold'] and s['t'] else ('other_gold' if s['gold'] else 'distractor:' + s['tier']))
        first_tok[cls][s['first']] += 1
        if s['gold']:
            bank_gold[(s['bank'], s['t'], s['p'])] += 1
        grp = 'pos' if cls == 'proof_only_gold' else ('neg' if cls.startswith('distractor') else None)
        if grp:
            for f in ('rest_len', 'cont'):
                feat[f][grp].append(s[f])
            feat['bank'][grp].append(int(s['bank']))
            feat['same_mod'][grp].append(int(s['same_mod']))
out['auc_proof_only_gold_vs_distractor'] = {f: auc(v['pos'], v['neg']) for f, v in feat.items()}
def dec(i):
    return tok.decode_codec([i]) if i >= 0 else '<empty>'
tot = {c: sum(v.values()) for c, v in first_tok.items()}
out['first_token_top'] = {c: [(dec(i), n, round(n / tot[c], 4)) for i, n in v.most_common(8)] for c, v in first_tok.items()}
# P(gold | first token) over all slots
allc = Counter(); goldc = Counter()
for r in rows:
    for s in r['slots']:
        allc[s['first']] += 1; goldc[s['first']] += s['gold']
out['p_gold_given_first_token'] = [(dec(i), n, round(goldc[i] / n, 4)) for i, n in allc.most_common(12)]
out['bank_gold_by_pointing'] = {str(k): v for k, v in bank_gold.items()}
json.dump(out, open('/data/scmd/scratch/v5c-review/tmp/distractors/assembled_analysis.json', 'w'), indent=1)
print(json.dumps(out, indent=1, ensure_ascii=False)[:20000])
