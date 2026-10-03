"""V-ba s7b: every case alternative Lean wraps in a `null` tactic record whose text starts with `|`
(the alternative's left-hand side), with or WITHOUT the trailing `=>` the view's rule requires
(LeanDLLM-v5d-view scmd/data/view/source.py:164). Counts denoting references (my s2 classification)
that fall inside an alternative LHS the view's rule misses, over all OK rows. Also lists every
case-label-shaped denoting hit whose governing construct my s7 scan did not call match/fun/equation."""
import json, pickle, collections
REL = '/data/scmd/scratch/v5d/ml-review/release'
OUT = '/data/scmd/scratch/v5d/ml-review/verify/V-ba/out'
D = pickle.load(open(f'{OUT}/v5d.pkl', 'rb'))
disp = D['disp']
DEN = {'term', 'field_notation', 'leading_dot', 'alias'}
M = pickle.load(open(f'{OUT}/match.pkl', 'rb'))
matched_ok = {d for _, d in M['pairs'] if M['rows'][d][4] == 'ok'}
by_mod = collections.defaultdict(list)
for d in D['okrows']:
    by_mod[d['module']].append(d)
cnt = collections.Counter(); hits = []
for m, ds in by_mod.items():
    src = open(f'{REL}/text/src/{m}.lean', encoding='utf-8').read()
    alts = collections.defaultdict(list)
    for line in open(f'{REL}/text/modules/{m}.jsonl', encoding='utf-8'):
        o = json.loads(line)
        if o['t'] == 'tactic' and o.get('kind') == 'null':
            tx = src[o['s']:o['e']].strip()
            if tx.startswith('|'):
                alts[o['cmd']].append((o['s'], o['e'], tx.endswith('=>')))
    if not alts:
        continue
    for d in ds:
        if not d.get('proof_refs'):
            continue
        s0, e0 = d['src_span']
        # the decl cmd is not stored; use all alternatives inside the proof span
        spans = [(a, b, ok) for cmd in alts for a, b, ok in alts[cmd] if s0 <= a and b <= e0]
        for s, e, c, k, prov, okind in d['proof_refs']:
            if k not in DEN or s < 0:
                continue
            for a, b, ok in spans:
                if a <= s and e <= b and not ok:
                    cnt['denoting_in_alt_without_arrow'] += 1
                    hits.append({'row': d['row'], 'matched': d['row'] in matched_ok, 'thm': disp.get(d['c']),
                                 'const': disp.get(c), 'kind': k, 'alt': src[a:b][:120],
                                 'ctx': src[max(s0, a - 200):b + 80]})
        cnt['rows_scanned'] += 1
print(dict(cnt))
for h in hits:
    print('---', h['row'], 'matched' if h['matched'] else 'unmatched', h['thm'], '|', h['const'], h['kind'], '| alt:', repr(h['alt']))
    print('   ', h['ctx'].replace('\n', '\n    '))
json.dump({'counts': dict(cnt), 'hits': hits}, open(f'{OUT}/s7b_alts.json', 'w'), indent=1, ensure_ascii=False)
