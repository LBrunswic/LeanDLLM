"""verify_lanes_A r3: TEXT-level statement/proof keys, an instrument independent of variety's a03/a06.
Decode each row's target and proof with PureTokenizer (runs + one CODEC.decode, per CONTEXT), put a
marker per pointer, strip the target's own name as the exact string `decls[i] + ' '` (not a token
heuristic), substitute every pointer by the NAME of deps[j] (deps joined via prov -> record line ->
(module, full_name), r2), hash. Also keep a raw-proof-text key (pointers -> names) for V2."""
import sys, time, hashlib, re, pickle
import numpy as np
sys.path.insert(0,'/home/maxbrain/LeanDLLM/.claude/worktrees/v5c')
from scmd.tok.pure import PureTokenizer
from scmd.tok.codec import CODEC
t0=time.time(); SH='/data/scmd/shards/corpus_v5c'; V=16384
tok=PureTokenizer.from_artifact('ms16k'); inv=tok._inv; rep=tok.replacement
decls=open(f'{SH}/decls.txt',encoding='utf-8').read().split('\n')[:-1]; N=len(decls)
r=dict(np.load('r2_rows.npz')); off=r['dep_off']; flat=r['dep_flat']; TP=r['tptr'].tolist(); PP=r['pptr'].tolist()
names=pickle.load(open('r0_deps.pkl','rb'))['names']
def arr(k): return np.memmap(f'{SH}/{k}.u16',dtype=np.uint16,mode='r'), np.fromfile(f'{SH}/{k}.off',dtype=np.int64)
ta,to=arr('target'); pa,po=arr('proof')
MK=re.compile('⟦P(\\d+)⟧')
def text(ids):
    ids=ids.tolist(); parts=[]; run=[]
    for x in ids:
        if x>=V:
            if run: parts.append(''.join(inv[y] for y in run).replace(rep,' ')); run=[]
            parts.append(f'⟦P{x-V}⟧')
        else: run.append(x)
    if run: parts.append(''.join(inv[y] for y in run).replace(rep,' '))
    return CODEC.decode(''.join(parts))
stmt=np.empty(N,dtype='S12'); prf=np.empty(N,dtype='S12'); strip_ok=np.zeros(N,bool); nmk_bad=0
lead=np.zeros(N,np.int8)
for i in range(N):
    dl=flat[off[i]:off[i+1]].tolist()
    sub=lambda m: '\x00'+names[dl[int(m.group(1))]]+'\x00'
    t=text(np.asarray(ta[to[i]:to[i+1]])); p=text(np.asarray(pa[po[i]:po[i+1]]))
    t0s=t
    if t.startswith(' '): t=t[1:]; lead[i]=1
    nm=decls[i]
    if t==nm: rest=''; strip_ok[i]=True
    elif t.startswith(nm+' '): rest=t[len(nm)+1:]; strip_ok[i]=True
    else: rest=t
    if len(MK.findall(t0s))!=TP[i] or len(MK.findall(p))!=PP[i]: nmk_bad+=1
    stmt[i]=hashlib.blake2b(MK.sub(sub,rest).encode(),digest_size=12).digest()
    prf[i]=hashlib.blake2b(MK.sub(sub,p).encode(),digest_size=12).digest()
    if i%100000==0: print(i,round(time.time()-t0,1),file=sys.stderr,flush=True)
print('rows',N,'own-name strip exact on',int(strip_ok.sum()),'| marker-count mismatches',nmk_bad,'| leading space',int(lead.sum()),round(time.time()-t0,1),file=sys.stderr)
np.savez('r3_keys.npz',stmt=stmt,prf=prf,strip_ok=strip_ok)
