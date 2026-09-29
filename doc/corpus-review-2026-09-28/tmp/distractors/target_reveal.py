"""How much of the selection problem does the TARGET's own pointer set already solve? corpus_v5c.
Reads target.u16/proof.u16 + .off (ids >= V are pointers, id-V = dep index = gold slot j), atlas role.
Per row: T = distinct gold slots the target points at; P = distinct gold slots the proof points at."""
import json, numpy as np
sh = '/data/scmd/shards/corpus_v5c'; V = 16384
man = json.load(open(f'{sh}/manifest.json')); assert man['corpus_id'].startswith('d8edcd7502f2560e')
z = np.load(f'{sh}/atlas.npz'); role = z['role'].astype(int); g = z['n_premises'].astype(np.int64)
n = len(role)
def pairs(stream):
    ids = np.memmap(f'{sh}/{stream}.u16', dtype=np.uint16, mode='r')
    off = np.fromfile(f'{sh}/{stream}.off', dtype=np.int64)
    assert len(off) == n + 1
    pos = np.flatnonzero(ids >= V)
    row = np.searchsorted(off, pos, side='right') - 1
    slot = ids[pos].astype(np.int64) - V
    key = np.unique(row * 256 + slot)
    return key, len(pos)
tk, t_tokens = pairs('target'); pk, p_tokens = pairs('proof')
both = np.intersect1d(tk, pk)
union = np.union1d(tk, pk)
def per_row(keys):
    return np.bincount(keys // 256, minlength=n)
T = per_row(tk); P = per_row(pk); B = per_row(both); U = per_row(union)
Ponly = P - B          # proof-pointed slots the target does NOT reveal
names = {1:'solution',2:'solution_helper',3:'theorem_shim',4:'definition_support',5:'library',0:'ALL'}
out = {'corpus_id': man['corpus_id'], 'target_pointer_tokens': int(t_tokens), 'proof_pointer_tokens': int(p_tokens)}
for r, nm in names.items():
    m = np.ones(n, bool) if r == 0 else role == r
    gs = g[m].sum()
    has_p = m & (P > 0)
    d = {'rows': int(m.sum()), 'gold_slots': int(gs),
         'gold_slots_target_pointed_frac': round(float(T[m].sum()/gs), 4),
         'gold_slots_proof_pointed_frac': round(float(P[m].sum()/gs), 4),
         'gold_slots_proof_only_frac': round(float(Ponly[m].sum()/gs), 4),
         'gold_slots_unpointed_frac': round(float((g[m]-U[m]).sum()/gs), 6),
         'proof_slots_revealed_by_target_frac': round(float(B[m].sum()/max(1,P[m].sum())), 4),
         'rows_with_proof_pointer': int(has_p.sum()),
         'rows_proof_selection_all_revealed_frac': round(float(((Ponly == 0) & has_p).sum()/max(1,has_p.sum())), 4),
         'mean_proof_only_slots_per_row': round(float(Ponly[m].mean()), 3),
         'mean_target_slots_per_row': round(float(T[m].mean()), 3),
         }
    out[nm] = d
json.dump(out, open('/data/scmd/scratch/v5c-review/tmp/distractors/target_reveal.json', 'w'), indent=1)
np.savez_compressed('/data/scmd/scratch/v5c-review/tmp/distractors/target_reveal_rows.npz', T=T, P=P, B=B, U=U)
print(json.dumps(out, indent=1))
