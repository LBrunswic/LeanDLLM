"""Is a gold slot's token sequence in the shard IDENTICAL to what the distractor path would produce for the
same premise? Distractor path: `encode_continuation(tok, premise_rest(style=SOURCE))[:lp-name_lp]`
(build_slot_tokens / from_host). Bank-rendered gold has no distractor twin and is counted apart."""
import json, pickle, sys
from collections import Counter
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path.cwd()))
from scmd.data.shard import ShardReader
from scmd.tok.hf import LeanTokenizer
from scmd.tok.align import encode_continuation
U = pickle.load(open('/data/scmd/scratch/v5c-review/tmp/distractors/universe.pkl', 'rb'))
rests, bank_rests, row_deps = U['rests'], U['bank_rests'], U['row_deps']
del U
reader = ShardReader('/data/scmd/shards/corpus_v5c', check_geometry=False)
G = reader.manifest.geometry; B = G.lp - G.name_lp
tok = LeanTokenizer.from_artifact('ms16k')
rng = np.random.default_rng(20261001)
rows = sorted(int(x) for x in rng.choice(len(row_deps), size=3000, replace=False))
c = Counter(); bad = []
from scmd.data.premise import HYP, premise_rest
for i in rows:
    ex = reader.example(i)
    for j, d in enumerate(row_deps[i]):
        got = [int(t) for t in ex['premises'][j]]
        if d in rests:
            want = encode_continuation(tok, rests[d])[:B]
            c['source'] += 1; c['source_identical'] += got == want
            if got != want and len(bad) < 5:
                bad.append((i, d))
        else:
            want = encode_continuation(tok, bank_rests[d])[:B]
            c['bank'] += 1; c['bank_identical_to_HYP_render'] += got == want
res = dict(c); res['mismatch_examples'] = bad
print(res)
json.dump(res, open('/data/scmd/scratch/v5c-review/tmp/distractors/render_parity.json', 'w'), indent=1)
