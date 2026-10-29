import json, collections, numpy as np
SH='/data/scmd/shards/corpus_v5c'; OUT='/data/scmd/scratch/v5c-review/tmp/variety'
z=np.load(f'{SH}/atlas.npz'); kk=np.load(f'{OUT}/a06_namekeys.npz')
role=z['role']; N=len(role); stm=kk['stmtN']
sf=z['split_file']; st=z['split_temporal']; sn=z['split_novel_premises']
train3=(sf==0)&(st==0)&(sn==0)
print('three-way trainable rows', int(train3.sum()), f'({100*train3.mean():.2f}%)')
ROLE={5:'library',2:'solution_helper',1:'solution',3:'theorem_shim',4:'definition_support'}
for r in ROLE:
    b=role==r; print(f'  {ROLE[r]:20s} trainable {int((train3&b).sum()):>7} ({100*(train3&b).sum()/b.sum():.2f}% of role)  share of trainable {100*(train3&b).sum()/train3.sum():.2f}%')
# statement classes: how many held-out(file) rows have an exact canonical twin that is trainable (three-way)?
cls=collections.defaultdict(list)
for i,x in enumerate(stm.tolist()): cls[x].append(i)
twin_train=np.zeros(N,bool)
for x,idx in cls.items():
    if len(idx)<2: continue
    tr=[i for i in idx if train3[i]]
    if not tr: continue
    for i in idx:
        # has a trainable twin other than itself
        if any(j!=i for j in tr): twin_train[i]=True
for nm,side in [('file',sf==1),('temporal',st==1),('novel_premises',sn==1)]:
    print(f'held-out {nm}: {int(side.sum())} rows; with an EXACT canonical statement twin that is three-way trainable: {int((side&twin_train).sum())} ({100*(side&twin_train).sum()/side.sum():.2f}%)')
    for r in ROLE:
        b=side&(role==r)
        if b.sum(): print(f'     {ROLE[r]:20s} {int(b.sum()):>6}  twin-in-train {100*(b&twin_train).sum()/b.sum():6.2f}%')
# within trainable: redundancy
trn=np.where(train3)[0]
d=len(set(stm[trn].tolist()))
print(f'within the three-way trainable set: {len(trn)} rows, {d} distinct canonical statements, redundant {len(trn)-d} ({100*(len(trn)-d)/len(trn):.2f}%)')
