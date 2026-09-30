"""What `ShardSource.from_host` would do with BM25 hard negatives for shard corpus_v5c, using the repo's own
`load_hard_negatives` and `drop_undrawable_hard` against the v5c drawable universe (universe.pkl)."""
import json, pickle, sys, time
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from scmd.common.paths import load_host_config
from scmd.data.inputs import load_hard_negatives, hard_negatives_path
from scmd.train.run import drop_undrawable_hard, RunError, HARD_UNDRAWABLE_MAX
t0 = time.time()
cfg = load_host_config()
print('path for corpus_v5c:', hard_negatives_path(cfg.data_root, shard='corpus_v5c'))
hard, why = load_hard_negatives(cfg.data_root, shard='corpus_v5c')
print('provenance:', why[:400])
U = pickle.load(open('/data/scmd/scratch/v5c-review/tmp/distractors/universe.pkl', 'rb'))
drawable = set(U['rests'])
decls = set(U['decls'])
total = sum(len(v) for v in hard.values())
kept = sum(1 for v in hard.values() for n in v if n in drawable)
covered = sum(1 for d in decls if d in hard)
res = {'provenance': why, 'lists': len(hard), 'entries': total, 'entries_drawable_in_v5c': kept,
       'undrawable_frac': round(1 - kept / total, 6), 'bound': HARD_UNDRAWABLE_MAX,
       'v5c_decl_names_with_a_list': covered, 'v5c_decl_names': len(decls)}
try:
    _, info = drop_undrawable_hard(hard, drawable, shard='corpus_v5c')
    res['drop_undrawable_hard'] = info
except RunError as e:
    res['drop_undrawable_hard'] = 'RunError: ' + str(e)[:300]
json.dump(res, open('/data/scmd/scratch/v5c-review/tmp/distractors/hard_fallback.json', 'w'), indent=1)
print(json.dumps(res, indent=1), round(time.time() - t0, 1))
