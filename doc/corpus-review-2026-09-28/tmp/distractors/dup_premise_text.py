"""Gold slots whose premise NAME is declared (with a pp_type) in several environments. `premise_universe`
keys types by NAME, first record wins (scmd/data/cli.py:176-181), while v5c keys deps by (module, name). So a
row citing its OWN file's `aux` can be shown another file's `aux`. Count the gold slots where the row's own
module declares the premise, the first record is another module's, and the rendered rests differ."""
import json, pickle, sys
from collections import defaultdict, Counter
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path.cwd()))
from scmd.data.premise import SOURCE, premise_rest
RECORDS = Path('/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl')
U = pickle.load(open('/data/scmd/scratch/v5c-review/tmp/distractors/universe.pkl', 'rb'))
rests, row_deps, row_module = U['rests'], U['row_deps'], U['row_module']
del U
mods = defaultdict(list)          # name -> [module of each pp_type record, in file order]
with RECORDS.open(encoding='utf-8') as fh:
    for line in fh:
        rec = json.loads(line)
        m0 = rec.get('module') or ''
        for d in rec.get('decls') or ():
            n = d.get('full_name')
            if n in rests and d.get('pp_type'):
                mods[n].append(d.get('module') or m0)
dup = {n: v for n, v in mods.items() if len(set(v)) > 1}
del mods
print('premise names with pp_type records in >1 module:', len(dup), flush=True)
# texts per (name, module) for the duplicated names
txt = {}
with RECORDS.open(encoding='utf-8') as fh:
    for line in fh:
        rec = json.loads(line)
        m0 = rec.get('module') or ''
        for d in rec.get('decls') or ():
            n = d.get('full_name')
            if n in dup and d.get('pp_type'):
                key = (n, d.get('module') or m0)
                if key not in txt:
                    txt[key] = premise_rest(n, d['pp_type'], style=SOURCE, stmt_source=d.get('stmt_source') or '')
c = Counter(); ex = []
z = np.load('/data/scmd/shards/corpus_v5c/atlas.npz'); role = z['role'].astype(int)
for i, deps in enumerate(row_deps):
    for d in deps:
        if d not in dup:
            continue
        c['gold_slots_with_dup_name'] += 1
        first = dup[d][0]
        own = row_module[i]
        if own in dup[d] and own != first:
            c['own_module_declares_it_but_first_record_is_another'] += 1
            if txt.get((d, own)) != rests[d]:
                c['...and_the_rendered_text_differs'] += 1
                c[f'differs|role{role[i]}'] += 1
                if len(ex) < 6:
                    ex.append({'row': i, 'premise': d, 'row_module': own, 'shown_from': first,
                               'shown': rests[d][:160], 'own': (txt.get((d, own)) or '')[:160]})
res = {'dup_premise_names': len(dup), **dict(c), 'examples': ex}
json.dump(res, open('/data/scmd/scratch/v5c-review/tmp/distractors/dup_premise_text.json', 'w'), indent=1, ensure_ascii=False)
print(json.dumps(res, indent=1, ensure_ascii=False))
