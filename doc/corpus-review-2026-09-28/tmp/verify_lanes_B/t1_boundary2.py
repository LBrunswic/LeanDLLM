import sys, pickle, json, numpy as np
from collections import Counter
sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
from scmd.data.premise import _from_source
SH="/data/scmd/shards/corpus_v5c"
P=np.load("t1_ptrs.npz")["ptrs"]
blocks=pickle.load(open("idx_blocks.pkl","rb"))
pa=np.fromfile(f"{SH}/prov.u16",dtype=np.uint16); ords=(pa[0::2].astype(np.int64)<<16)|pa[1::2].astype(np.int64)
def letterlike(o): return ((0x3b1<=o<=0x3c9 and o!=0x3bb) or (0x391<=o<=0x3a9 and o not in (0x3a0,0x3a3)) or (0x3ca<=o<=0x3fb) or (0x1f00<=o<=0x1ffe) or (0x2100<=o<=0x214f) or (0x1d49c<=o<=0x1d59f))
def subalnum(o): return (0x2080<=o<=0x2089) or (0x2090<=o<=0x209c) or (0x1d62<=o<=0x1d6a)
def id_first(c): o=ord(c); return ('a'<=c<='z') or ('A'<=c<='Z') or c=='_' or letterlike(o)
def id_rest(c): o=ord(c); return id_first(c) or ('0'<=c<='9') or c in "'!?" or subalnum(o)
cls=Counter(); ex={}
order=np.lexsort((P[:,1],P[:,0])); P=P[order]
cur=None; rowsets={}
for r,s,j,cs,ce,k in P:
    r=int(r); s=int(s); cs=int(cs); ce=int(ce)
    if (r,s)!=cur:
        b=blocks[int(ords[r])]; ref=_from_source(b[1],b[4]) if s==0 else b[5]; cur=(r,s)
    before=ref[cs-1] if cs>0 else " "; after=ref[ce] if ce<len(ref) else " "
    root= cs>=7 and ref[cs-7:cs]=="_root_."
    c=None
    if before=="." and not root:
        p2=ref[cs-2] if cs>=2 else " "
        if cs==1 or p2 in " \t\n([{⟨,": c="leading_dot_ident"      # `.refl`, `⟨.refl⟩`: anonymous-constructor dot
        elif id_rest(p2): c="field_notation_after_ident"
        elif p2 in ")]}⟩": c="field_notation_after_bracket"
        else: c=f"field_notation_after_{p2}"
    elif before=="?" and (cs<2 or not id_rest(ref[cs-2])): c="named_hole_?x"
    elif id_rest(before) and before not in "!?": c="ident_char_before"
    elif id_rest(after): c="ident_char_after"
    if c is None: continue
    cls[(s,c)]+=1; rowsets.setdefault((s,c),set()).add(r)
    if len(ex.setdefault((s,c),[]))<5: ex[(s,c)].append((r, ref[max(0,cs-30):cs]+"⟦"+ref[cs:ce]+"⟧"+ref[ce:ce+15]))
for k in sorted(cls): print(k, cls[k], "rows", len(rowsets[k]))
for k,v in sorted(ex.items()):
    print("==",k)
    for e in v: print("  ",e[0],"|",repr(e[1]))
