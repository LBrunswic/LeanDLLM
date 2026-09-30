"""WHAT the bank-rendered (gold-only) premises are: module family and theorem/vocabulary kind, from the v5c
environment name tables (name, module, flags; 't' = theorem). Weighted by gold slot occurrences."""
import json, pickle, re
from collections import Counter
U = pickle.load(open('/data/scmd/scratch/v5c-review/tmp/distractors/universe.pkl', 'rb'))
rests, bank_rests, row_deps = U['rests'], U['bank_rests'], U['row_deps']
del U
info = {}
for f in ('env_names_v5_mathlib.tsv', 'env_names_v1.flt_p2m.tsv', 'env_names_v1.flt_definitions.tsv',
          'env_names_v1.flt_theorems.tsv'):
    with open(f'/data/scmd/lean/{f}', encoding='utf-8') as fh:
        for ln in fh:
            p = ln.rstrip('\n').split('\t')
            if len(p) == 3 and p[0] in bank_rests and p[0] not in info:
                info[p[0]] = (p[1], p[2])
def fam(m):
    for pre, f in (('Init', 'core'), ('Lean', 'core'), ('Std', 'core'), ('Batteries', 'batteries'),
                   ('Mathlib', 'mathlib'), ('P2M', 'p2m'), ('Definitions', 'flt_def'), ('Theorems', 'flt_thm')):
        if m == pre or m.startswith(pre + '.'):
            return f
    return 'other'
GEN = re.compile(r'(_apply|_def|\.mk|_mk|\.eq_\d+|_coe|_symm_apply|\.proof_\d+|_toFun|_eq_\d+)$')
c = Counter(); cd = Counter()
for deps in row_deps:
    for d in deps:
        if d in rests or d not in bank_rests:
            continue
        m, fl = info.get(d, ('?', ''))
        kind = 'theorem' if 't' in fl else ('unknown' if m == '?' else 'vocabulary(def/structure/class/instance)')
        c[('fam', fam(m))] += 1; c[('kind', kind)] += 1; c[('gen_suffix', bool(GEN.search(d)))] += 1
        c['slots'] += 1
for d in bank_rests:
    m, fl = info.get(d, ('?', ''))
    cd[('fam', fam(m))] += 1; cd[('kind', 'theorem' if 't' in fl else ('unknown' if m == '?' else 'vocab'))] += 1
out = {'bank_gold_slot_occurrences': c['slots'],
       'by_family_slots': {k[1]: [v, round(v / c['slots'], 4)] for k, v in c.items() if isinstance(k, tuple) and k[0] == 'fam'},
       'by_kind_slots': {k[1]: [v, round(v / c['slots'], 4)] for k, v in c.items() if isinstance(k, tuple) and k[0] == 'kind'},
       'generated_suffix_slots': {str(k[1]): v for k, v in c.items() if isinstance(k, tuple) and k[0] == 'gen_suffix'},
       'distinct_premises_by_family': {k[1]: v for k, v in cd.items() if k[0] == 'fam'},
       'distinct_premises_by_kind': {k[1]: v for k, v in cd.items() if k[0] == 'kind'}}
json.dump(out, open('/data/scmd/scratch/v5c-review/tmp/distractors/bank_kinds.json', 'w'), indent=1)
print(json.dumps(out, indent=1))
