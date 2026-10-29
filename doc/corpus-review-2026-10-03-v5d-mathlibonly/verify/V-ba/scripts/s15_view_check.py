"""V-ba s15: confirm with the VIEW'S OWN code (ScmdbTextLayer._proof over reader.proof_records_of, in
the proof's own coordinates) that the false references found by s7b/s7d are DENOTING (pointers):
induction/cases alternatives without `=>`, `intro rfl`-style patterns, `open … in` namespaces.
Names come from a streamed table (the reader's whole-table helpers are never called)."""
import json, sys
from array import array
REL = '/data/scmd/scratch/v5d/ml-review/release'
sys.path.insert(0, '/home/maxbrain/LeanDLLM-v5d-view')
from scmd.data.view import source as S
R = S._reader()
rows = {int(x) for x in sys.argv[1].split(',')}
c_name = array('q')
for l in open(f'{REL}/constants.jsonl'):
    c_name.append(json.loads(l)['name'])
parent = array('q', [0]); kindp = bytearray(b'\0'); part = [None]
for l in open(f'{REL}/names.jsonl'):
    p, k, s = json.loads(l)[:3]
    parent.append(p); kindp.append(ord(k)); part.append(s if k == 's' else int(s))
cache = {}
def name(c):
    if c not in cache:
        out = []; i = c_name[c]
        while i:
            out.append((chr(kindp[i]), part[i])); i = parent[i]
        cache[c] = R.display_parts(R.user_parts(tuple(reversed(out))))
    return cache[c]
layer = S.ScmdbTextLayer(REL)
layer.name = name
for line in open(f'{REL}/text/rows.jsonl'):
    t = json.loads(line)
    if t['row'] not in rows:
        continue
    recs = layer.db.proof_records_of(t, ('occ', 'tactic'))
    proof, tactics = layer._proof(t, recs)
    print('=' * 80); print('row', t['row'], name(t['c']))
    for r in proof.refs:
        w = proof.text[r.start:r.end]
        ln = proof.text[proof.text.rfind('\n', 0, r.start) + 1:proof.text.find('\n', r.end)]
        if any(k in ln for k in ('with', 'intro', 'open', 'filter_upwards', 'contrapose', '|')) and ('|' in ln or 'intro' in ln or 'open' in ln or 'with' in ln):
            print(f'  {r.kind:15s} denotes={r.denotes!s:5s} {name(r.const_id):45s} text={w!r:20s} line={ln.strip()[:90]!r}')
