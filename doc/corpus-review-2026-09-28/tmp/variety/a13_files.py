"""GAP-M2-016's two generated-source detectors (median file size; files over 256 KB) per v5c source."""
import os, json, numpy as np, collections
ROOT='/data/scmd/lean/library-v4.33.1/flt'
SRC={'mathlib':f'{ROOT}/.lake/packages/mathlib/Mathlib','flt_p2m':f'{ROOT}/P2M','flt_theorems':f'{ROOT}/Theorems','flt_definitions':f'{ROOT}/Definitions'}
SH='/data/scmd/shards/corpus_v5c'
A=json.load(open(f'{SH}/atlas.json')); z=np.load(f'{SH}/atlas.npz'); LIB=A['tables']['library']
rows_by_lib=collections.Counter(LIB[x] for x in z['library'].tolist())
MOD=A['tables']['module']; modid=z['module']
mods_by_lib=collections.defaultdict(set)
for i,l in enumerate(z['library'].tolist()): mods_by_lib[LIB[l]].add(MOD[modid[i]])
out={}
for name,d in SRC.items():
    sizes=[]
    for dp,dn,fn in os.walk(d):
        for f in fn:
            if f.endswith('.lean'): sizes.append(os.path.getsize(os.path.join(dp,f)))
    s=np.array(sizes)
    out[name]=dict(files=len(s), bytes=int(s.sum()), median=float(np.median(s)), p90=float(np.percentile(s,90)), p99=float(np.percentile(s,99)), max=int(s.max()),
                   over_256KB=int((s>262144).sum()), rows=rows_by_lib[name], bytes_per_row=round(s.sum()/max(1,rows_by_lib[name]),1),
                   emitting_modules=len(mods_by_lib[name]), rows_per_emitting_module=round(rows_by_lib[name]/max(1,len(mods_by_lib[name])),2))
    print(name, out[name])
# P2M split Sol vs Derive
for sub in ['Sol','Derive']:
    s=np.array([os.path.getsize(os.path.join(dp,f)) for dp,dn,fn in os.walk(f'{ROOT}/P2M/{sub}') for f in fn if f.endswith('.lean')])
    if len(s): print('P2M/'+sub, dict(files=len(s), median=float(np.median(s)), over_256KB=int((s>262144).sum()), max=int(s.max())))
json.dump(out, open('/data/scmd/scratch/v5c-review/tmp/variety/a13_files.json','w'), indent=1)
