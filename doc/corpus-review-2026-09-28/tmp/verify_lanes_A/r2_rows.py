"""verify_lanes_A r2: rows -> record line (via prov ordinal, my own cumulative count) -> module, library,
provenance; rows -> deps via (module, full_name); lengths and pointer counts from the raw offset arrays."""
import sys, pickle, time, collections
import numpy as np
sys.path.insert(0,'/home/maxbrain/LeanDLLM/.claude/worktrees/v5c')
from scmd.data.shard import ShardReader
t0=time.time(); SH='/data/scmd/shards/corpus_v5c'; V=16384
R=ShardReader(SH, check_geometry=False); N=len(R); decls=R.decls
ords=R.decl_ords().astype(np.int64)
A=pickle.load(open('r1_records.pkl','rb')); L=A['L']; dn=A['dn']; dline=np.array(A['dline'],dtype=np.int32); dflag=np.array(A['dflag'],dtype=np.int8)
D0=pickle.load(open('r0_deps.pkl','rb')); deps=D0['deps']
print('rows',N,'ords unique',len(np.unique(ords)),'min/max',ords.min(),ords.max(),'n decls',len(dn),file=sys.stderr)
line=dline[ords]
mism=sum(1 for i in range(N) if dn[ords[i]]!=decls[i]); print('name mismatches decls.txt vs record',mism,file=sys.stderr)
flag=dflag[ords]; print('rows not (is_thm & has proof):',int(((flag&3)!=3).sum()),file=sys.stderr)
mods=[L[x][0] for x in line.tolist()]
libs=[L[x][1] for x in line.tolist()]
provsha=[L[x][2] for x in line.tolist()]
haskey=[L[x][5] for x in line.tolist()]
# deps per row
off=np.zeros(N+1,np.int64); flat=[]
miss=0
for i in range(N):
    d=deps.get((mods[i],decls[i]))
    if d is None: miss+=1; d=()
    flat.extend(d); off[i+1]=len(flat)
flat=np.array(flat,dtype=np.int32)
pl_off=np.fromfile(f'{SH}/premise_len.off',dtype=np.int64); nslot=np.diff(pl_off)
print('rows without deps record',miss,'| len(deps)==n_slots on',int((np.diff(off)==nslot).sum()),'of',N,file=sys.stderr)
# lengths + pointer counts
def lens_ptr(k):
    a=np.memmap(f'{SH}/{k}.u16',dtype=np.uint16,mode='r'); o=np.fromfile(f'{SH}/{k}.off',dtype=np.int64)
    ln=np.diff(o); isp=(np.asarray(a)>=V).astype(np.int64)
    cs=np.concatenate([[0],np.cumsum(isp)]); return ln, cs[o[1:]]-cs[o[:-1]]
plen,pptr=lens_ptr('proof'); tlen,tptr=lens_ptr('target')
libn=sorted(set(libs)); lib_id=np.array([libn.index(x) for x in libs],dtype=np.int8)
modn=sorted(set(mods)); mi={m:j for j,m in enumerate(modn)}; mod_id=np.array([mi[m] for m in mods],dtype=np.int32)
pv=collections.Counter((libs[i], provsha[i] if provsha[i] else ('<no provenance key>' if not haskey[i] else '<provenance without sha>')) for i in range(N))
for k,v in sorted(pv.items()): print('PROV',k,v,file=sys.stderr)
np.savez('r2_rows.npz',ords=ords,line=line,lib_id=lib_id,mod_id=mod_id,dep_off=off,dep_flat=flat,nslot=nslot,
         plen=plen,pptr=pptr,tlen=tlen,tptr=tptr)
pickle.dump({'libn':libn,'modn':modn,'provsha':provsha},open('r2_meta.pkl','wb'))
print('done',round(time.time()-t0,1),file=sys.stderr)
