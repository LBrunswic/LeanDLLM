import json, collections
import numpy as np
OUT='/data/scmd/scratch/v5c-review/tmp/variety'
C=json.load(open(f'{OUT}/a06_cites.json')); R=json.load(open(f'{OUT}/a06_roots.json'))
CORE={'Init','Std','Lean','Batteries','Aesop','Qq','Plausible','ProofWidgets','LeanSearchClient','ImportGraph','Lake'}
def origin(n):
    r=R.get(n,'?')
    if r in CORE: return 'core('+r+')' if r in ('Init','Std','Lean','Batteries') else 'core(other)'
    return r
def gini(x):
    x=np.sort(np.asarray(x,dtype=np.float64)); n=len(x)
    return float((2*np.arange(1,n+1)-n-1).dot(x)/(n*x.sum()))
for kind in ['all','target','proof_only']:
    lst=C[kind]; cnt=np.array([c for _,c in lst]); tot=cnt.sum()
    print(f'\n=== {kind}: citations {tot}, distinct premises {len(lst)}')
    print(f'  cited exactly once: {int((cnt==1).sum())} ({100*(cnt==1).mean():.2f}%)  top-1 {lst[0]} = {100*lst[0][1]/tot:.3f}%  top-64 share {100*cnt[:64].sum()/tot:.2f}%  top-1000 share {100*cnt[:1000].sum()/tot:.2f}%  Gini {gini(cnt):.3f}')
    og=collections.Counter(); od=collections.Counter()
    for n,c in lst: og[origin(n)]+=c; od[origin(n)]+=1
    print('  by origin (citations %, distinct names):', {k: (round(100*v/tot,2), od[k]) for k,v in og.most_common()})
    print('  top 25:', [(n,c,origin(n)) for n,c in lst[:25]])
