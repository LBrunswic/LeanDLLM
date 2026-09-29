"""Per-row selection demand split by premise origin: proof-only slots that are core (Init/Std/Lean/Batteries)
vs library (mathlib/FLT). corpus_v5c."""
import json, sys, collections
import numpy as np
SH='/data/scmd/shards/corpus_v5c'; V=16384; OUT='/data/scmd/scratch/v5c-review/tmp/variety'
A=json.load(open(f'{SH}/atlas.json')); z=np.load(f'{SH}/atlas.npz'); MOD=A['tables']['module']
role=z['role']; N=len(role)
decls=open(f'{SH}/decls.txt',encoding='utf-8').read().split('\n')[:-1]
modid=z['module']; keys={(MOD[modid[i]], decls[i]):i for i in range(N)}
deps=[None]*N
with open('/data/scmd/data/v5c/deps_ilean_v5c.jsonl',encoding='utf-8') as fh:
    for line in fh:
        rec=json.loads(line)
        for d in rec.get('decls',()):
            i=keys.get((d.get('module') or rec.get('module'), d['full_name']))
            if i is not None: deps[i]=d['deps']
R=json.load(open(f'{OUT}/a06_roots.json'))
CORE={'Init','Std','Lean','Batteries'}
ta=np.memmap(f'{SH}/target.u16',dtype=np.uint16,mode='r'); to=np.fromfile(f'{SH}/target.off',dtype=np.int64)
pa=np.memmap(f'{SH}/proof.u16',dtype=np.uint16,mode='r'); po=np.fromfile(f'{SH}/proof.off',dtype=np.int64)
po_core=np.zeros(N,np.int32); po_lib=np.zeros(N,np.int32); tgt_slots=np.zeros(N,np.int32)
slot_core=np.zeros(N,np.int32)
for i in range(N):
    dl=deps[i]
    t=np.asarray(ta[to[i]:to[i+1]]); p=np.asarray(pa[po[i]:po[i+1]])
    ts=set((t[t>=V]-V).tolist()); ps=set((p[p>=V]-V).tolist())
    for j in ps-ts:
        if R.get(dl[j],'?') in CORE: po_core[i]+=1
        else: po_lib[i]+=1
    slot_core[i]=sum(1 for n in dl if R.get(n,'?') in CORE)
    tgt_slots[i]=len(ts)
np.savez(f'{OUT}/a11_sel.npz', po_core=po_core, po_lib=po_lib, tgt_slots=tgt_slots, slot_core=slot_core)
ROLE={5:'library',2:'solution_helper',1:'solution',3:'theorem_shim',4:'definition_support'}
for r in [0]+list(ROLE):
    b=np.ones(N,bool) if r==0 else role==r
    nm='ALL' if r==0 else ROLE[r]
    sel0=(po_lib[b]==0)
    print(f"{nm:20s} rows {b.sum():>7} | no library-lemma selection (0 non-core proof-only slots): {100*sel0.mean():6.2f}%  of which proof uses only core: {100*((po_lib[b]==0)&(po_core[b]>0)).mean():5.2f}%, nothing: {100*((po_lib[b]==0)&(po_core[b]==0)).mean():5.2f}% | library-lemma selection per row: mean {po_lib[b].mean():.2f} p50 {np.median(po_lib[b]):.0f} p90 {np.percentile(po_lib[b],90):.0f} | core share of all gold slots {slot_core[b].sum()/max(1,z['n_premises'][b].sum()):.3f}")
