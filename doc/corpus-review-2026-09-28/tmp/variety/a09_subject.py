import json, collections
import numpy as np
SH='/data/scmd/shards/corpus_v5c'; OUT='/data/scmd/scratch/v5c-review/tmp/variety'
A=json.load(open(f'{SH}/atlas.json')); z=np.load(f'{SH}/atlas.npz')
role=z['role']; N=len(role)
ROLE={5:'library',2:'solution_helper',1:'solution',3:'theorem_shim',4:'definition_support'}
SUB=A['tables']['subject']; TH=A['tables']['theory']; SK=A['tables']['solution_key']; TOP=A['tables']['topic']
def spread(ids, table, b, label, k=10):
    c=collections.Counter(ids[b].tolist()); n=b.sum()
    p=np.array(sorted(c.values(),reverse=True),dtype=float)/n
    H=-(p*np.log(p)).sum()
    top=[(table[x], v, round(100*v/n,2)) for x,v in c.most_common(k)]
    print(f'  {label}: n={n} distinct={len(c)} eff.number(exp H)={np.exp(H):.1f} top1 {100*p[0]:.2f}% top5 {100*p[:5].sum():.2f}% top10 {100*p[:10].sum():.2f}%')
    print('     top:', top)
    return c
print('== SUBJECT by role')
for r in ROLE:
    spread(z['subject'], SUB, role==r, ROLE[r])
print('== THEORY (mathlib)'); spread(z['theory'], TH, role==5, 'library/theory', 12)
print('== TOPIC (mathlib)'); spread(z['topic'], TOP, role==5, 'library/topic', 12)
flt=(role!=5)
print('== SUBJECT, all FLT rows'); spread(z['subject'], SUB, flt, 'FLT', 15)
print('== ALL rows by subject (FLT area or mathlib top)'); spread(z['subject'], SUB, np.ones(N,bool), 'ALL', 15)
# rows per FLT problem (solution_key)
sk=z['solution_key']; b=(role==2)
c=collections.Counter(sk[b].tolist()); v=np.array(list(c.values()))
print(f'\n== helpers per FLT problem (solution_key): problems with >=1 helper row {len(c)}; p50 {np.median(v):.0f} p90 {np.percentile(v,90):.0f} p99 {np.percentile(v,99):.0f} max {v.max()}; top-1% problems hold {100*np.sort(v)[::-1][:max(1,len(v)//100)].sum()/v.sum():.2f}% of helpers; top-10% {100*np.sort(v)[::-1][:len(v)//10].sum()/v.sum():.2f}%')
print('   top problems:', [(SK[x],n) for x,n in c.most_common(8)])
allflt=collections.Counter(sk[(role!=5)&(sk>=0)].tolist())
print('   distinct solution_keys over FLT rows', len(allflt))
# is solution_key '' for defs?
print('   def rows with empty solution_key:', int(((role==4)&(np.array([SK[x]=='' for x in sk]))).sum()))
