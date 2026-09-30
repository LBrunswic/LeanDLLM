"""P2 check: do the shard's ACTUAL slot tokens equal the build-choice rendering (first pp record) and
differ from the Lean-resolved declaration's rendering? Every multi-declared slot, token level."""
import sys, pickle, collections, json
import numpy as np
sys.path.insert(0,'.'); sys.path.insert(0,'/home/maxbrain/LeanDLLM/.claude/worktrees/v5c')
from show import *
from scmd.tok.align import encode_continuation
from scmd.data.premise import SOURCE, premise_rest
A=pickle.load(open('r1_records.pkl','rb')); L=A['L']; dn=A['dn']; dline=A['dline']; dflag=A['dflag']; texts=A['texts']
res=pickle.load(open('p2_res.pkl','rb'))
first_pp={}; rec_at=collections.defaultdict(dict)
for o,nm in enumerate(dn):
    if dflag[o]&4:
        first_pp.setdefault(nm,o); rec_at[nm].setdefault(L[dline[o]][0],o)
cache={}
def toks(o,d):
    if o not in cache:
        pp,src=texts[o]; cache[o]=encode_continuation(tok, premise_rest(d,pp,style=SOURCE,stmt_source=src))[:248]
    return cache[o]
c=collections.Counter(); rows_textdiff=set(); rows_textdiff_own=set(); rows_textdiff_imp=set(); tdiff=[]
for i,j,d,m,cand in res:
    fp=first_pp.get(d); sl=slots(i)[j].tolist()
    if fp is None: c['no pp (bank)']+=1; continue
    b=toks(fp,d)
    c['shard==build-choice' if sl==b else 'shard!=build-choice']+=1
    tm=cand[0]; to_=rec_at[d].get(tm)
    if to_ is None or to_==fp: continue
    t=toks(to_,d)
    if sl!=t:
        c['shard!=resolved-decl rendering']+=1; rows_textdiff.add(i)
        (rows_textdiff_own if tm==m else rows_textdiff_imp).add(i); tdiff.append((i,j,d,m,tm,L[dline[fp]][0]))
print(dict(c)); print('rows with >=1 slot whose shown tokens differ from the resolved declaration:',len(rows_textdiff),'(own-module',len(rows_textdiff_own),', imported',len(rows_textdiff_imp),')')
pickle.dump(tdiff,open('p2_tdiff.pkl','wb'))
