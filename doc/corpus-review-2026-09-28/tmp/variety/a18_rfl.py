import json, sys, collections
import numpy as np
sys.path.insert(0, '/home/maxbrain/LeanDLLM/.claude/worktrees/v5c')
from scmd.tok.pure import PureTokenizer
from scmd.tok.codec import CODEC
SH='/data/scmd/shards/corpus_v5c'; V=16384; OUT='/data/scmd/scratch/v5c-review/tmp/variety'
z=np.load(f'{SH}/atlas.npz'); k3=np.load(f'{OUT}/a03_rowkeys.npz'); A=json.load(open(f'{SH}/atlas.json')); MOD=A['tables']['module']
role=z['role']; decls=open(f'{SH}/decls.txt',encoding='utf-8').read().split('\n')[:-1]
tok=PureTokenizer.from_artifact('ms16k')
def arr(k): return np.memmap(f'{SH}/{k}.u16',dtype=np.uint16,mode='r'), np.fromfile(f'{SH}/{k}.off',dtype=np.int64)
ta,to=arr('target'); pa,po=arr('proof'); pra,pro=arr('premise'); la,lo=arr('premise_len')
def dec(ids):
    parts=[]; run=[]
    for x in ids:
        x=int(x)
        if x>=V:
            if run: parts.append(tok.decode_codec(run)); run=[]
            parts.append(f'⟦P{x-V}⟧')
        else: run.append(x)
    if run: parts.append(tok.decode_codec(run))
    return CODEC.decode(''.join(parts))
deg=np.where((z['is_degenerate']==1)&(role==5))[0]
rng=np.random.default_rng(0)
for i in rng.choice(deg,3,replace=False):
    i=int(i)
    t=ta[to[i]:to[i+1]]; p=pa[po[i]:po[i+1]]
    lens=la[lo[i]:lo[i+1]]; start=pro[i]
    print('ROW',i,decls[i]); print('  TARGET:',dec(t)[:200]); print('  PROOF :',dec(p))
    # print the slot the proof points at
    j=[int(x)-V for x in p if x>=V]
    off=int(start)
    for s,L in enumerate(lens):
        if s in j: print(f'  SLOT P{s}:', tok.decode_codec([int(v) for v in pra[off:off+int(L)]])[:160])
        off+=int(L)
# shim example of truncated solution slot
