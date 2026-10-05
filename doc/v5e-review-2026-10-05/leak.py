import numpy as np, json
V="/data/scmd/scratch/v5e/view/v5e-ml-b5"
def rag(n): return np.fromfile(f"{V}/examples/{n}.i32",np.int32), np.fromfile(f"{V}/examples/{n}.off",np.int64)
fam=np.fromfile(f"{V}/examples/family.u8",np.uint8)
const=np.fromfile(f"{V}/examples/const.i64",np.int64)
th,tho=rag("target_holes"); w,wo=rag("w"); ph,pho=rag("proof_holes"); tr,tro=rag("trefs")
res={0:[],1:[]}; selfref={0:0,1:0}; trefs_in={0:[],1:[]}
for i in range(len(fam)):
    T=set(th[tho[i]:tho[i+1]].tolist()); W=set(w[wo[i]:wo[i+1]].tolist())
    R=set(tr[tro[i]:tro[i+1]].tolist())
    f=int(fam[i])
    if const[i] in T: selfref[f]+=1
    if W: res[f].append(len(W&T)/len(W)); trefs_in[f].append(len(W&R)/len(W))
for f in (0,1):
    a=np.array(res[f]); b=np.array(trefs_in[f])
    print(["print","term"][f], "n_with_W", len(a), "mean frac of W in target_holes %.3f"%a.mean(),
          "all-of-W-in-target %.3f"%(a==1).mean(), "| W in trefs mean %.3f"%b.mean(),
          "| target mentions itself", selfref[f])
