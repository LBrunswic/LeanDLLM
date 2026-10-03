"""V-ba s11: BA-12's decomposition of the depth-1 vs v5c-gold difference on the matched OK rows:
v5d-only occurrences by side (statement / proof-only) and, for proof-only ones, by the reference
kind that put them there; v5c-only occurrences. My own join (s1/s3) and depth-1 (s2)."""
import json, pickle, collections
OUT = '/data/scmd/scratch/v5d/ml-review/verify/V-ba/out'
M = pickle.load(open(f'{OUT}/match.pkl', 'rb'))
D = pickle.load(open(f'{OUT}/v5d.pkl', 'rb'))
C = pickle.load(open(f'{OUT}/v5c.pkl', 'rb'))
IDX = pickle.load(open(f'{OUT}/v5d_name_index.pkl', 'rb'))
role = D['c_role']
ok = {d['row']: d for d in D['okrows']}
res = collections.Counter(); byrole = collections.Counter(); bykind = collections.Counter()
for ci, di in M['pairs']:
    if M['rows'][di][4] != 'ok':
        continue
    d = ok[di]; A = set(d['depth1'])
    B = set()
    for n in C['v5c'][ci]['deps']:
        xs = IDX.get(n) or []
        hit = [x for x in xs if x in A]
        B.add(hit[0] if hit else (xs[0] if xs else ('?', n)))
    res['rows'] += 1
    res['same'] += A == B
    res['v5d_larger_count'] += len(A) > len(B)
    only_d = A - B; only_c = B - A
    res['v5d_only'] += len(only_d); res['v5c_only'] += len(only_c)
    pk = {}
    for s, e, c, k, prov, okind in (d.get('proof_refs') or ()):
        if k in ('term', 'field_notation', 'leading_dot', 'alias', 'term_rowref'):
            pk.setdefault(c, set()).add(k)
    for c in only_d:
        if c in d['sside']:
            res['v5d_only_statement'] += 1; byrole[role.get(c)] += 1
        else:
            ks = pk.get(c, set())
            kk = 'term' if 'term' in ks else ('field_notation' if 'field_notation' in ks else
                  ('leading_dot' if 'leading_dot' in ks else ('alias' if 'alias' in ks else 'other')))
            bykind[kk] += 1
out = {'counts': dict(res), 'v5d_only_statement_by_role': dict(byrole.most_common()),
       'v5d_only_proof_by_ref_kind': dict(bykind.most_common())}
print(json.dumps(out, indent=1))
json.dump(out, open(f'{OUT}/s11_ba12.json', 'w'), indent=1)
