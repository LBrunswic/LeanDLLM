"""V-ba s3: corpus_v5c side for the matched rows, read from the shard arrays directly (numpy over
premise.off / premise_len.off / premise_len.u16 / premise.u16 / proof.off), plus the deps list from
/data/scmd/data/v5c/deps_ilean_v5c.jsonl keyed (module, full_name) (CONTEXT.md "Deps").
Not the review's per-row pickles. For a seeded sample of matched OK rows the gold slot texts are
decoded with the ms16k PureTokenizer (slot rests carry no pointers, CONTEXT.md).
Writes out/v5c.pkl."""
import json, pickle, hashlib, random, sys, collections, time
import numpy as np

V5C = '/data/scmd/shards/corpus_v5c'
OUT = '/data/scmd/scratch/v5d/ml-review/verify/V-ba/out'
SEED, NSAMPLE = 20261003, 6000
t0 = time.time()


def log(*a):
    print(f'[{time.time() - t0:7.1f}s]', *a, flush=True)


M = pickle.load(open(f'{OUT}/match.pkl', 'rb'))
pairs, rows = M['pairs'], M['rows']
v5c_module, v5c_decls, v5c_kw = M['v5c_module'], M['v5c_decls'], M['v5c_keyword']
need = {}  # (module, full_name) -> v5c row
for ci, di in pairs:
    need[(v5c_module[ci], v5c_decls[ci])] = ci
deps = {}
for line in open('/data/scmd/data/v5c/deps_ilean_v5c.jsonl'):
    o = json.loads(line)
    if not o['module'].startswith('Mathlib'):
        continue
    for d in o['decls']:
        k = (d['module'], d['full_name'])
        if k in need:
            deps[need[k]] = d['deps']
log('deps found for', len(deps), 'of', len(need))

po = np.fromfile(f'{V5C}/premise.off', dtype=np.int64)
plo = np.fromfile(f'{V5C}/premise_len.off', dtype=np.int64)
pl = np.memmap(f'{V5C}/premise_len.u16', dtype=np.uint16, mode='r')
pr = np.memmap(f'{V5C}/premise.u16', dtype=np.uint16, mode='r')
proo = np.fromfile(f'{V5C}/proof.off', dtype=np.int64)
to = np.fromfile(f'{V5C}/target.off', dtype=np.int64)

out = {}
mism = 0
for ci, di in pairs:
    lens = pl[plo[ci]:plo[ci + 1]].astype(np.int64)
    prem = pr[po[ci]:po[ci + 1]]
    assert int(lens.sum()) == len(prem)
    at = 0; hs = []; ls = []
    for ln in lens.tolist():
        b = prem[at:at + ln].tobytes(); at += ln
        hs.append(hashlib.blake2b(b, digest_size=8).digest()); ls.append(ln)
    dp = deps.get(ci)
    if dp is None or len(dp) != len(hs):
        mism += 1
    out[ci] = {'deps': dp, 'slot_hash': hs, 'slot_len': ls,
               'proof_tokens': int(proo[ci + 1] - proo[ci]), 'target_tokens': int(to[ci + 1] - to[ci])}
log('rows', len(out), 'deps/slot count mismatches', mism)

# seeded sample of matched pairs whose v5d text row is ok
ok_pairs = [(c, d) for c, d in pairs if rows[d][4] == 'ok']
rng = random.Random(SEED)
sample = sorted(rng.sample(ok_pairs, NSAMPLE), key=lambda p: p[1])
sys.path.insert(0, '/home/maxbrain/LeanDLLM/.claude/worktrees/v5c')
from scmd.tok.pure import PureTokenizer
tok = PureTokenizer.from_artifact('ms16k')
dec = {}
for ci, di in sample:
    lens = pl[plo[ci]:plo[ci + 1]].astype(np.int64)
    prem = pr[po[ci]:po[ci + 1]]
    at = 0; ts = []
    for ln in lens.tolist():
        ts.append(tok.decode([int(x) for x in prem[at:at + ln]])); at += ln
    dec[ci] = ts
log('decoded sample', len(dec))
pickle.dump({'v5c': out, 'sample': sample, 'slot_text_sample': dec, 'ok_pairs_n': len(ok_pairs)},
            open(f'{OUT}/v5c.pkl', 'wb'))
log('done')
