"""V-ba s13: hand check of BA-02's examples: text status, kernel flags, the declaring command's kind
and its source text (with the proof the author wrote), and the matched v5c row's proof token count."""
import json, pickle, sys
REL = '/data/scmd/scratch/v5d/ml-review/release'
OUT = '/data/scmd/scratch/v5d/ml-review/verify/V-ba/out'
want = {int(x) for x in sys.argv[1].split(',')}
M = pickle.load(open(f'{OUT}/match.pkl', 'rb'))
C = pickle.load(open(f'{OUT}/v5c.pkl', 'rb'))
pair = {d: c for c, d in M['pairs']}
info = {}
with open(f'{REL}/rows.jsonl') as fk, open(f'{REL}/text/rows.jsonl') as ft:
    for i, (a, b) in enumerate(zip(fk, ft)):
        if i in want:
            k = json.loads(a); t = json.loads(b)
            info[i] = (k['const'], k['name'], k['module'], k['flags'], t['status'], t.get('stmt'), bool(t.get('proof')))
for i, (c, name, m, flags, st, stmt, hasproof) in sorted(info.items()):
    src = open(f'{REL}/text/src/{m}.lean', encoding='utf-8').read()
    decl = None; checks = 0
    for line in open(f'{REL}/text/modules/{m}.jsonl', encoding='utf-8'):
        o = json.loads(line)
        if o['t'] == 'decl' and c in o['consts']:
            decl = o
        if o['t'] == 'check' and o['const'] == c:
            checks += 1
    ci = pair.get(i)
    print('=' * 90)
    print('v5d row', i, name, '| module', m, '| status', st, '| flags', flags, '| text stmt form', stmt, '| proof text', hasproof)
    print('decl kind', decl and decl['kind'], '| check records', checks, '| v5c row', ci,
          '| v5c proof tokens', C['v5c'][ci]['proof_tokens'] if ci is not None else None)
    if decl:
        print(src[decl['s']:decl['e']][:600])
