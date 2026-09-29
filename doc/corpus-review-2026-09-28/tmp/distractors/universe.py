"""The premise universe a corpus_v5c run would draw distractors from, built with the REPO's own passes
(`scmd.data.cli.premise_universe`, `_modules_of`, `scmd.data.premise.premise_rest(style=SOURCE)`) exactly
as `scmd.train.run.ShardSource.from_host` calls them, plus the build's bank and the per-row gold sets
(keyed (module, name), the build's key). Writes a pickle for the downstream analyses. No Lean."""
import json, pickle, re, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path.cwd()))
from scmd.data.cli import premise_universe, _modules_of
from scmd.data.premise import SOURCE, HYP, premise_rest
from scmd.lean.hypo import load_bank
from scmd.tok.corpus import load_deps_by_module

SH = Path('/data/scmd/shards/corpus_v5c')
RECORDS = Path('/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl')
DEPS = Path('/data/scmd/data/v5c/deps_ilean_v5c.jsonl')
BANK = Path('/data/scmd/data/v5c/bank_merged_v5c.jsonl')
OUT = Path('/data/scmd/scratch/v5c-review/tmp/distractors')
man = json.loads((SH / 'manifest.json').read_text())
assert man['corpus_id'].startswith('d8edcd7502f2560e')
import hashlib
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 24), b''):
            h.update(b)
    return h.hexdigest()
t0 = time.time()
assert sha(DEPS) == man['extra']['deps_sha'], 'deps drift'
assert sha(BANK) == man['extra']['hyp_bank_sha'], 'bank drift'
print('deps+bank sha ok', round(time.time()-t0,1), flush=True)
types, cited = premise_universe(RECORDS, DEPS)
print('types', len(types), 'cited', len(cited), round(time.time()-t0,1), flush=True)
rests = {}
bad = 0
for n, (pp, src) in types.items():
    try:
        rests[n] = premise_rest(n, pp, style=SOURCE, stmt_source=src)
    except ValueError:
        bad += 1
print('rests', len(rests), 'bad', bad, round(time.time()-t0,1), flush=True)
decls = [ln for ln in (SH / 'decls.txt').read_text(encoding='utf-8').split('\n') if ln]
assert len(decls) == man['n_examples']
module_of = _modules_of(RECORDS, set(rests) | set(decls))
print('module_of', len(module_of), round(time.time()-t0,1), flush=True)
bank = {n: r.hyp_type for n, r in load_bank(BANK).items()}
print('bank', len(bank), round(time.time()-t0,1), flush=True)
# per-row gold sets, the build's key
atlas = json.loads((SH / 'atlas.json').read_text())
z = np.load(SH / 'atlas.npz')
mods = atlas['tables']['module']
zmod = z['module']; znp = z['n_premises'].astype(int)
row_module = [mods[int(i)] for i in zmod]
dbk = load_deps_by_module(DEPS)
row_deps = []
miss = 0
for i, nm in enumerate(decls):
    d = dbk.get((row_module[i], nm))
    if d is None:
        miss += 1; d = ()
    row_deps.append(tuple(d))
print('row deps', len(row_deps), 'missing key', miss, round(time.time()-t0,1), flush=True)
n_match = sum(1 for i in range(len(decls)) if len(row_deps[i]) == int(znp[i]))
print('deps length == n_premises', n_match, 'of', len(decls), flush=True)
# bank-rendered gold rests
bank_rests = {}
for i in range(len(decls)):
    for d in row_deps[i]:
        if d not in types and d not in bank_rests and d in bank:
            bank_rests[d] = premise_rest(d, bank[d], style=HYP)
print('bank-rendered gold premises', len(bank_rests), round(time.time()-t0,1), flush=True)
pickle.dump({'types_keys': sorted(types), 'rests': rests, 'module_of': module_of, 'bank_rests': bank_rests,
             'row_deps': row_deps, 'row_module': row_module, 'decls': decls,
             'cited_counts': cited}, open(OUT / 'universe.pkl', 'wb'), protocol=5)
print('done', round(time.time()-t0,1))
