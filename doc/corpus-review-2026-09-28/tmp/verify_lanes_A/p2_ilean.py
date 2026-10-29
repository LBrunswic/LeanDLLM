"""verify_lanes_A P2: which declaration did LEAN resolve, per gold slot whose dep name is declared in
more than one module? Ground truth = the citing module's .ilean: references keyed {"c":{"m":M,"n":N}},
each usage carrying the enclosing declaration. A slot is resolved when the row's own declaration (or an
auxiliary under it) uses exactly one constant whose demangled name equals the dep. Then compare the
BUILD's record (first record in canon order carrying the name and a pp_type -- cli.py:179) with the
resolved module's record, on (a) module, (b) pp_type, (c) the rendered SOURCE rest (what the model sees)."""
import sys, json, pickle, collections, time, os, re
import numpy as np
sys.path.insert(0,'/home/maxbrain/LeanDLLM/.claude/worktrees/v5c')
from scmd.data.premise import SOURCE, premise_rest
t0=time.time()
A=pickle.load(open('r1_records.pkl','rb')); L=A['L']; dn=A['dn']; dline=A['dline']; dflag=A['dflag']; texts=A['texts']
names=pickle.load(open('r0_deps.pkl','rb'))['names']
r=dict(np.load('r2_rows.npz')); M=pickle.load(open('r2_meta.pkl','rb')); modn=M['modn']
decls=open('/data/scmd/shards/corpus_v5c/decls.txt',encoding='utf-8').read().split('\n')[:-1]
N=len(decls); off=r['dep_off']; flat=r['dep_flat']; mod_id=r['mod_id']
# declarations per name -> modules (all records), and first pp record per name (build rule)
decl_mods=collections.defaultdict(list); first_pp={}
for o,nm in enumerate(dn):
    m=L[dline[o]][0]; decl_mods[nm].append((m,o))
    if (dflag[o]&4) and nm not in first_pp: first_pp[nm]=o
multi={nm for nm,v in decl_mods.items() if len({m for m,_ in v})>1}
print('names declared in >1 module (records):',len(multi),'decls',sum(len(decl_mods[n]) for n in multi),file=sys.stderr)
nid={n:i for i,n in enumerate(names)}
multi_ids=np.array(sorted(nid[n] for n in multi if n in nid),dtype=np.int32)
hit=np.isin(flat,multi_ids)
rows=np.unique(np.searchsorted(off,np.nonzero(hit)[0],side='right')-1)
print('gold slots citing a multi-declared name',int(hit.sum()),'rows',len(rows),file=sys.stderr)
LIB='/data/scmd/lean/library-v4.33.1/flt/.lake/build/lib/lean'
MLIB='/data/scmd/lean/library-v4.33.1/flt/.lake/packages/mathlib/.lake/build/lib/lean'
def ipath(m):
    rel=m.replace('.','/')+'.ilean'
    for base in (LIB,MLIB):
        p=os.path.join(base,rel)
        if os.path.exists(p): return p
    return None
def demangle(n):
    if n.startswith('_private.'):
        k=n.find('.0.')
        if k>=0: return n[k+3:]
    return n
bymod=collections.defaultdict(list)
for i in rows.tolist(): bymod[modn[mod_id[i]]].append(i)
res=[]; nofile=0
for m,rs in bymod.items():
    p=ipath(m)
    if p is None: nofile+=len(rs); continue
    js=json.load(open(p))
    # index: demangled constant name -> list of (declaring module, set of demangled parents)
    idx=collections.defaultdict(list)
    for k,v in js['references'].items():
        if not k.startswith('{"c"'): continue
        c=json.loads(k)['c']; dname=demangle(c['n'])
        if dname not in multi: continue
        parents={demangle(u[4]) for u in (v.get('usages') or []) if len(u)>4}
        idx[dname].append((c['m'],parents))
    for i in rs:
        D=decls[i]
        for j,x in enumerate(flat[off[i]:off[i+1]].tolist()):
            d=names[x]
            if d not in multi: continue
            cand={cm for cm,par in idx.get(d,()) if any(q==D or q.startswith(D+'.') for q in par)}
            res.append((i,j,d,m,tuple(sorted(cand))))
print('resolved lookups',len(res),'rows whose module has no .ilean',nofile,round(time.time()-t0,1),file=sys.stderr)
# classify
rec_at=collections.defaultdict(dict)
for nm in multi:
    for m,o in decl_mods[nm]:
        if (dflag[o]&4) and m not in rec_at[nm]: rec_at[nm][m]=o
c=collections.Counter(); rows_cls=collections.defaultdict(set); ex=collections.defaultdict(list)
rend={}
def rest(o,d):
    if o not in rend:
        pp,src=texts[o]; rend[o]=premise_rest(d,pp,style=SOURCE,stmt_source=src)
    return rend[o]
for i,j,d,m,cand in res:
    fp=first_pp.get(d)
    if len(cand)==0: k='unresolved (no usage under the row)'
    elif len(cand)>1: k='ambiguous (>1 declaring module under the row)'
    else:
        true_m=cand[0]; own=(true_m==m)
        if fp is None: k='no pp record at all (bank-rendered)'
        elif L[dline[fp]][0]==true_m: k='build record IS the resolved declaration'
        else:
            to=rec_at[d].get(true_m)
            if to is None: k='resolved module has no pp record for it (build used another module)'
            else:
                pp_same=texts[to][0].split()==texts[fp][0].split()
                rt_same=rest(to,d)==rest(fp,d)
                k=('WRONG module | pp '+('same' if pp_same else 'DIFF')+' | rendered text '+('same' if rt_same else 'DIFF'))
                k=k+(' | resolved=own module' if own else ' | resolved=imported module')
                if not rt_same and len(ex[k])<40:
                    ex[k].append({'row':i,'slot':j,'decl':decls[i],'row_module':m,'dep':d,'resolved_module':true_m,
                                  'shown_from':L[dline[fp]][0],'shown':rest(fp,d)[:220],'correct':rest(to,d)[:220]})
    c[k]+=1; rows_cls[k].add(i)
out={'counts':dict(c),'rows':{k:len(v) for k,v in rows_cls.items()},'examples':ex}
json.dump(out,open('p2_ilean.json','w'),indent=1,ensure_ascii=False)
pickle.dump(res,open('p2_res.pkl','wb'))
for k in sorted(c): print(f'{c[k]:7d} slots {len(rows_cls[k]):6d} rows  {k}')
print('done',round(time.time()-t0,1),file=sys.stderr)
