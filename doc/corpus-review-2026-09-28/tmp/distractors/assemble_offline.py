"""Assemble corpus_v5c rows OFFLINE with the repo's own `scmd.data.assemble.assemble` — the call
`ScmdDataset.__getitem__` makes — and measure what BASE would be. No GPU, no Lean, nothing written
outside this scratch dir.

The pipeline is `ShardSource.from_host`'s, with three deliberate deviations, each stated:
  (1) the reader is opened with check_geometry=False (from_host's ShardReader refuses the v5c
      geometry — that refusal is itself a finding);
  (2) gold deps come from the build's (module, name) key, not from `load_deps` (from_host's
      name-keyed map — measured separately);
  (3) slot rests are tokenised lazily on demand with the SAME `encode_continuation(...)[:lp-name_lp]`
      `build_slot_tokens` applies, at the shard's own lp=256 (from_host would use schemas.LP=80).
hard=() — no corpus_v5c hard-negative cache exists (from_host would fall back to corpus_v2's).
"""
import json, pickle, sys, time, math, random
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path.cwd()))
from scmd.common.paths import load_host_config
from scmd.data.shard import ShardReader
from scmd.data.distractors import PremisePools, DistractorError, RANDOM, SIBLING, RETRIEVAL_HARD
from scmd.data.assemble import assemble
from scmd.data.cli import _name_pool
from scmd.tok.hf import LeanTokenizer
from scmd.tok.align import encode_continuation

OUT = Path('/data/scmd/scratch/v5c-review/tmp/distractors')
SH = Path('/data/scmd/shards/corpus_v5c')
PER_ROLE = int(sys.argv[1]) if len(sys.argv) > 1 else 150
SEED = 20260929
t0 = time.time()
U = pickle.load(open(OUT / 'universe.pkl', 'rb'))
rests, bank_rests, row_deps, module_of, row_module = (U['rests'], U['bank_rests'], U['row_deps'],
                                                      U['module_of'], U['row_module'])
print('universe loaded', len(rests), round(time.time() - t0, 1), flush=True)
pools = PremisePools.build(module_of, drawable=set(rests))
print('pools built', len(pools.universe), round(time.time() - t0, 1), flush=True)
reader = ShardReader(SH, check_geometry=False)
assert reader.manifest.corpus_id.startswith('d8edcd7502f2560e')
G = reader.manifest.geometry
V, LP, BUDGET = G.vocab_size, G.lp, G.lp - G.name_lp
tok = LeanTokenizer.from_artifact('ms16k')
cfg = load_host_config()
names, table = _name_pool(cfg, tok, seed=0)
print('name pool', len(names), 'max tokens', names.name_lp, round(time.time() - t0, 1), flush=True)

class LazySlots(dict):
    def get(self, nm, default=None):
        if nm in self:
            return self[nm]
        r = rests.get(nm)
        if r is None:
            return default
        t = encode_continuation(tok, r)[:BUDGET]
        self[nm] = t
        return t
slot_tokens = LazySlots()
z = np.load(SH / 'atlas.npz'); role = z['role'].astype(int)
rng = np.random.default_rng(SEED)
sample = []
for r in (1, 2, 3, 4, 5):
    idx = np.flatnonzero(role == r)
    sample += [(int(x), 'strat') for x in sorted(rng.choice(idx, size=min(PER_ROLE, len(idx)), replace=False))]
N_UNI = int(sys.argv[2]) if len(sys.argv) > 2 else 0
sample += [(int(x), 'uniform') for x in sorted(rng.choice(len(role), size=N_UNI, replace=False))]
ROLE = {1: 'solution', 2: 'solution_helper', 3: 'theorem_shim', 4: 'definition_support', 5: 'library'}
LIBP = (('Mathlib.', 'mathlib'), ('P2M.', 'p2m'), ('Definitions.', 'flt_def'), ('Theorems.', 'flt_thm'),
        ('Init.', 'core'), ('Lean.', 'core'), ('Std.', 'core'), ('Batteries.', 'batteries'))
def lib_of(name):
    m = module_of.get(name)
    if m is None or name in bank_rests and name not in rests:
        return 'bank_only'
    for p, l in LIBP:
        if m.startswith(p):
            return l
    return 'other'
COLON = tok.encode_codec(' :'.replace(' ', '▁')) if False else None
import re
#: a zero-parameter "is this the bank's pretty-printed binder type" rule, fitted on nothing
HYPFORM = re.compile(r'^ : (?:∀ |[({\[⦃][^)}\]⦄]*[)}\]⦄] → )|Type u_\d|Sort u_\d|nat_lit|\binst : |\bself : ')
rows_out, fails = [], Counter()
for prog in (0.0, 1.0):
    for i, how in sample:
        ex = reader.example(i)
        ex['deps'] = list(row_deps[i])
        try:
            a = assemble(ex, pools=pools, slot_tokens=slot_tokens, vocab_size=V, names=names, hard=(),
                         progress=prog, seed=0, epoch=0, example_id=i, lp=LP)
        except DistractorError as e:
            fails[(prog, how, ROLE[role[i]], 'DistractorError')] += 1
            continue
        tptr = {int(x) - V for x in a.target if x >= V}
        pptr = {int(x) - V for x in a.proof if x >= V}
        tgt_tokens = set(int(x) for x in a.target if 7 < x < V)
        slots = []
        for s in range(a.k):
            nm, tier = a.names[s], a.tiers[s]
            prem = [int(t) for t in a.premises[s]]
            # the rest = the slot minus its randomised name's tokens
            nlen = len(tok.encode(a.slot_names[s]))
            rest = prem[nlen:]
            rs = set(rest)
            cont = (len(rs & tgt_tokens) / len(rs)) if rs else 0.0
            sib_src = ''
            if tier == SIBLING:
                sib_src = 'module' if len(pools.by_module.get(pools.module_of.get(a.decl, ''), ())) >= 4 else 'namespace'
            txt = rests.get(nm) if nm in rests else bank_rests.get(nm, '')
            slots.append({'name': nm, 'hypform': bool(HYPFORM.search(txt)), 'p2m_text': 'P2M' in txt, 'tier': tier, 'gold': tier == 'gold', 't': s in tptr, 'p': s in pptr, 'nlen': nlen, 'sib': sib_src,
                          'bank': nm in bank_rests and nm not in rests, 'lib': lib_of(nm),
                          'same_mod': module_of.get(nm) == row_module[i],
                          'rest_len': len(rest), 'at_cap': len(rest) >= BUDGET,
                          'first': int(rest[0]) if rest else -1, 'cont': round(cont, 4)})
        rows_out.append({'row': i, 'how': how, 'role': ROLE[role[i]], 'prog': prog, 'k': a.k, 'k_drawn': a.k_drawn,
                         'n_gold': len(a.slot_of), 'want': a.tier_want, 'ceil': a.tier_ceiling,
                         'slots': slots})
    print('progress', prog, 'done', len(rows_out), round(time.time() - t0, 1), flush=True)
json.dump({'corpus_id': reader.manifest.corpus_id, 'seed': SEED, 'per_role': PER_ROLE, 'budget': BUDGET,
           'lp': LP, 'fails': {'|'.join(map(str, k)): v for k, v in fails.items()}, 'rows': rows_out,
           'n_tokenised_distractor_rests': len(slot_tokens)},
          open(OUT / 'assembled.json', 'w'))
print('fails', dict(fails), 'wall', round(time.time() - t0, 1))
