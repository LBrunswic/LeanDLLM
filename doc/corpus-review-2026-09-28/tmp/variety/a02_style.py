"""Variety lane, pass 2: proof style, degenerate strata, zero-gold, and geometry-selection by role (atlas.npz only)."""
import json, numpy as np
SH='/data/scmd/shards/corpus_v5c'
A=json.load(open(f'{SH}/atlas.json')); z=np.load(f'{SH}/atlas.npz')
ROLE={5:'library',2:'solution_helper',1:'solution',3:'theorem_shim',4:'definition_support'}
role=z['role']; N=len(role)
KW=A['tables']['keyword']
def frac(m, base): 
    return f"{int(m.sum()):>7} ({100*m.sum()/max(1,base.sum()):.2f}%)"
rows=[]
for r,name in [(0,'ALL')]+list(ROLE.items()):
    b = np.ones(N,bool) if r==0 else (role==r)
    print('=====',name, int(b.sum()))
    npm=z['n_premises']; up=z['n_prem_uses']; ud=z['n_prem_uses_distinct']
    print('  zero gold slots (n_premises==0):', frac(b&(npm==0),b))
    print('  proof has no pointer (n_prem_uses==0):', frac(b&(up==0),b))
    print('  gold>0 but proof no pointer:', frac(b&(npm>0)&(up==0),b))
    print('  has_deps_record==0:', frac(b&(z['has_deps_record']==0),b))
    print('  term-mode:', frac(b&(z['is_term_mode']==1),b), ' tactic(by):', frac(b&(z['has_tactic_proof']==1),b))
    print('  n_tactics<=1:', frac(b&(z['n_tactics']<=1),b), ' n_tactics==1:', frac(b&(z['n_tactics']==1),b), ' n_tactics==0:', frac(b&(z['n_tactics']==0),b))
    print('  is_degenerate:', frac(b&(z['is_degenerate']==1),b), ' native_decide:', frac(b&(z['has_native_decide']==1),b), ' has_sorry:', frac(b&(z['has_sorry']==1),b))
    print('  proof_len<=3:', frac(b&(z['proof_len']<=3),b), ' proof_len<=5:', frac(b&(z['proof_len']<=5),b), ' proof_len<=10:', frac(b&(z['proof_len']<=10),b))
    print('  is_private:', frac(b&(z['is_private']==1),b), ' is_standalone:', frac(b&(z['is_standalone']==1),b))
    # tactic families (share of all tactics)
    fam=['have','rw','simp','auto','case','close','intro','other']
    tot=sum(z[f'n_tac_{f}'][b].sum() for f in fam)
    print('  tactic family share:', {f: round(100*z[f'n_tac_{f}'][b].sum()/max(1,tot),1) for f in fam}, 'total', int(tot))
    # rows with any automation / any case / any have
    print('  rows with any auto:', frac(b&(z['n_tac_auto']>0),b),' any simp-family:', frac(b&(z['n_tac_simp']>0),b),' any case:', frac(b&(z['n_tac_case']>0),b), ' any have:', frac(b&(z['n_tac_have']>0),b))
    kw=z['keyword']
    print('  keywords:', {KW[k]: int((b&(kw==k)).sum()) for k in np.unique(kw[b])})
    # tactic depth
    print('  tactic_max_depth>=2:', frac(b&(z['tactic_max_depth']>=2),b))
# geometry selection ladder
print('\n===== geometry selection (row kept iff target_len<=lt and proof_len<=ly and n_premises<=k)')
lad=[(128,384,64),(256,512,64),(256,1024,128),(512,1024,128),(1024,2048,208),(8192,16384,208)]
tl=z['target_len']; pl=z['proof_len']; npm=z['n_premises']
for (lt,ly,k) in lad:
    keep=(tl<=lt)&(pl<=ly)&(npm<=k)
    s=f"lt={lt} ly={ly} k={k}: kept {int(keep.sum())} ({100*keep.mean():.1f}%)  "
    comp={ROLE[r]: round(100*(keep&(role==r)).sum()/keep.sum(),1) for r in ROLE}
    kept_frac={ROLE[r]: round(100*(keep&(role==r)).sum()/(role==r).sum(),1) for r in ROLE}
    print(s, 'role share of kept', comp, '| kept frac per role', kept_frac)
