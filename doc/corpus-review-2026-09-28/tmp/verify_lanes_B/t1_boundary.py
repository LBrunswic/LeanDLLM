import sys, pickle, json, numpy as np
from collections import Counter
sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
from scmd.data.premise import _from_source
SH="/data/scmd/shards/corpus_v5c"
P=np.load("t1_ptrs.npz")["ptrs"]
blocks=pickle.load(open("idx_blocks.pkl","rb"))
pa=np.fromfile(f"{SH}/prov.u16",dtype=np.uint16); ords=(pa[0::2].astype(np.int64)<<16)|pa[1::2].astype(np.int64)
def is_id(c): return c.isalnum() or c in "_'!?" or ("₀"<=c<="ₜ") or c in "ᵢᵣᵤᵥᵦᵧᵨᵩᵪ"
cls=Counter(); ex={}
rows_bad={0:set(),1:set()}
reft={}
for r,s,j,cs,ce,k in P:
    pass
# vectorised pre-filter is hard without text; iterate rows grouped
order=np.lexsort((P[:,1],P[:,0]))
P=P[order]
cur=None
for r,s,j,cs,ce,k in P:
    r=int(r); s=int(s)
    if (r,s)!=cur:
        b=blocks[int(ords[r])]
        ref=_from_source(b[1],b[4]) if s==0 else b[5]
        cur=(r,s)
    before=ref[cs-1] if cs>0 else " "; after=ref[ce] if ce<len(ref) else " "
    root= cs>=7 and ref[cs-7:cs]=="_root_."
    if not(is_id(before) or (before=="." and not root) or is_id(after)): continue
    rows_bad[s].add(r)
    # classify
    if before==".":
        k2=cs-2
        prev=ref[k2] if k2>=0 else ""
        c=f"after_dot_prev={prev!r}" if not is_id(prev) else "after_dot_ident"
        if prev in ")]}⟩": c="after_dot_close_bracket"
        elif prev in "¹⁻": c="after_dot_postfix_inv"
    elif is_id(before): c="ident_before"
    else: c="ident_after"
    key=(s,c); cls[key]+=1
    if len(ex.setdefault(key,[]))<6: ex[key].append((r, blocks[int(ords[r])][1], ref[max(0,cs-40):ce+25]))
print({f"{k[0]}:{k[1]}":v for k,v in cls.items()})
print("rows target",len(rows_bad[0]),"rows proof",len(rows_bad[1]))
for k,v in ex.items():
    print("==",k)
    for e in v: print("  ",e[0],e[1],"|",repr(e[2]))
