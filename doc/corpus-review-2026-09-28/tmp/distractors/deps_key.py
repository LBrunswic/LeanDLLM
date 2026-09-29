"""`ShardSource.from_host` fills each row's gold list from `scmd.tok.corpus.load_deps` (name-keyed, last
record wins); the v5c build used `load_deps_by_module` ((module, name)). Count the rows where the two differ,
split by what `assemble` would do: a length mismatch raises CorpusDriftError; an equal length with different
names passes the only check (`assemble.py:183`) and mislabels silently."""
import json, pickle, sys
from collections import Counter
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path.cwd()))
from scmd.tok.corpus import load_deps
U = pickle.load(open('/data/scmd/scratch/v5c-review/tmp/distractors/universe.pkl', 'rb'))
row_deps, decls = U['row_deps'], U['decls']
del U
byname = load_deps('/data/scmd/data/v5c/deps_ilean_v5c.jsonl')
z = np.load('/data/scmd/shards/corpus_v5c/atlas.npz'); role = z['role'].astype(int)
ROLE = {1: 'solution', 2: 'solution_helper', 3: 'theorem_shim', 4: 'definition_support', 5: 'library'}
c = Counter(); ex = []
for i, nm in enumerate(decls):
    own = tuple(row_deps[i]); got = tuple(byname.get(nm, ()))
    if own == got:
        c['same'] += 1; continue
    if len(own) != len(got):
        c['len_differs->CorpusDriftError'] += 1; c['len|' + ROLE[role[i]]] += 1
    else:
        c['same_len_diff_names->silent'] += 1; c['silent|' + ROLE[role[i]]] += 1
        if set(own) == set(got):
            c['silent_same_set_reordered'] += 1
        else:
            # a TRUE gold premise absent from the live list is not banned: a distractor may repeat it
            c['silent_true_gold_unbanned_rows'] += 1
            c['silent_true_gold_unbanned_names'] += len(set(own) - set(got))
        if len(ex) < 5:
            ex.append({'row': i, 'decl': nm, 'own': own[:6], 'live': got[:6]})
res = {'rows': len(decls), **dict(c), 'examples': ex}
json.dump(res, open('/data/scmd/scratch/v5c-review/tmp/distractors/deps_key.json', 'w'), indent=1, default=list)
print(json.dumps(res, indent=1, default=list))
