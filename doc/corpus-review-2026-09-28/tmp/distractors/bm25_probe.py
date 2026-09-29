"""PROBE, not the cache: what would corpus_v5c's `retrieval_hard` tier hold if its BM25 cache existed?
Same functions and parameters `_hard_lists` / `tools/measure/hard_negatives_build.py` use: index over
premise_text = name + SOURCE rest of the drawable universe, (k1, b) = (20.0, 1.0), query = the target's
own `target_text`, exclude [decl, *deps] (deps by the build's (module, name) key), k = 64. 300 targets."""
import json, pickle, re, sys, time
from collections import Counter
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path.cwd()))
from scmd.data.bm25 import Bm25Params, build_index, statement_terms
from scmd.data.build import target_text
t0 = time.time()
U = pickle.load(open('/data/scmd/scratch/v5c-review/tmp/distractors/universe.pkl', 'rb'))
rests, bank_rests, module_of, row_deps, row_module, decls = (U['rests'], U['bank_rests'], U['module_of'],
                                                              U['row_deps'], U['row_module'], U['decls'])
del U
R = np.load('/data/scmd/scratch/v5c-review/tmp/distractors/target_reveal_rows.npz')
z = np.load('/data/scmd/shards/corpus_v5c/atlas.npz'); role = z['role'].astype(int)
ords = None
rng = np.random.default_rng(20260930)
cand = np.flatnonzero((R['P'] - R['B']) > 0)
sample = sorted(int(x) for x in rng.choice(cand, size=300, replace=False))
# each sampled row's own record, by declaration ordinal (the build's join)
from scmd.data.shard import ShardReader
reader = ShardReader('/data/scmd/shards/corpus_v5c', check_geometry=False)
ords = reader.decl_ords()
want = {int(ords[i]): i for i in sample}
rec = {}
o = 0
with open('/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl', encoding='utf-8') as fh:
    for line in fh:
        for d in json.loads(line).get('decls') or ():
            if o in want:
                rec[want[o]] = d
            o += 1
print('records joined', len(rec), round(time.time() - t0, 1), flush=True)
ix = build_index({n: n + r for n, r in rests.items()}, params=Bm25Params(k1=20.0, b=1.0))
print('index', ix.as_dict(), round(time.time() - t0, 1), flush=True)
HYPFORM = re.compile(r'^ : (?:∀ |[({\[⦃][^)}\]⦄]*[)}\]⦄] → )|Type u_\d|Sort u_\d|nat_lit|\binst : |\bself : ')
def lib(n):
    m = module_of.get(n, '')
    return ('p2m' if m.startswith('P2M.') else 'mathlib' if m.startswith('Mathlib.') else
            'flt_def' if m.startswith('Definitions.') else 'flt_thm' if m.startswith('Theorems.') else 'other')
c = Counter(); gap_gold = []; gap_hard = []; hard_len = []; gold_len = []
for i in sample:
    q = statement_terms(target_text(rec[i]))
    deps = row_deps[i]
    s = ix.score_all(q)
    hard = ix.top(q, 64, exclude=[decls[i], *deps], scores=s)
    names = [n for n, _ in hard]
    c['targets'] += 1; c['hard'] += len(names)
    c['gold_in_hard'] += len(set(names) & set(deps))
    for n in names:
        l = lib(n); c['hard|' + l] += 1
        c['hard|foreign_p2m'] += (l == 'p2m' and module_of.get(n) != row_module[i])
        c['hard|same_module'] += module_of.get(n) == row_module[i]
        c['hard|hypform'] += bool(HYPFORM.search(rests[n]))
        hard_len.append(len(rests[n]))
    gs = [ix.index_of[d] for d in deps if d in ix.index_of]
    c['gold_in_index'] += len(gs); c['gold_total'] += len(deps)
    if gs:
        gap_gold.append(float(np.mean(s[gs])))
        gap_hard.append(float(np.mean([sc for _, sc in hard[:16]])))
        gold_len += [len(rests[d]) for d in deps if d in rests]
res = {'targets': c['targets'], 'gold_in_hard_negatives': c['gold_in_hard'],
       'hard_library_mix': {k[5:]: round(v / c['hard'], 4) for k, v in c.items() if k.startswith('hard|') and k[5:] in ('p2m', 'mathlib', 'flt_def', 'flt_thm', 'other')},
       'hard_foreign_p2m_frac': round(c['hard|foreign_p2m'] / c['hard'], 4),
       'hard_same_module_frac': round(c['hard|same_module'] / c['hard'], 4),
       'hard_hypform_frac': round(c['hard|hypform'] / c['hard'], 4),
       'gold_in_index_frac (source-rendered gold; bank gold is never indexed)': round(c['gold_in_index'] / c['gold_total'], 4),
       'mean_score_gold': round(float(np.mean(gap_gold)), 4), 'mean_score_top16_hard': round(float(np.mean(gap_hard)), 4),
       'discriminability_gap(gold - hard)': round(float(np.mean(gap_gold) - np.mean(gap_hard)), 4),
       'median_rest_chars_hard': float(np.median(hard_len)), 'median_rest_chars_gold_source': float(np.median(gold_len)),
       'wall_s': round(time.time() - t0, 1)}
json.dump(res, open('/data/scmd/scratch/v5c-review/tmp/distractors/bm25_probe.json', 'w'), indent=1)
print(json.dumps(res, indent=1))
