import json, collections, numpy as np
SH='/data/scmd/shards/corpus_v5c'; V=16384; OUT='/data/scmd/scratch/v5c-review/tmp/variety'
A=json.load(open(f'{SH}/atlas.json')); z=np.load(f'{SH}/atlas.npz'); MOD=A['tables']['module']
role=z['role']; N=len(role); RS={5:'lib',2:'helper',1:'sol',3:'shim',4:'def'}
pa=np.memmap(f'{SH}/proof.u16',dtype=np.uint16,mode='r'); po=np.fromfile(f'{SH}/proof.off',dtype=np.int64)
plen=np.diff(po)
one=np.where(plen<=2)[0]
onep=[i for i in one if (np.asarray(pa[po[i]:po[i+1]])>=V).sum()==1 and all((int(x)>=V) or (int(x)<V) for x in pa[po[i]:po[i+1]])]
print('proof is exactly ONE token:', len(one), '; of which one pointer:', len(onep))
decls=open(f'{SH}/decls.txt',encoding='utf-8').read().split('\n')[:-1]
modid=z['module']; want={(MOD[modid[i]], decls[i]):i for i in onep}
tgt={}
with open('/data/scmd/data/v5c/deps_ilean_v5c.jsonl',encoding='utf-8') as fh:
    for line in fh:
        rec=json.loads(line)
        for d in rec.get('decls',()):
            i=want.get((d.get('module') or rec.get('module'), d['full_name']))
            if i is not None: tgt[i]=d["deps"][[int(x) for x in pa[po[i]:po[i+1]] if int(x)>=V][0]-V]
c=collections.Counter(tgt.values())
print('pointed constant, top:', c.most_common(8))
alias=[i for i in onep if tgt[i] not in ('rfl','Iff.rfl','HEq.rfl','trivial','True.intro')]
print('single-pointer proofs that are NOT a rfl-like closer (term aliases, `:= foo`):', len(alias), dict(collections.Counter(RS[role[i]] for i in alias).most_common()))
rf=[i for i in onep if tgt[i] in ('rfl','Iff.rfl','HEq.rfl')]
print('single-pointer rfl-like:', len(rf), dict(collections.Counter(RS[role[i]] for i in rf).most_common()))
# no pointer, <=1 tactic, tactic proof -> single automation/closing call with nothing selected
npu=z['n_prem_uses']; nt=z['n_tactics']; tac=z['has_tactic_proof']
m=(npu==0)&(nt<=1)&(tac==1)
print('tactic proof, <=1 tactic span, no pointer:', int(m.sum()), {RS[r]: int((m&(role==r)).sum()) for r in RS})
