import json, sys, collections
import numpy as np
SH='/data/scmd/shards/corpus_v5c'; OUT='/data/scmd/scratch/v5c-review/tmp/variety'
A=json.load(open(f'{SH}/atlas.json')); z=np.load(f'{SH}/atlas.npz'); kk=np.load(f'{OUT}/a06_namekeys.npz')
role=z['role']; N=len(role); SKT=A['tables']['solution_key']; skid=z['solution_key']
ROLE={5:'library',2:'solution_helper',1:'solution',3:'theorem_shim',4:'definition_support'}
RS={5:'lib',2:'helper',1:'sol',3:'shim',4:'def'}
def classes(key, label):
    c=collections.Counter(key.tolist()); sizes=np.array([c[x] for x in key.tolist()])
    print(f'\n== {label}: distinct {len(c)} / {N} rows = {len(c)/N:.4f}; rows in class>=2: {100*(sizes>=2).mean():.2f}%; redundant rows (N - distinct) = {N-len(c)} ({100*(N-len(c))/N:.2f}%)')
    for r in ROLE:
        b=role==r
        dist=len(set(key[b].tolist()))
        print(f"  {ROLE[r]:20s} n={b.sum():>7} in class>=2 {100*(sizes[b]>=2).mean():6.2f}%  >=10 {100*(sizes[b]>=10).mean():5.2f}%  >=100 {100*(sizes[b]>=100).mean():5.2f}%  within-role redundant {100*(1-dist/b.sum()):5.2f}%")
    return c, sizes
cs, ss = classes(kk['stmtN'], 'STATEMENT, name-canonical (own name stripped, pointers -> constant names)')
cp, sp = classes(kk['proofN'], 'PROOF, name-canonical (pointers -> constant names)')
# composition of statement classes: role multisets
stm=kk['stmtN']
groups=collections.defaultdict(list)
for i,x in enumerate(stm.tolist()):
    if cs[x]>=2: groups[x].append(i)
comp=collections.Counter()
rows_by_comp=collections.Counter()
same_sk=0; cross_sk=0
for x,idx in groups.items():
    rs=tuple(sorted(set(RS[role[i]] for i in idx)))
    comp[rs]+=1; rows_by_comp[rs]+=len(idx)
print('\n== statement duplicate classes by role-set (classes, rows)')
for rs,c in comp.most_common(15):
    print(f'  {"+".join(rs):25s} classes {c:>7}  rows {rows_by_comp[rs]:>7}')
# shim <-> solution pairing via solution_key
sol=np.where(role==1)[0]; shim=np.where(role==3)[0]
sol_by_key={skid[i]:i for i in sol}; shim_by_key={skid[i]:i for i in shim}
both=set(sol_by_key)&set(shim_by_key)
eq=sum(1 for s in both if stm[sol_by_key[s]]==stm[shim_by_key[s]])
print(f'\n== solution_keys with both a solution row and a shim row: {len(both)}; identical canonical statement: {eq} ({100*eq/len(both):.2f}%)')
print('   solution rows w/o shim row', len(set(sol_by_key)-set(shim_by_key)), ' shim rows w/o solution row', len(set(shim_by_key)-set(sol_by_key)))
# helper duplicates: within same solution_key vs across
hb=np.where(role==2)[0]
hgroups=collections.defaultdict(list)
for i in hb: hgroups[stm[i]].append(i)
within=across=0; rows_across=0; big=[]
for x,idx in hgroups.items():
    if len(idx)<2: continue
    keys=set(skid[i] for i in idx)
    if len(keys)==1: within+=1
    else:
        across+=1; rows_across+=len(idx)
        big.append((len(idx),len(keys)))
print(f'== helper-only statement classes (size>=2): within one solution file {within}; across files {across} covering {rows_across} helper rows ({100*rows_across/len(hb):.2f}% of helpers)')
big.sort(reverse=True); print('   largest across-file helper classes (rows, distinct files):', big[:12])
# Number of distinct solution files per helper class -> the "copy count" distribution
cc=np.array([b for a,b in big]) if big else np.array([0])
print('   files per across-file class: p50', np.median(cc), 'p90', np.percentile(cc,90), 'max', cc.max())
# helper rows that restate their own file's solution statement
restate=0
for s,i in sol_by_key.items():
    pass
sol_stmt={skid[i]:stm[i] for i in sol}
rh=sum(1 for i in hb if sol_stmt.get(skid[i])==stm[i])
print(f'== helper rows whose canonical statement equals their own file solution statement: {rh}')
