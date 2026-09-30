import json, sys, collections
import numpy as np
sys.path.insert(0, '/home/maxbrain/LeanDLLM/.claude/worktrees/v5c')
from scmd.tok.pure import PureTokenizer
from scmd.tok.codec import CODEC
SH='/data/scmd/shards/corpus_v5c'; V=16384; OUT='/data/scmd/scratch/v5c-review/tmp/variety'
z=np.load(f'{SH}/atlas.npz'); kk=np.load(f'{OUT}/a06_namekeys.npz'); A=json.load(open(f'{SH}/atlas.json')); SK=A['tables']['solution_key']
role=z['role']; decls=open(f'{SH}/decls.txt',encoding='utf-8').read().split('\n')[:-1]
stm=kk['stmtN']; prf=kk['proofN']; sk=z['solution_key']
H=np.where(role==2)[0]
c=collections.Counter(stm[H].tolist())
tok=PureTokenizer.from_artifact('ms16k')
def arr(k): return np.memmap(f'{SH}/{k}.u16',dtype=np.uint16,mode='r'), np.fromfile(f'{SH}/{k}.off',dtype=np.int64)
ta,to=arr('target'); pa,po=arr('proof')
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
for key,n in c.most_common(2):
    idx=[i for i in H if stm[i]==key]
    pc=collections.Counter(prf[idx].tolist())
    print(f'== class of {n} helper rows over {len(set(sk[idx].tolist()))} solution files; distinct proofs {len(pc)}; largest identical-proof subgroup {pc.most_common(1)[0][1]}')
    for i in idx[:3]:
        print('  ', decls[i]); print('     T:', dec(ta[to[i]:to[i+1]])[-120:]); print('     P:', dec(pa[po[i]:po[i+1]])[:160].replace('\n',' / '))
