"""V-ba s1: my own (module, user name) join of corpus_v5c's Mathlib rows to v5d-ml rows.

Independent of the lane's s01_match.py: v5c keys come from the shard's own atlas.npz (module,
library, keyword columns) + decls.txt (row order), not from the review's per-row pickles.
v5d keys come from rows.jsonl's `module`/`name` (kernel rows) with the private prefix stripped,
and the status from text/rows.jsonl. Writes out/match.pkl and out/match_summary.json."""
import json, pickle, re, collections, sys
import numpy as np

REL = '/data/scmd/scratch/v5d/ml-review/release'
V5C = '/data/scmd/shards/corpus_v5c'
OUT = '/data/scmd/scratch/v5d/ml-review/verify/V-ba/out'

z = np.load(f'{V5C}/atlas.npz')
a = json.load(open(f'{V5C}/atlas.json'))
mods = a['tables']['module']
libs = a['tables']['library']
kws = a['tables']['keyword']
decls = open(f'{V5C}/decls.txt', encoding='utf-8').read().split('\n')[:-1]
assert len(decls) == len(z['module']) == 697393
lib = z['library']; modc = z['module']; kw = z['keyword']
mathlib = libs.index('mathlib')
v5c = {}
dup_c = 0
for i in np.nonzero(lib == mathlib)[0].tolist():
    k = (mods[modc[i]], decls[i])
    if k in v5c:
        dup_c += 1
    v5c[k] = i
print('v5c mathlib rows', int((lib == mathlib).sum()), 'keys', len(v5c), 'dup', dup_c, flush=True)

PRIV = re.compile(r'^_private\.(.*?)\.(\d+)\.(.*)$')
v5d = {}
dup_d = 0
rows = []
with open(f'{REL}/rows.jsonl') as fk, open(f'{REL}/text/rows.jsonl') as ft:
    for i, (lk, lt) in enumerate(zip(fk, ft)):
        k = json.loads(lk); t = json.loads(lt)
        assert t['row'] == i and t['c'] == k['const'] and t['module'] == k['module']
        name = k['name']
        priv = False
        if name.startswith('_private.'):
            pre = '_private.' + k['module'] + '.'
            if name.startswith(pre):
                rest = name[len(pre):]
                num, _, user = rest.partition('.')
                assert num.isdigit(), name
                name = user
            else:
                m = PRIV.match(name)
                name = m.group(3)
            priv = True
        key = (k['module'], name)
        if key in v5d:
            dup_d += 1
        v5d[key] = i
        rows.append((i, k['const'], k['module'], name, t['status'], bool(k['flags'].get('instance')), priv,
                     t.get('check'), tuple(t.get('tags') or ()), bool(t.get('proof'))))
print('v5d rows', len(rows), 'keys', len(v5d), 'dup', dup_d, flush=True)

pairs = []  # (v5c_row, v5d_row)
for k, ci in v5c.items():
    di = v5d.get(k)
    if di is not None:
        pairs.append((ci, di))
pairs.sort(key=lambda p: p[1])
st = collections.Counter(rows[d][4] for _, d in pairs)
summary = {'v5c_mathlib_rows': int((lib == mathlib).sum()), 'v5c_keys': len(v5c), 'v5c_dup_keys': dup_c,
           'v5d_rows': len(rows), 'v5d_keys': len(v5d), 'v5d_dup_keys': dup_d,
           'matched': len(pairs), 'v5c_unmatched': len(v5c) - len(pairs),
           'v5d_unmatched': len(v5d) - len(pairs), 'matched_by_v5d_status': dict(st)}
# instance / not_written on the matched set
nw = [(c, d) for c, d in pairs if rows[d][4] == 'not_written']
summary['matched_not_written'] = len(nw)
summary['matched_not_written_instance_flag'] = sum(rows[d][5] for _, d in nw)
summary['matched_not_written_v5c_keyword'] = dict(collections.Counter(kws[kw[c]] for c, _ in nw))
summary['all_v5d_instance_rows_by_status'] = dict(collections.Counter(r[4] for r in rows if r[5]))
summary['matched_refused_by_check'] = dict(collections.Counter(rows[d][7] for _, d in pairs if rows[d][4] == 'refused'))
summary['matched_refused_by_tags'] = dict(collections.Counter('|'.join(rows[d][8]) for _, d in pairs if rows[d][4] == 'refused'))
print(json.dumps(summary, indent=1), flush=True)
pickle.dump({'pairs': pairs, 'rows': rows, 'v5c_keyword': [kws[x] for x in kw.tolist()],
             'v5c_module': [mods[x] for x in modc.tolist()], 'v5c_decls': decls}, open(f'{OUT}/match.pkl', 'wb'))
json.dump(summary, open(f'{OUT}/match_summary.json', 'w'), indent=1)
