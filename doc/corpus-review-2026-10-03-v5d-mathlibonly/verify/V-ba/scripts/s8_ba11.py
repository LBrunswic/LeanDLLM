"""V-ba s8: BA-11, gold recognisable by form in v5d-ml? Same-basis regex rates and per-feature AUCs.

Populations (v5d-ml, my s2 extraction):
- UNIVERSE: every depth-1 constant (accepted signature) of an OK row the view would not refuse for
  gold_unrenderable / K>64 (the view's universe is the gold of emitted rows: build.py:284-292).
- GOLD occurrences: (row, constant) over the 6,000 seeded matched OK sample rows (s3's sample).
- NEGATIVES: one distractor per gold occurrence, drawn uniformly from UNIVERSE minus that row's gold
  (the `random` tier); and a `same module` variant drawn from UNIVERSE constants of the target's own
  module (a sibling-like tier), when it has any.
Features are read off the slot text (the signature render; depth2 anonymisation does not change any
of them except length). AUC = P(f(gold) > f(neg)) + 0.5 P(tie). Writes out/s8_ba11.json."""
import json, pickle, re, random, collections
import numpy as np

REL = '/data/scmd/scratch/v5d/ml-review/release'
OUT = '/data/scmd/scratch/v5d/ml-review/verify/V-ba/out'
D = pickle.load(open(f'{OUT}/v5d.pkl', 'rb'))
C = pickle.load(open(f'{OUT}/v5c.pkl', 'rb'))
sig = D['sigtext']; okrows = D['okrows']; role = D['c_role']
ok_by_row = {d['row']: d for d in okrows}
emit = [d for d in okrows if d['depth1'] and len(d['depth1']) <= 64 and all(sig.get(c) is not None for c in d['depth1'])]
UNIV = sorted({c for d in emit for c in d['depth1']})
Uset = set(UNIV)
goldfreq = collections.Counter(c for d in emit for c in d['depth1'])
module = {}
for line in open(f'{REL}/constants.jsonl'):
    c = json.loads(line)
    if c['id'] in Uset:
        module[c['id']] = c['module']
by_mod = collections.defaultdict(list)
for c in UNIV:
    by_mod[module[c]].append(c)

HYP = re.compile(r'^ : (?:∀ |[({\[⦃][^)}\]⦄]*[)}\]⦄] → )|Type u_\d|Sort u_\d|nat_lit|\binst : |\bself : ')


def toplevel_colon(t):
    depth = 0
    for i, ch in enumerate(t):
        if ch in '([{⦃⟨':
            depth += 1
        elif ch in ')]}⦄⟩':
            depth -= 1
        elif ch == ':' and depth == 0 and t[i + 1:i + 2] != '=':
            return i
    return -1


def nbinders(t, k):
    depth = 0; n = 0
    for ch in t[:k if k >= 0 else len(t)]:
        if ch in '([{⦃':
            if depth == 0:
                n += 1
            depth += 1
        elif ch in ')]}⦄':
            depth -= 1
    return n


def feats(t):
    k = toplevel_colon(t)
    after = t[k + 1:] if k >= 0 else t
    return {
        'len': len(t),
        'leading_brace': float(t.startswith('{')),
        'has_Prop': float(bool(re.search(r'\bProp\b', t))),
        'colon_rel_pos': (k / len(t)) if k >= 0 else -1.0,
        'colon_first': float(k == 0),
        'n_binders': nbinders(t, k),
        'hyp_regex': float(bool(HYP.search(' ' + t))),
        'ends_Prop': float(after.strip() == 'Prop'),
        'ends_Type_or_Sort': float(bool(re.fullmatch(r'\s*(Type|Sort)\b.*', after.strip()))),
        'eq_like_after_colon': float(bool(re.search(r'[=↔≤<≠∈⊆∣]', after))),
        'n_lines': t.count('\n'),
        'univ_args': float('.{' in t),
        'n_inst_binders': t.count('['),
    }


fc = {}


def F(c):
    f = fc.get(c)
    if f is None:
        f = fc[c] = feats(sig[c])
    return f


def auc(pos, neg):
    """Mann-Whitney AUC with ties = 0.5."""
    x = np.concatenate([pos, neg]); lab = np.concatenate([np.ones(len(pos)), np.zeros(len(neg))])
    order = np.argsort(x, kind='mergesort'); xs = x[order]
    ranks = np.empty(len(x)); i = 0
    while i < len(xs):
        j = i
        while j + 1 < len(xs) and xs[j + 1] == xs[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2 + 1
        i = j + 1
    rp = ranks[lab == 1].sum()
    return (rp - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))


rng = random.Random(20261003)
sample = [di for _, di in C['sample']]
srows = [ok_by_row[di] for di in sample if ok_by_row[di]['depth1'] and all(sig.get(c) is not None for c in ok_by_row[di]['depth1']) and len(ok_by_row[di]['depth1']) <= 64]
pos_c = []; neg_u = []; neg_m = []; pos_m = []
for d in srows:
    g = set(d['depth1'])
    for c in d['depth1']:
        pos_c.append(c)
        while True:
            x = UNIV[rng.randrange(len(UNIV))]
            if x not in g:
                break
        neg_u.append(x)
    # same-module negatives: the target's own module (sibling-like); module of the TARGET constant
for d in srows:
    g = set(d['depth1'])
    pool = [x for x in by_mod.get(d['module'], ()) if x not in g and x != d['c']]
    if not pool:
        continue
    for c in d['depth1']:
        pos_m.append(c); neg_m.append(pool[rng.randrange(len(pool))])
names = list(feats('(x₀ : ℕ) : ℕ').keys())
res = {'n_universe': len(UNIV), 'n_sample_rows_used': len(srows), 'n_gold_occ': len(pos_c),
       'n_same_module_pairs': len(pos_m)}
# same-basis regex rates
gold_distinct = set(pos_c)
nongold_univ = [c for c in UNIV if c not in gold_distinct]
res['hyp_rate'] = {
    'gold_occurrences_sample': round(np.mean([F(c)['hyp_regex'] for c in pos_c]), 4),
    'gold_distinct_sample': round(np.mean([F(c)['hyp_regex'] for c in gold_distinct]), 4),
    'universe_distinct': round(np.mean([F(c)['hyp_regex'] for c in UNIV]), 4),
    'universe_distinct_nongold_of_sample': round(np.mean([F(c)['hyp_regex'] for c in nongold_univ]), 4),
    'universe_occurrence_weighted_all_rows': round(sum(F(c)['hyp_regex'] * w for c, w in goldfreq.items()) / sum(goldfreq.values()), 4),
    'random_tier_negatives': round(np.mean([F(c)['hyp_regex'] for c in neg_u]), 4),
    'same_module_negatives': round(np.mean([F(c)['hyp_regex'] for c in neg_m]), 4),
}
res['auc_random_tier'] = {}
res['auc_same_module'] = {}
for nm in names:
    a = auc(np.array([F(c)[nm] for c in pos_c], float), np.array([F(c)[nm] for c in neg_u], float))
    b = auc(np.array([F(c)[nm] for c in pos_m], float), np.array([F(c)[nm] for c in neg_m], float))
    res['auc_random_tier'][nm] = round(a, 4)
    res['auc_same_module'][nm] = round(b, 4)
# a combined linear probe (logistic regression, plain numpy), trained on half the sample rows' pairs,
# AUC on the other half; the feature set is the 13 above (+ log length)


def design(cs):
    X = np.array([[F(c)[nm] for nm in names] + [np.log1p(F(c)['len'])] for c in cs], float)
    return X


def probe(pos, neg, seed=0):
    n = len(pos); idx = np.arange(n); r = np.random.default_rng(seed); r.shuffle(idx)
    tr, te = idx[: n // 2], idx[n // 2:]
    Xp, Xn = design(pos), design(neg)
    Xtr = np.vstack([Xp[tr], Xn[tr]]); ytr = np.concatenate([np.ones(len(tr)), np.zeros(len(tr))])
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-9
    Xtr = (Xtr - mu) / sd
    w = np.zeros(Xtr.shape[1]); b = 0.0
    for it in range(3000):
        z = Xtr @ w + b; p = 1 / (1 + np.exp(-z))
        gw = Xtr.T @ (p - ytr) / len(ytr); gb = (p - ytr).mean()
        w -= 0.5 * gw; b -= 0.5 * gb
    sp = ((Xp[te] - mu) / sd) @ w + b; sn = ((Xn[te] - mu) / sd) @ w + b
    return round(auc(sp, sn), 4), {nm: round(float(x), 3) for nm, x in zip(names + ['log_len'], w)}


res['probe_random_tier'] = probe(pos_c, neg_u)
res['probe_same_module'] = probe(pos_m, neg_m)
# what kind of constant gold occurrences are, against the universe
res['role_mix'] = {'gold_occ': dict(collections.Counter(role.get(c) for c in pos_c).most_common()),
                   'universe_distinct': dict(collections.Counter(role.get(c) for c in UNIV).most_common()),
                   'random_negatives': dict(collections.Counter(role.get(c) for c in neg_u).most_common())}
res['len_median'] = {'gold_occ': float(np.median([F(c)['len'] for c in pos_c])),
                     'random_negatives': float(np.median([F(c)['len'] for c in neg_u])),
                     'same_module_gold': float(np.median([F(c)['len'] for c in pos_m])),
                     'same_module_negatives': float(np.median([F(c)['len'] for c in neg_m]))}
print(json.dumps(res, indent=1, ensure_ascii=False))
json.dump(res, open(f'{OUT}/s8_ba11.json', 'w'), indent=1, ensure_ascii=False)
