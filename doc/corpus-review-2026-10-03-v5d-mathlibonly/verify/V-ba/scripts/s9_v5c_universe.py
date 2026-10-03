"""V-ba s9: extract corpus_v5c's drawable universe rests for MATHLIB names from the 2026-09-28
review's universe.pkl (built with the repo's own premise_universe/premise_rest, universe.py), plus
the bank-rendered gold rests, into a small pickle for the v5c side of the BA-11 comparison."""
import pickle, collections
U = pickle.load(open('/data/scmd/scratch/v5c-review/tmp/distractors/universe.pkl', 'rb'))
mod = U['module_of']
rests = {n: r for n, r in U['rests'].items() if (mod.get(n) or '').startswith('Mathlib.')}
bank = dict(U['bank_rests'])
print('mathlib drawable', len(rests), 'all drawable', len(U['rests']), 'bank', len(bank))
pickle.dump({'rests': rests, 'bank_rests': bank, 'module_of': {n: mod.get(n) for n in rests}},
            open('/data/scmd/scratch/v5d/ml-review/verify/V-ba/out/v5c_universe_mathlib.pkl', 'wb'))
