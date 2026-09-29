import json, numpy as np
SH='/data/scmd/shards/corpus_v5c'
z=np.load(f'{SH}/atlas.npz'); role=z['role']; N=len(role)
ROLE={5:'library',2:'solution_helper',1:'solution',3:'theorem_shim',4:'definition_support'}
tl=z['target_len'].astype(np.int64); pl=z['proof_len'].astype(np.int64); npm=z['n_premises'].astype(np.int64)
pu=z['n_prem_uses'].astype(np.int64); spl=z['sum_premise_len'].astype(np.int64)
for (lt,ly,k) in [(8192,16384,208),(1024,2048,208),(512,1024,128),(128,384,64)]:
    keep=(tl<=lt)&(pl<=ly)&(npm<=k)
    print(f'\n== selection lt={lt} ly={ly} k={k}: rows {keep.sum()}')
    tot={'rows':keep.sum(),'proof_tok':pl[keep].sum(),'content_tok':(pl-pu)[keep].sum(),'ptr_tok':pu[keep].sum(),'target_tok':tl[keep].sum(),'slot_tok':spl[keep].sum(),'gold_slots':npm[keep].sum()}
    for r in ROLE:
        b=keep&(role==r)
        vals={'rows':b.sum(),'proof_tok':pl[b].sum(),'content_tok':(pl-pu)[b].sum(),'ptr_tok':pu[b].sum(),'target_tok':tl[b].sum(),'slot_tok':spl[b].sum(),'gold_slots':npm[b].sum()}
        print(f'  {ROLE[r]:20s} ' + '  '.join(f'{kk} {100*vals[kk]/tot[kk]:5.1f}%' for kk in tot))
    print('  totals:', {k2:int(v) for k2,v in tot.items()})
