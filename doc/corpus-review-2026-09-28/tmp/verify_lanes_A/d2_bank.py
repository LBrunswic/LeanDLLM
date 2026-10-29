"""D2: bank-rendered gold share. (1) by name: dep has no record carrying pp_type (my r1 set);
(2) artifact check on a seeded sample of 30,000 slots: which rendering do the shard tokens equal?"""
import sys, pickle, json, collections, re
import numpy as np
sys.path.insert(0,'.'); sys.path.insert(0,'/home/maxbrain/LeanDLLM/.claude/worktrees/v5c')
from show import *
from scmd.tok.align import encode_continuation
from scmd.data.premise import SOURCE, HYP, premise_rest
A=pickle.load(open('r1_records.pkl','rb')); dn=A['dn']; dflag=A['dflag']; texts=A['texts']
first_pp={}
for o,nm in enumerate(dn):
    if dflag[o]&4: first_pp.setdefault(nm,o)
nid={n:i for i,n in enumerate(names)}
typed=np.zeros(len(names),bool)
for n in first_pp:
    if n in nid: typed[nid[n]]=True
bank={}
with open('/data/scmd/data/v5c/bank_merged_v5c.jsonl',encoding='utf-8') as fh:
    for line in fh:
        j=json.loads(line); bank[j.get('name') or j.get('full_name')]=j
k0=next(iter(bank.values())); print('bank entries',len(bank),'keys',sorted(k0.keys()))
isb=~typed[flat]
print('gold slots',len(flat),'bank-rendered (no pp record)',int(isb.sum()),f'{100*isb.mean():.2f}%','distinct bank premises cited',len(np.unique(flat[isb])))
# pointed-by-target / proof-only split
SH='/data/scmd/shards/corpus_v5c'
ta=np.memmap(f'{SH}/target.u16',dtype=np.uint16,mode='r'); to_=np.fromfile(f'{SH}/target.off',dtype=np.int64)
pa=np.memmap(f'{SH}/proof.u16',dtype=np.uint16,mode='r'); po_=np.fromfile(f'{SH}/proof.off',dtype=np.int64)
N=len(off)-1; tp=np.zeros(len(flat),bool); pp_=np.zeros(len(flat),bool)
for i in range(N):
    t=np.asarray(ta[to_[i]:to_[i+1]]); p=np.asarray(pa[po_[i]:po_[i+1]])
    for x in np.unique(t[t>=V]-V): tp[off[i]+x]=True
    for x in np.unique(p[p>=V]-V): pp_[off[i]+x]=True
po=pp_&~tp
print('bank among target-pointed',int((isb&tp).sum()),'| among proof-only',int((isb&po).sum()),'of',int(po.sum()),f'{100*(isb&po).sum()/po.sum():.2f}%')
np.savez('d2_slots.npz',isb=isb,tp=tp,po=po)
# artifact check
rng=np.random.default_rng(20260928); samp=rng.choice(len(flat),30000,replace=False)
row_of=np.searchsorted(off,samp,side='right')-1
agree=collections.Counter(); keyn=None
for s,i in zip(samp.tolist(),row_of.tolist()):
    j=s-off[i]; d=names[flat[s]]; sl=slots(i)[j].tolist()
    src=None; hyp=None
    if d in first_pp:
        pp,st=texts[first_pp[d]]; src=encode_continuation(tok,premise_rest(d,pp,style=SOURCE,stmt_source=st))[:248]
    b=bank.get(d)
    if b is not None:
        ty=b.get('hyp_type') or b.get('type') or b.get('rendered')
        try: hyp=encode_continuation(tok,premise_rest(d,ty,style=HYP))[:248]
        except Exception as e: hyp=None
    agree[('typed' if d in first_pp else 'untyped', 'shard==SOURCE' if src==sl else ('shard==BANK' if hyp==sl else 'neither'))]+=1
print(dict(agree))
