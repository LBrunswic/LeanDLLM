import json, sys, collections
import numpy as np
sys.path.insert(0, '/home/maxbrain/LeanDLLM/.claude/worktrees/v5c')
from scmd.tok.pure import PureTokenizer
from scmd.tok.codec import CODEC
SH='/data/scmd/shards/corpus_v5c'; V=16384; OUT='/data/scmd/scratch/v5c-review/tmp/variety'
z=np.load(f'{SH}/atlas.npz'); k=np.load(f'{OUT}/a03_rowkeys.npz')
role=z['role']; N=len(role)
ROLE={5:'lib',2:'helper',1:'sol',3:'shim',4:'def'}
tok=PureTokenizer.from_artifact('ms16k')
pa=np.memmap(f'{SH}/proof.u16',dtype=np.uint16,mode='r'); po=np.fromfile(f'{SH}/proof.off',dtype=np.int64)
ta=np.memmap(f'{SH}/target.u16',dtype=np.uint16,mode='r'); to=np.fromfile(f'{SH}/target.off',dtype=np.int64)
def decode(ids, abstract=False):
    parts=[]; run=[]
    for x in ids:
        x=int(x)
        if x>=V:
            if run: parts.append(tok.decode_codec(run)); run=[]
            parts.append('⟦P⟧' if abstract else f'⟦P{x-V}⟧')
        else: run.append(x)
    if run: parts.append(tok.decode_codec(run))
    return CODEC.decode(''.join(parts))
tk=k['tpl_key']; sk=k['stmt_key']
ct=collections.Counter(tk.tolist())
first={}
for i,x in enumerate(tk.tolist()):
    if x not in first: first[x]=i
print('== top 40 proof templates (pointers abstracted)')
tot=0
for key,c in ct.most_common(40):
    i=first[key]; m=tk==key
    rc=collections.Counter(role[m].tolist())
    tot+=c
    print(f"{c:>7} {100*c/N:5.2f}%  cum {100*tot/N:5.2f}%  roles {dict((ROLE[a],b) for a,b in rc.most_common())}  | {decode(pa[po[i]:po[i+1]],True)[:110]!r}")
# statement classes
cs=collections.Counter(sk.tolist())
firsts={}
for i,x in enumerate(sk.tolist()):
    if x not in firsts: firsts[x]=i
print('\n== top 25 statement classes (name stripped)')
for key,c in cs.most_common(25):
    i=firsts[key]; m=sk==key
    rc=collections.Counter(role[m].tolist())
    print(f"{c:>6} roles {dict((ROLE[a],b) for a,b in rc.most_common())} | {decode(ta[to[i]:to[i+1]])[:150]!r}")
