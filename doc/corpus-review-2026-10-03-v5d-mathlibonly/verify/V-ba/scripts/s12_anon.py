"""V-ba s12: what the view actually writes into a slot under its DEFAULT `depth2 = anonymous`
(view.toml [slots]; build.py:169-196): every denoting reference span inside the signature render
(head/head_abbrev with a const id, source.span_kind) replaced by the one anonymous token `⟨c⟩`,
the universe suffix `.{…}` kept (build.written_span). Re-measures
 (a) BA-08's per-row collisions of distinct depth-1 constants on the matched OK rows, raw vs anonymised;
 (b) BA-11's length tell with the anonymised text, in characters and in ms16k tokens, on the same
     gold/negative draws as s8 (same seed, same order).
Writes out/s12_anon.json."""
import json, pickle, random, collections, sys
import numpy as np

REL = '/data/scmd/scratch/v5d/ml-review/release'
OUT = '/data/scmd/scratch/v5d/ml-review/verify/V-ba/out'
ACCEPTED = {"exact", "alpha", "alpha_norm", "alpha_univ", "alpha_aux", "defeq_inst"}
ANON = '⟨c⟩'
D = pickle.load(open(f'{OUT}/v5d.pkl', 'rb'))
M = pickle.load(open(f'{OUT}/match.pkl', 'rb'))
C = pickle.load(open(f'{OUT}/v5c.pkl', 'rb'))
sig = D['sigtext']; okrows = D['okrows']
need = {c for c, t in sig.items() if t is not None}


def written_end(text, s, e):
    seg = text[s:e]; esc = False
    for i, ch in enumerate(seg):
        if ch == '«':
            esc = True
        elif ch == '»':
            esc = False
        elif not esc and ch == '.' and seg[i + 1:i + 2] == '{' and i > 0:
            return s + i
    return e


first = {}
anon = {}
for line in open(f'{REL}/text/renders.jsonl'):
    r = json.loads(line)
    c = r['c']
    if c not in need:
        continue
    # signature(): the `sig` render if any, else `stmt` (source.py:285-294)
    if r['form'] == 'stmt' and first.get(c) == 'sig':
        continue
    if r['form'] == 'sig' or c not in first:
        first[c] = r['form']
        t = r.get('text')
        assert t is not None and r['status'] in ACCEPTED and t == sig[c], (c, r['form'])
        cuts = []
        for s, e, k, cid, _ in r['spans']:
            if cid is not None and k in ('head', 'head_abbrev'):
                cuts.append((s, written_end(t, s, e)))
        cuts.sort(key=lambda x: (x[0], -x[1]))
        out, at, reach = [], 0, -1
        for s, e in cuts:
            if s < reach:
                continue
            out.append(t[at:s]); out.append(ANON); at = e; reach = e
        out.append(t[at:])
        anon[c] = ''.join(out)
print('anonymised', len(anon), 'of', len(need), flush=True)

res = {}
ok_by_row = {d['row']: d for d in okrows}
for label, txt in (('raw', sig), ('anonymous', anon)):
    rows_c = pairs_c = 0
    for ci, di in M['pairs']:
        if M['rows'][di][4] != 'ok':
            continue
        g = collections.defaultdict(set)
        for c in ok_by_row[di]['depth1']:
            t = txt.get(c)
            if t is not None:
                g[t].add(c)
        p = sum(len(v) * (len(v) - 1) // 2 for v in g.values() if len(v) > 1)
        rows_c += p > 0; pairs_c += p
    res[f'BA08_matched_ok_{label}'] = {'rows_with_collision': rows_c, 'frac': round(rows_c / 178070, 4), 'pairs': pairs_c}
print(res, flush=True)

# ---- BA-11 length tell on the anonymised slot text, same draws as s8 -------------------------------
emit = [d for d in okrows if d['depth1'] and len(d['depth1']) <= 64 and all(sig.get(c) is not None for c in d['depth1'])]
UNIV = sorted({c for d in emit for c in d['depth1']})
rng = random.Random(20261003)
sample = [di for _, di in C['sample']]
srows = [ok_by_row[di] for di in sample if ok_by_row[di]['depth1'] and all(sig.get(c) is not None for c in ok_by_row[di]['depth1']) and len(ok_by_row[di]['depth1']) <= 64]
pos_c, neg_u = [], []
for d in srows:
    g = set(d['depth1'])
    for c in d['depth1']:
        pos_c.append(c)
        while True:
            x = UNIV[rng.randrange(len(UNIV))]
            if x not in g:
                break
        neg_u.append(x)


def auc(pos, neg):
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


sys.path.insert(0, '/home/maxbrain/LeanDLLM/.claude/worktrees/v5c')
from scmd.tok.pure import PureTokenizer
tok = PureTokenizer.from_artifact('ms16k')
ntok = {}
for c in set(pos_c) | set(neg_u):
    ntok[c] = len(tok.encode(' ' + anon[c]))
res['BA11_len_anonymous_chars_auc'] = round(auc(np.array([len(anon[c]) for c in pos_c], float), np.array([len(anon[c]) for c in neg_u], float)), 4)
res['BA11_len_anonymous_tokens_auc'] = round(auc(np.array([ntok[c] for c in pos_c], float), np.array([ntok[c] for c in neg_u], float)), 4)
res['BA11_tokens_median'] = {'gold': float(np.median([ntok[c] for c in pos_c])), 'random_negatives': float(np.median([ntok[c] for c in neg_u]))}
res['n_pos'] = len(pos_c)
print(json.dumps(res, indent=1), flush=True)
json.dump(res, open(f'{OUT}/s12_anon.json', 'w'), indent=1)
