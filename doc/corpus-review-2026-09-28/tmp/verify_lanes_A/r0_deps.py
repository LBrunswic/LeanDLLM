"""verify_lanes_A r0: deps_ilean_v5c.jsonl -> interned name table + per-(module,full_name) deps.
Independent of the lanes' scripts. Output: r0_deps.pkl"""
import json, pickle, time, sys
t0=time.time()
DEPS='/data/scmd/data/v5c/deps_ilean_v5c.jsonl'
nid={}; names=[]
def I(n):
    x=nid.get(n)
    if x is None:
        x=len(names); nid[n]=x; names.append(n)
    return x
deps={}   # (module, full_name) -> tuple of name ids
stamps=set(); n=0
with open(DEPS,encoding='utf-8') as fh:
    for line in fh:
        r=json.loads(line); m0=r['module']
        stamps.add(json.dumps(r.get('deps_stamp'),sort_keys=True))
        for d in r.get('decls') or ():
            deps[(d.get('module') or m0, d['full_name'])]=tuple(I(x) for x in d.get('deps') or ())
            n+=1
print('deps decls',n,'keys',len(deps),'distinct cited names',len(names),'stamps',len(stamps),round(time.time()-t0,1),file=sys.stderr)
pickle.dump({'names':names,'deps':deps},open('r0_deps.pkl','wb'),protocol=5)
