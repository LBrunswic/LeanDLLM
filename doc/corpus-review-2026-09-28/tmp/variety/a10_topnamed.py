import json, sys, collections
import numpy as np
sys.path.insert(0, '/home/maxbrain/LeanDLLM/.claude/worktrees/v5c')
from scmd.tok.pure import PureTokenizer
from scmd.tok.codec import CODEC
SH='/data/scmd/shards/corpus_v5c'; V=16384; OUT='/data/scmd/scratch/v5c-review/tmp/variety'
z=np.load(f'{SH}/atlas.npz'); kk=np.load(f'{OUT}/a06_namekeys.npz'); k3=np.load(f'{OUT}/a03_rowkeys.npz')
role=z['role']; N=len(role); RS={5:'lib',2:'helper',1:'sol',3:'shim',4:'def'}
tok=PureTokenizer.from_artifact('ms16k')
pa=np.memmap(f'{SH}/proof.u16',dtype=np.uint16,mode='r'); po=np.fromfile(f'{SH}/proof.off',dtype=np.int64)
# need names: re-join deps for the few rows we print
A=json.load(open(f'{SH}/atlas.json')); MOD=A['tables']['module']
decls=open(f'{SH}/decls.txt',encoding='utf-8').read().split('\n')[:-1]
pk=kk['proofN']; c=collections.Counter(pk.tolist())
first={}
for i,x in enumerate(pk.tolist()):
    if x not in first: first[x]=i
want={first[x]:x for x,_ in c.most_common(45)}
need={(MOD[z['module'][i]], decls[i]):i for i in want}
deps={}
with open('/data/scmd/data/v5c/deps_ilean_v5c.jsonl',encoding='utf-8') as fh:
    for line in fh:
        rec=json.loads(line)
        for d in rec.get('decls',()):
            key=(d.get('module') or rec.get('module'), d['full_name'])
            if key in need: deps[need[key]]=d['deps']
def decode(ids, dl):
    parts=[]; run=[]
    for x in ids:
        x=int(x)
        if x>=V:
            if run: parts.append(tok.decode_codec(run)); run=[]
            parts.append(f'⟦{dl[x-V]}⟧')
        else: run.append(x)
    if run: parts.append(tok.decode_codec(run))
    return CODEC.decode(''.join(parts))
tot=0
for x,n in c.most_common(45):
    i=first[x]; m=pk==x; rc=collections.Counter(role[m].tolist()); tot+=n
    print(f"{n:>6} {100*n/N:5.2f}% cum {100*tot/N:5.2f}% {dict((RS[a],b) for a,b in rc.most_common())} | {decode(pa[po[i]:po[i+1]], deps[i])[:100]!r}")
# degenerate rows: which proofs
deg=np.where(z['is_degenerate']==1)[0]
cd=collections.Counter(pk[deg].tolist())
print('\nis_degenerate rows', len(deg), 'distinct name-canonical proofs', len(cd), 'top classes cover', [n for _,n in cd.most_common(5)])
