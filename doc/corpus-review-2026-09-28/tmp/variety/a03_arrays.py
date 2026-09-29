"""Variety lane, pass 3: templates, duplicate statements and pointer structure from the shard arrays.

Reads target/proof/premise_len offsets+arrays by memmap (corpus_v5c), no decode except for the
top templates. Pointers are ids >= V; a proof TEMPLATE abstracts every pointer to one symbol.
"""
import json, sys, time, hashlib, collections
import numpy as np
sys.path.insert(0, '/home/maxbrain/LeanDLLM/.claude/worktrees/v5c')
from scmd.tok.pure import PureTokenizer
from scmd.tok.codec import CODEC
SH='/data/scmd/shards/corpus_v5c'; V=16384
OUT='/data/scmd/scratch/v5c-review/tmp/variety'
t0=time.time()
A=json.load(open(f'{SH}/atlas.json')); z=np.load(f'{SH}/atlas.npz')
role=z['role']; N=len(role)
ROLE={5:'library',2:'solution_helper',1:'solution',3:'theorem_shim',4:'definition_support'}
def arr(k):
    return np.memmap(f'{SH}/{k}.u16',dtype=np.uint16,mode='r'), np.fromfile(f'{SH}/{k}.off',dtype=np.int64)
ta,to=arr('target'); pa,po=arr('proof'); la,lo=arr('premise_len')
assert len(to)==N+1 and len(po)==N+1 and len(lo)==N+1
tok=PureTokenizer.from_artifact('ms16k')
starts_word=np.zeros(V,bool)
for i in range(V):
    s=tok.id_to_token(i) or ''
    starts_word[i]= s.startswith('▁') 
def decode(ids):
    parts=[]; run=[]
    for x in ids:
        x=int(x)
        if x>=V:
            if run: parts.append(tok.decode_codec(run)); run=[]
            parts.append(f'⟦P{x-V}⟧')
        else: run.append(x)
    if run: parts.append(tok.decode_codec(run))
    return CODEC.decode(''.join(parts))
def decode_tpl(ids):
    parts=[]; run=[]
    for x in ids:
        x=int(x)
        if x>=V:
            if run: parts.append(tok.decode_codec(run)); run=[]
            parts.append('⟦P⟧')
        else: run.append(x)
    if run: parts.append(tok.decode_codec(run))
    return CODEC.decode(''.join(parts))
# ---- per row
tpl_key=np.empty(N,dtype='U32'); exact_key=np.empty(N,dtype='U32'); stmt_key=np.empty(N,dtype='U32')
n_tptr=np.zeros(N,np.int32); n_pptr_distinct=np.zeros(N,np.int32); n_proof_only=np.zeros(N,np.int32)
n_both=np.zeros(N,np.int32); n_target_only=np.zeros(N,np.int32); n_unpointed=np.zeros(N,np.int32)
n_slots=np.diff(lo).astype(np.int32)
name_len=np.zeros(N,np.int32)
PTR=np.uint16(V)
for i in range(N):
    p=np.asarray(pa[po[i]:po[i+1]]); t=np.asarray(ta[to[i]:to[i+1]])
    pm=p>=V; tm=t>=V
    pt=p.copy(); pt[pm]=V
    tpl_key[i]=hashlib.blake2b(pt.tobytes(),digest_size=12).hexdigest()
    exact_key[i]=hashlib.blake2b(p.tobytes(),digest_size=12).hexdigest()
    # strip the leading name: token 0 starts the name; name ends before next word-start or pointer
    k=1
    while k<len(t) and t[k]<V and not starts_word[t[k]]:
        k+=1
    name_len[i]=k
    stmt_key[i]=hashlib.blake2b(t[k:].tobytes(),digest_size=12).hexdigest()
    ps=set((p[pm]-V).tolist()); ts=set((t[tm]-V).tolist())
    n_tptr[i]=len(ts); n_pptr_distinct[i]=len(ps)
    n_both[i]=len(ps&ts); n_proof_only[i]=len(ps-ts); n_target_only[i]=len(ts-ps)
    n_unpointed[i]=n_slots[i]-len(ps|ts)
    if i%200000==0: print(i, round(time.time()-t0,1), file=sys.stderr)
np.savez(f'{OUT}/a03_rowkeys.npz', tpl_key=tpl_key, exact_key=exact_key, stmt_key=stmt_key,
         n_tptr=n_tptr, n_pptr_distinct=n_pptr_distinct, n_proof_only=n_proof_only, n_both=n_both,
         n_target_only=n_target_only, n_unpointed=n_unpointed, n_slots=n_slots, name_len=name_len)
print('arrays done', round(time.time()-t0,1), file=sys.stderr)
