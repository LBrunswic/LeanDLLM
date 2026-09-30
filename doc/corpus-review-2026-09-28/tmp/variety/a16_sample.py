"""N-dependence of the helper duplicate rate: [S41]'s 800-file pre-measurement vs full scale (corpus_v5c)."""
import collections, numpy as np
SH='/data/scmd/shards/corpus_v5c'; OUT='/data/scmd/scratch/v5c-review/tmp/variety'
z=np.load(f'{SH}/atlas.npz'); kk=np.load(f'{OUT}/a06_namekeys.npz')
role=z['role']; sk=z['solution_key']; stm=kk['stmtN']; prf=kk['proofN']
H=np.where(role==2)[0]
keys=np.unique(sk[H])
def rate(idx, key):
    c=collections.Counter(key[idx].tolist())
    return np.mean([c[x]>=2 for x in key[idx].tolist()])
def pair(idx):
    k=np.char.add(stm[idx], prf[idx]); c=collections.Counter(k.tolist())
    return np.mean([c[x]>=2 for x in k.tolist()])
print(f'helper rows {len(H)} in {len(keys)} solution files')
for nfiles in [800, 3000, 10000, len(keys)]:
    res=[]
    for seed in range(5 if nfiles<len(keys) else 1):
        rng=np.random.default_rng(seed)
        pick=set(rng.choice(keys, size=nfiles, replace=False).tolist())
        idx=H[np.isin(sk[H], list(pick))]
        res.append((len(idx), rate(idx,prf), rate(idx,stm), pair(idx)))
    a=np.array(res)
    print(f'  {nfiles:>6} files: rows {a[:,0].mean():9.0f} | helper rows in a duplicate PROOF class {100*a[:,1].mean():6.2f}% (sd {100*a[:,1].std():.2f}) | duplicate STATEMENT class {100*a[:,2].mean():6.2f}% | duplicate (statement,proof) pair {100*a[:,3].mean():6.2f}%')
