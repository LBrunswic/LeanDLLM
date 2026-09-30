import sys, re, pickle, numpy as np
sys.path.insert(0,'/home/maxbrain/LeanDLLM/.claude/worktrees/v5c')
from scmd.tok.pure import PureTokenizer
from scmd.tok.codec import CODEC
SH='/data/scmd/shards/corpus_v5c'; V=16384
tok=PureTokenizer.from_artifact('ms16k'); inv=tok._inv; rep=tok.replacement
decls=open(f'{SH}/decls.txt',encoding='utf-8').read().split('\n')[:-1]
r=dict(np.load('/data/scmd/scratch/v5c-review/tmp/verify_lanes_A/r2_rows.npz')); off=r['dep_off']; flat=r['dep_flat']
names=pickle.load(open('/data/scmd/scratch/v5c-review/tmp/verify_lanes_A/r0_deps.pkl','rb'))['names']
M=pickle.load(open('/data/scmd/scratch/v5c-review/tmp/verify_lanes_A/r2_meta.pkl','rb')); modn=M['modn']; libn=M['libn']
def arr(k): return np.memmap(f'{SH}/{k}.u16',dtype=np.uint16,mode='r'), np.fromfile(f'{SH}/{k}.off',dtype=np.int64)
ta,to=arr('target'); pa,po=arr('proof'); pr,pro=arr('premise'); pl,plo=arr('premise_len')
MK=re.compile('⟦P(\\d+)⟧')
def text(ids,dl=None):
    parts=[]; run=[]
    for x in ids.tolist():
        if x>=V:
            if run: parts.append(''.join(inv[y] for y in run).replace(rep,' ')); run=[]
            parts.append(f'⟦P{x-V}⟧')
        else: run.append(x)
    if run: parts.append(''.join(inv[y] for y in run).replace(rep,' '))
    s=CODEC.decode(''.join(parts))
    if dl is not None: s=MK.sub(lambda m: '⟦'+names[dl[int(m.group(1))]]+'⟧', s)
    return s
def deps(i): return flat[off[i]:off[i+1]].tolist()
def target(i,named=True): return text(np.asarray(ta[to[i]:to[i+1]]), deps(i) if named else None)
def proof(i,named=True): return text(np.asarray(pa[po[i]:po[i+1]]), deps(i) if named else None)
def slots(i):
    lens=np.asarray(pl[plo[i]:plo[i+1]]).tolist(); base=pro[i]; out=[]; a=0
    for ln in lens:
        out.append(np.asarray(pr[base+a:base+a+ln])); a+=ln
    return out
def slot_text(i,j): return CODEC.decode(''.join(inv[y] for y in slots(i)[j].tolist()).replace(rep,' '))
def module(i): return modn[r['mod_id'][i]]
def lib(i): return libn[r['lib_id'][i]]
