import collections, numpy as np, sys
sys.path.insert(0, '/home/maxbrain/LeanDLLM/.claude/worktrees/v5c')
from scmd.tok.pure import PureTokenizer
from scmd.tok.codec import CODEC
SH='/data/scmd/shards/corpus_v5c'; V=16384; OUT='/data/scmd/scratch/v5c-review/tmp/variety'
z=np.load(f'{SH}/atlas.npz'); k3=np.load(f'{OUT}/a03_rowkeys.npz'); role=z['role']
m=(z['n_prem_uses']==0)&(z['n_tactics']<=1)&(z['has_tactic_proof']==1)
idx=np.where(m)[0]; tk=k3['tpl_key'][idx]
c=collections.Counter(tk.tolist()); first={}
for i,x in zip(idx.tolist(), tk.tolist()): first.setdefault(x,i)
tok=PureTokenizer.from_artifact('ms16k')
pa=np.memmap(f'{SH}/proof.u16',dtype=np.uint16,mode='r'); po=np.fromfile(f'{SH}/proof.off',dtype=np.int64)
RS={5:'lib',2:'helper',1:'sol',3:'shim',4:'def'}
print('rows', len(idx))
for x,n in c.most_common(14):
    i=first[x]; mm=idx[tk==x]
    print(f'{n:>6} {dict((RS[a],b) for a,b in collections.Counter(role[mm].tolist()).most_common())} | {CODEC.decode(tok.decode_codec([int(v) for v in pa[po[i]:po[i+1]]]))[:60]!r}')
