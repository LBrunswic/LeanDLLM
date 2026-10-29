import json, sys, collections
import numpy as np
sys.path.insert(0, '/home/maxbrain/LeanDLLM/.claude/worktrees/v5c')
SH='/data/scmd/shards/corpus_v5c'; V=16384; OUT='/data/scmd/scratch/v5c-review/tmp/variety'
z=np.load(f'{SH}/atlas.npz'); k=np.load(f'{OUT}/a03_rowkeys.npz')
role=z['role']; N=len(role)
ROLE={5:'library',2:'solution_helper',1:'solution',3:'theorem_shim',4:'definition_support'}
# sanity joins against atlas
print('n_slots==n_premises:', bool((k['n_slots']==z['n_premises']).all()))
print('n_pptr_distinct==n_prem_uses_distinct:', bool((k['n_pptr_distinct']==z['n_prem_uses_distinct']).all()),
      int((k['n_pptr_distinct']!=z['n_prem_uses_distinct']).sum()))
print('unpointed total', int(k['n_unpointed'].sum()), 'of slots', int(k['n_slots'].sum()), round(k['n_unpointed'].sum()/k['n_slots'].sum(),6))
# selection structure by role
print('\n== slot pointer structure (per-row means; sums)')
for r in [0]+list(ROLE):
    b=np.ones(N,bool) if r==0 else role==r
    nm='ALL' if r==0 else ROLE[r]
    S=k['n_slots'][b].sum()
    print(f"{nm:20s} slots {S:>9} | target-only {k['n_target_only'][b].sum()/S:.3f} both {k['n_both'][b].sum()/S:.3f} proof-only {k['n_proof_only'][b].sum()/S:.3f} unpointed {k['n_unpointed'][b].sum()/S:.4f}"
          f" | rows w/ proof-only>=1 {100*(k['n_proof_only'][b]>=1).mean():.2f}%  mean proof-only/row {k['n_proof_only'][b].mean():.2f} p50 {np.median(k['n_proof_only'][b]):.0f}")
# template families
def fam(key, label):
    c=collections.Counter(key.tolist())
    sizes=np.array([c[x] for x in key.tolist()])
    print(f'\n== {label}: distinct {len(c)} over {N} rows')
    for r in [0]+list(ROLE):
        b=np.ones(N,bool) if r==0 else role==r
        nm='ALL' if r==0 else ROLE[r]
        print(f"  {nm:20s} rows in a class of size>=2: {100*(sizes[b]>=2).mean():6.2f}%  >=10: {100*(sizes[b]>=10).mean():6.2f}%  >=100: {100*(sizes[b]>=100).mean():6.2f}%  >=1000: {100*(sizes[b]>=1000).mean():6.2f}%   distinct-in-role/rows {len(set(key[b].tolist()))/b.sum():.4f}")
    return c, sizes
ct, st = fam(k['tpl_key'], 'PROOF TEMPLATE (pointers abstracted)')
ce, se = fam(k['exact_key'], 'PROOF EXACT (pointer indices kept)')
cs, ss = fam(k['stmt_key'], 'STATEMENT (name stripped, pointer indices kept)')
np.save(f'{OUT}/a04_tpl_sizes.npy', st); np.save(f'{OUT}/a04_stmt_sizes.npy', ss)
json.dump({'top_tpl': ct.most_common(60), 'top_stmt': cs.most_common(40)}, open(f'{OUT}/a04_top.json','w'))
