import numpy as np, json, glob
V="/data/scmd/scratch/v5e/view/v5e-ml-b5"
tok=json.load(open(glob.glob(f"{V}/tokenizer/*")[0])); sym=tok["symbols"]
names={}
for l in open(f"{V}/consts.jsonl"):
    r=json.loads(l); names[r["c"]]=r["name"]
ids=np.fromfile(f"{V}/universe/ids.i64",np.int64)
def rag(n): return np.fromfile(f"{V}/examples/{n}.i32",np.int32), np.fromfile(f"{V}/examples/{n}.off",np.int64)
fam=np.fromfile(f"{V}/examples/family.u8",np.uint8); const=np.fromfile(f"{V}/examples/const.i64",np.int64)
t,to=rag("target"); th,tho=rag("target_holes"); p,po=rag("proof"); ph,pho=rag("proof_holes")
def txt(a,h):
    h=list(h); out=[]
    for x in a:
        out.append("⟪"+names.get(h.pop(0),"?")+"⟫" if x==-1 else sym[x])
    return "".join(out)
rng=np.random.default_rng(0); idx=np.where((fam==1)&(np.diff(to)<220))[0]
for i in rng.choice(idx,3,replace=False):
    print("=== example",i,"const",names[const[i]])
    print("TARGET:",txt(t[to[i]:to[i+1]],th[tho[i]:tho[i+1]])[:900])
    print("PROOF :",txt(p[po[i]:po[i+1]],ph[pho[i]:pho[i+1]])[:300])
