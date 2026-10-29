"""V-ba s10: the v5c side of BA-11 with the SAME features and probe as s8 (functions copied verbatim
from s8_ba11.py): v5c gold slot texts of the 6,000 seeded matched OK sample rows (decoded from the
shard, s3) against one distractor per gold slot drawn uniformly from corpus_v5c's MATHLIB drawable
universe (the review's universe.pkl rests, s9) minus the row's deps. Writes out/s10_v5c_ba11.json."""
import json, pickle, re, random, collections
import numpy as np
OUT = '/data/scmd/scratch/v5d/ml-review/verify/V-ba/out'
C = pickle.load(open(f'{OUT}/v5c.pkl', 'rb'))
UV = pickle.load(open(f'{OUT}/v5c_universe_mathlib.pkl', 'rb'))
rests = UV['rests']; bank = UV['bank_rests']
UNIV = sorted(rests)
def strip1(r):
    return r[1:] if r.startswith(' ') else r
sig = {}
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



def F(key):
    f = fc.get(key)
    if f is None:
        f = fc[key] = feats(sig[key])
    return f
rng = random.Random(20261003)
pos = []; neg = []; pos_src = []; neg_src = []
kinds = collections.Counter()
for ci, di in C['sample']:
    deps = C['v5c'][ci]['deps']; texts = C['slot_text_sample'][ci]
    g = set(deps)
    for name, t in zip(deps, texts):
        k = ('g', ci, name)
        sig[k] = strip1(t)
        pos.append(k)
        kinds['bank' if name in bank and name not in rests else ('source' if name in rests else 'other')] += 1
        while True:
            x = UNIV[rng.randrange(len(UNIV))]
            if x not in g:
                break
        kk = ('u', x)
        sig[kk] = strip1(rests[x])
        neg.append(kk)
        if name in rests:
            pos_src.append(k); neg_src.append(kk)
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



names = list(feats('(x : N) : N').keys())
res = {'n_gold_slots': len(pos), 'gold_slot_render_kind': dict(kinds), 'n_mathlib_universe': len(UNIV)}
res['hyp_rate'] = {'gold_slots': round(np.mean([F(k)['hyp_regex'] for k in pos]), 4),
                   'random_negatives': round(np.mean([F(k)['hyp_regex'] for k in neg]), 4)}
res['auc_random_tier'] = {nm: round(auc(np.array([F(k)[nm] for k in pos], float), np.array([F(k)[nm] for k in neg], float)), 4) for nm in names}
res['probe_random_tier'] = probe(pos, neg)
res['probe_random_tier_source_rendered_gold_only'] = probe(pos_src, neg_src)
res['len_median'] = {'gold': float(np.median([F(k)['len'] for k in pos])), 'neg': float(np.median([F(k)['len'] for k in neg]))}
print(json.dumps(res, indent=1, ensure_ascii=False))
json.dump(res, open(f'{OUT}/s10_v5c_ba11.json', 'w'), indent=1, ensure_ascii=False)
