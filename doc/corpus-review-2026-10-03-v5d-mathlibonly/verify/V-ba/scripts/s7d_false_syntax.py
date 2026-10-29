"""V-ba s7d: the `syntax`-provenance occurrences in OK proofs whose parent is a binder/pattern or a
namespace position (intro, filter_upwards with, contrapose with, open ... in): every one, with its
row, whether the row is a matched OK row, and its denoting status (a pointer in the view)."""
import json, pickle, collections
REL = '/data/scmd/scratch/v5d/ml-review/release'
OUT = '/data/scmd/scratch/v5d/ml-review/verify/V-ba/out'
D = pickle.load(open(f'{OUT}/v5d.pkl', 'rb'))
disp = D['disp']
M = pickle.load(open(f'{OUT}/match.pkl', 'rb'))
mok = {d for _, d in M['pairs'] if M['rows'][d][4] == 'ok'}
BAD = {'Lean.Parser.Tactic.intro', 'Mathlib.Tactic.filterUpwards', 'Mathlib.Tactic.Contrapose.contrapose',
       'Lean.Parser.Command.openScoped', 'Lean.Parser.Command.openSimple'}
spans = collections.defaultdict(list)
for d in D['okrows']:
    if d.get('src_span'):
        spans[d['module']].append(d)
out = []
for m, ds in spans.items():
    src = None
    for line in open(f'{REL}/text/modules/{m}.jsonl', encoding='utf-8'):
        if '"syntax"' not in line:
            continue
        o = json.loads(line)
        if o['t'] != 'occ' or o.get('prov') != 'syntax' or o.get('parent') not in BAD:
            continue
        for d in ds:
            s0, e0 = d['src_span']
            if s0 <= o['s'] and o['e'] <= e0:
                if src is None:
                    src = open(f'{REL}/text/src/{m}.lean', encoding='utf-8').read()
                den = any(x[0] == o['s'] and x[3] in ('term', 'field_notation', 'leading_dot', 'alias') for x in d['proof_refs'])
                out.append({'row': d['row'], 'matched_ok': d['row'] in mok, 'thm': disp.get(d['c']), 'parent': o['parent'],
                            'const': disp.get(o['const']), 'denoting': den,
                            'line': src[src.rfind('\n', 0, o['s']) + 1:src.find('\n', o['e'])].strip()})
for x in out:
    print(x)
print('n', len(out), 'rows', len({x['row'] for x in out}), 'matched rows', len({x['row'] for x in out if x['matched_ok']}),
      'denoting', sum(x['denoting'] for x in out))
json.dump(out, open(f'{OUT}/s7d_false_syntax.json', 'w'), indent=1, ensure_ascii=False)
