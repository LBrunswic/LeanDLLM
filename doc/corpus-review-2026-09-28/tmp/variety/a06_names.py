"""Variety lane, pass 6: name-canonical statement/proof duplication and citation concentration (corpus_v5c).

Joins each shard row to its deps record by (module, full_name) -- the build's own key under
--deps-by-module -- and replaces every pointer by the NAME it denotes. Premise origin is read from
env_names_v1.flt_p2m.tsv (name -> module), first module segment.
"""
import json, sys, time, hashlib, collections, resource
import numpy as np
SH='/data/scmd/shards/corpus_v5c'; V=16384; OUT='/data/scmd/scratch/v5c-review/tmp/variety'
t0=time.time()
A=json.load(open(f'{SH}/atlas.json')); z=np.load(f'{SH}/atlas.npz')
MOD=A['tables']['module']; SK=A['tables']['solution_key']
role=z['role']; N=len(role); modid=z['module']
decls=open(f'{SH}/decls.txt',encoding='utf-8').read().split('\n')[:-1]
assert len(decls)==N
keys={}
for i in range(N):
    keys.setdefault((MOD[modid[i]], decls[i]), []).append(i)
print('distinct (module,name) keys', len(keys), 'rows', N, file=sys.stderr)
deps=[None]*N; found=0
with open('/data/scmd/data/v5c/deps_ilean_v5c.jsonl',encoding='utf-8') as fh:
    for line in fh:
        rec=json.loads(line)
        for d in rec.get('decls',()):
            rows=keys.get((d.get('module') or rec.get('module'), d['full_name']))
            if rows:
                for i in rows:
                    if deps[i] is None: found+=1
                    deps[i]=d['deps']
print('rows joined to a deps record', found, 'of', N, round(time.time()-t0,1), file=sys.stderr)
nd=np.array([len(d) if d is not None else -1 for d in deps])
k=np.load(f'{OUT}/a03_rowkeys.npz')
print('len(deps)==n_slots on', int((nd==k['n_slots']).sum()), 'rows', file=sys.stderr)
# env names -> root
root={}
with open('/data/scmd/lean/env_names_v1.flt_p2m.tsv',encoding='utf-8') as fh:
    for line in fh:
        a=line.rstrip('\n').split('\t')
        if len(a)>=2: root[a[0]]=a[1].split('.')[0]
print('env names', len(root), round(time.time()-t0,1), file=sys.stderr)
ta=np.memmap(f'{SH}/target.u16',dtype=np.uint16,mode='r'); to=np.fromfile(f'{SH}/target.off',dtype=np.int64)
pa=np.memmap(f'{SH}/proof.u16',dtype=np.uint16,mode='r'); po=np.fromfile(f'{SH}/proof.off',dtype=np.int64)
name_len=k['name_len']
stmtN=np.empty(N,dtype='U24'); proofN=np.empty(N,dtype='U24')
def canon(ids, dl):
    out=bytearray()
    for x in ids.tolist():
        if x>=V:
            out+=b'\x00'+dl[x-V].encode()+b'\x00'
        else:
            out+=x.to_bytes(2,'little')
    return bytes(out)
cite_all=collections.Counter(); cite_proof_only=collections.Counter(); cite_target=collections.Counter()
for i in range(N):
    dl=deps[i]
    t=np.asarray(ta[to[i]:to[i+1]]); p=np.asarray(pa[po[i]:po[i+1]])
    stmtN[i]=hashlib.blake2b(canon(t[name_len[i]:],dl),digest_size=12).hexdigest()
    proofN[i]=hashlib.blake2b(canon(p,dl),digest_size=12).hexdigest()
    ts=set((t[t>=V]-V).tolist()); ps=set((p[p>=V]-V).tolist())
    for j,nm in enumerate(dl):
        cite_all[nm]+=1
        if j in ts: cite_target[nm]+=1
        if j in ps and j not in ts: cite_proof_only[nm]+=1
    if i%200000==0: print(i, round(time.time()-t0,1), file=sys.stderr)
np.savez(f'{OUT}/a06_namekeys.npz', stmtN=stmtN, proofN=proofN, n_deps=nd)
json.dump({'all':cite_all.most_common(), 'proof_only':cite_proof_only.most_common(), 'target':cite_target.most_common()},
          open(f'{OUT}/a06_cites.json','w'))
json.dump({n: root.get(n,'?') for n in cite_all}, open(f'{OUT}/a06_roots.json','w'))
print('done', round(time.time()-t0,1), 'maxrss_GB', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6, file=sys.stderr)
