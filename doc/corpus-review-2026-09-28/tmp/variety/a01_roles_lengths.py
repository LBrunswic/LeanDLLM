"""Variety lane, pass 1: composition, lengths and proof style by role, from atlas.npz only."""
import json, numpy as np, sys
SH='/data/scmd/shards/corpus_v5c'
A=json.load(open(f'{SH}/atlas.json'))
z=np.load(f'{SH}/atlas.npz')
cid=A['corpus_id']; print('corpus_id', cid, 'rows', A['n_rows'])
ROLE={1:'solution',2:'solution_helper',3:'theorem_shim',4:'definition_support',5:'library',0:'unknown'}
role=z['role']; lib=z['library']; LIB=A['tables']['library']
N=len(role)
print('role counts:', {ROLE[r]:int((role==r).sum()) for r in np.unique(role)})
print('library counts:', {LIB[l]:int((lib==l).sum()) for l in np.unique(lib)})
# role x library crosstab
for r in np.unique(role):
    m=role==r
    print(ROLE[r], {LIB[l]:int((m&(lib==l)).sum()) for l in np.unique(lib[m])})
def q(a):
    a=np.asarray(a,dtype=np.int64)
    if a.size==0: return {}
    p=np.percentile(a,[50,90,99,99.9])
    return dict(n=int(a.size),mean=round(float(a.mean()),2),p50=float(p[0]),p90=float(p[1]),p99=float(p[2]),p999=float(p[3]),max=int(a.max()))
out={}
for col in ['target_len','proof_len','n_premises','max_premise_len','sum_premise_len','n_spans','n_prem_uses','n_prem_uses_distinct','proof_chars','stmt_chars','n_tactics']:
    out[col]={'ALL':q(z[col])}
    for r in [5,2,1,3,4]:
        out[col][ROLE[r]]=q(z[col][role==r])
    print(col)
    for k,v in out[col].items(): print('   ',k,v)
json.dump(out,open('/data/scmd/scratch/v5c-review/tmp/variety/a01_lengths.json','w'),indent=1)
