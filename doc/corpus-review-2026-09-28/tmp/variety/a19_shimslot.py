import numpy as np
SH='/data/scmd/shards/corpus_v5c'; V=16384
z=np.load(f'{SH}/atlas.npz'); role=z['role']
pa=np.memmap(f'{SH}/proof.u16',dtype=np.uint16,mode='r'); po=np.fromfile(f'{SH}/proof.off',dtype=np.int64)
la=np.memmap(f'{SH}/premise_len.u16',dtype=np.uint16,mode='r'); lo=np.fromfile(f'{SH}/premise_len.off',dtype=np.int64)
S=np.where(role==3)[0]; last=0; atcap=0; lens=[]; tgt_ratio=[]
for i in S:
    p=np.asarray(pa[po[i]:po[i+1]]); js=sorted(set((p[p>=V]-V).tolist())); n=lo[i+1]-lo[i]
    if js==[n-1]: last+=1
    L=int(la[lo[i]+js[0]]); lens.append(L); atcap+= L>=248
lens=np.array(lens)
print(f'shims {len(S)}; proof points at exactly the LAST slot: {last} ({100*last/len(S):.2f}%)')
print(f'the pointed (solution) slot rest length: p50 {np.median(lens):.0f} p90 {np.percentile(lens,90):.0f}; at the 248 cap (truncated or exactly full): {atcap} ({100*atcap/len(S):.2f}%)')
