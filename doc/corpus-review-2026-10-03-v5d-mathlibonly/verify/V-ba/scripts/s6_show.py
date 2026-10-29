"""V-ba s6: print text rows, statement renders and selected constant renders for hand checks.
Usage: s6_show.py ROWS=1,2,3 CONSTS=720343  (streams the files; no whole-table helper)."""
import json, sys, pickle
REL = '/data/scmd/scratch/v5d/ml-review/release'
args = dict(a.split('=', 1) for a in sys.argv[1:])
rows = {int(x) for x in args.get('ROWS', '').split(',') if x}
consts = {int(x) for x in args.get('CONSTS', '').split(',') if x}
show_proof = args.get('PROOF', '1') == '1'
maxlen = int(args.get('MAXLEN', '3000'))
D = pickle.load(open('/data/scmd/scratch/v5d/ml-review/verify/V-ba/out/v5d.pkl', 'rb'))
disp = D['disp']; sig = D['sigtext']
ok = {d['row']: d for d in D['okrows'] if d['row'] in rows}
trows = {}
kr = {}
with open(f'{REL}/rows.jsonl') as fk, open(f'{REL}/text/rows.jsonl') as ft:
    for i, (a, b) in enumerate(zip(fk, ft)):
        if i in rows:
            trows[i] = json.loads(b); kr[i] = json.loads(a)
want = {(trows[r]['c'], trows[r].get('stmt')) for r in rows if trows[r].get('stmt')}
need_c = consts | {t['c'] for t in trows.values()}
rec = {}
for line in open(f'{REL}/text/renders.jsonl'):
    o = json.loads(line)
    if (o['c'], o['form']) in want or o['c'] in consts:
        rec[(o['c'], o['form'])] = o
for r in sorted(rows):
    t = trows[r]; d = ok.get(r)
    print('=' * 100)
    print('ROW', r, 'c', t['c'], disp.get(t['c'], ''), '| module', t['module'], '| status', t['status'], '| check', t.get('check'))
    s = rec.get((t['c'], t.get('stmt')))
    if s:
        print('STMT level', s['level'], 'status', s['status'])
        print(s['text'][:maxlen])
        print('  spans with const:', [(sp[0], sp[1], sp[2], disp.get(sp[3], sp[3]), s['text'][sp[0]:sp[1]]) for sp in s['spans'] if sp[3] is not None][:60])
    if show_proof:
        print('PROOF:')
        print((t.get('proof') or '')[:maxlen])
    if d:
        print('DEPTH1:', [(disp.get(c), 'SIG' if sig.get(c) is not None else 'NOSIG') for c in d['depth1']])
        print('PROOF REFS (src coords):', [(x[3], disp.get(x[2])) for x in (d.get('proof_refs') or [])][:80])
    kref = {x[0] for x in kr[r].get('references') or ()}
    if d:
        print('depth1 not in kernel refs:', [disp.get(c) for c in d['depth1'] if c not in kref])
for (c, f), o in sorted(rec.items()):
    if c in consts:
        print('-' * 100)
        print('CONST', c, disp.get(c), f, 'level', o['level'], 'status', o['status'], 'err', (o.get('err') or '')[:300])
        print(' text:', (o.get('text') or '')[:600], '| tries', o.get('tries'))
