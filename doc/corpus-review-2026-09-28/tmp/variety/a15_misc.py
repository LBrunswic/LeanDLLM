import json, sys, collections
import numpy as np
sys.path.insert(0, '/home/maxbrain/LeanDLLM/.claude/worktrees/v5c')
from scmd.tok.pure import PureTokenizer
from scmd.tok.codec import CODEC
SH='/data/scmd/shards/corpus_v5c'; V=16384; OUT='/data/scmd/scratch/v5c-review/tmp/variety'
z=np.load(f'{SH}/atlas.npz'); k3=np.load(f'{OUT}/a03_rowkeys.npz'); kk=np.load(f'{OUT}/a06_namekeys.npz')
role=z['role']; N=len(role); ROLE={5:'library',2:'solution_helper',1:'solution',3:'theorem_shim',4:'definition_support'}
RS={5:'lib',2:'helper',1:'sol',3:'shim',4:'def'}
nl=k3['name_len'].astype(np.int64); tl=z['target_len'].astype(np.int64)
print('== leading-name tokens in the TARGET')
for r in ROLE:
    b=role==r
    print(f'  {ROLE[r]:20s} name tokens mean {nl[b].mean():6.2f} p50 {np.median(nl[b]):4.0f} p90 {np.percentile(nl[b],90):4.0f} | share of target tokens {nl[b].sum()/tl[b].sum():.3f}')
print(f'  ALL name share of target tokens {nl.sum()/tl.sum():.3f}')
tok=PureTokenizer.from_artifact('ms16k')
pa=np.memmap(f'{SH}/proof.u16',dtype=np.uint16,mode='r'); po=np.fromfile(f'{SH}/proof.off',dtype=np.int64)
def decode(ids):
    parts=[]; run=[]
    for x in ids:
        x=int(x)
        if x>=V:
            if run: parts.append(tok.decode_codec(run)); run=[]
            parts.append('⟦P⟧')
        else: run.append(x)
    if run: parts.append(tok.decode_codec(run))
    return CODEC.decode(''.join(parts))
zg=np.where(z['n_premises']==0)[0]
print('\n== zero-gold rows', len(zg), dict((RS[a],b) for a,b in collections.Counter(role[zg].tolist()).most_common()))
tk=k3['tpl_key'][zg]; c=collections.Counter(tk.tolist()); first={}
for i,x in zip(zg.tolist(), tk.tolist()):
    first.setdefault(x,i)
for x,n in c.most_common(15):
    i=first[x]; m=zg[tk==x]
    print(f'  {n:>5} {dict((RS[a],b) for a,b in collections.Counter(role[m].tolist()).most_common())} | {decode(pa[po[i]:po[i+1]])[:90]!r}')
# helpers in zero-gold: keyword
KW=json.load(open(f'{SH}/atlas.json'))['tables']['keyword']
print('  zero-gold keywords:', dict(collections.Counter(KW[x] for x in z['keyword'][zg].tolist())))
