"""D3: FLT import graph from the .lean headers (all of P2M/Sol, P2M/Derive, P2M/Util, Theorems,
Definitions). Direct Sol->Sol/Derive imports, and the TRANSITIVE closure of each Sol module restricted to
Sol modules (bitsets), since a Sol file imports Theorems.Thm_* which import their own P2M.Sol.S_*."""
import os, re, sys, time, pickle, collections
import numpy as np
sys.setrecursionlimit(100000)
t0=time.time(); ROOT='/data/scmd/lean/library-v4.33.1/flt'
mods={}
for tree in ('P2M','Theorems','Definitions'):
    for dp,_,fs in os.walk(os.path.join(ROOT,tree)):
        for f in fs:
            if f.endswith('.lean'):
                p=os.path.join(dp,f); m=os.path.relpath(p,ROOT)[:-5].replace('/','.'); mods[m]=p
IMP=re.compile(r'^\s*(?:public\s+|private\s+|meta\s+)*import\s+(.*)$')
imports={}
for m,p in mods.items():
    out=[]
    with open(p,encoding='utf-8',errors='replace') as fh:
        for line in fh:
            s=line.strip()
            if not s or s.startswith('--') or s in ('module','prelude'): continue
            mm=IMP.match(line)
            if not mm:
                if s.startswith('/-'): continue
                break
            for tokn in mm.group(1).split():
                if tokn in ('all','runtime'): continue
                if tokn.startswith('--'): break
                out.append(tokn)
    imports[m]=out
sol=sorted(m for m in mods if m.startswith('P2M.Sol.')); si={m:i for i,m in enumerate(sol)}
print('modules',len(mods),'Sol',len(sol),'Theorems',sum(1 for m in mods if m.startswith('Theorems.')),'Definitions',sum(1 for m in mods if m.startswith('Definitions.')),round(time.time()-t0,1),file=sys.stderr)
direct=[m for m in sol if any(x.startswith(('P2M.Sol.','P2M.Derive.')) for x in imports[m])]
print('Sol files DIRECTLY importing P2M.Sol/P2M.Derive:',len(direct))
imp_thm=[m for m in sol if any(x.startswith('Theorems.') for x in imports[m])]
print('Sol files directly importing >=1 Theorems.*:',len(imp_thm), '| mean Theorems imports per Sol file', round(np.mean([sum(x.startswith('Theorems.') for x in imports[m]) for m in sol]),2))
W=(len(sol)+63)//64
memo={}
def clo(m):
    if m in memo: return memo[m]
    memo[m]=np.zeros(W,np.uint64)   # cycle guard
    b=np.zeros(W,np.uint64)
    for x in imports.get(m,()):
        if x not in mods: continue
        b|=clo(x)
        if x in si: b[si[x]//64]|=np.uint64(1)<<np.uint64(si[x]%64)
    memo[m]=b; return b
for m in sol: clo(m)
sizes=np.array([int(sum(bin(int(w)).count('1') for w in memo[m])) for m in sol])
print('transitive: Sol files reaching >=1 OTHER Sol module:',int((sizes>0).sum()),'| closure size p50/p90/max',int(np.median(sizes)),int(np.percentile(sizes,90)),int(sizes.max()),round(time.time()-t0,1))
pickle.dump({'sol':sol,'bits':np.stack([memo[m] for m in sol]),'imports':imports},open('d3_imports.pkl','wb'))
