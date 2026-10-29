"""Full-corpus census of the GOLD slots' form against the DRAWABLE universe, corpus_v5c.

Uses universe.pkl (built by universe.py with the repo's own passes). A gold slot is SOURCE-rendered
when its premise has a pp_type record (it is then also drawable as a distractor, rendered by the same
`premise_rest(style=SOURCE)` call), and BANK-rendered otherwise (`premise_rest(style=HYP)`, never
drawable: `ShardSource.from_host` builds its pool from `premise_universe`'s typed names only).
Splits every gold slot by who points at it (target / proof-only / neither)."""
import json, pickle, re
from collections import Counter, defaultdict
import numpy as np
OUT = '/data/scmd/scratch/v5c-review/tmp/distractors'
SH = '/data/scmd/shards/corpus_v5c'; V = 16384
U = pickle.load(open(f'{OUT}/universe.pkl', 'rb'))
rests, bank_rests, row_deps, module_of = U['rests'], U['bank_rests'], U['row_deps'], U['module_of']
z = np.load(f'{SH}/atlas.npz'); role = z['role'].astype(int); npm = z['n_premises'].astype(int)
n = len(row_deps)
assert all(len(row_deps[i]) == npm[i] for i in range(n)), 'deps/slot count mismatch'
def keyset(stream):
    ids = np.memmap(f'{SH}/{stream}.u16', dtype=np.uint16, mode='r')
    off = np.fromfile(f'{SH}/{stream}.off', dtype=np.int64)
    pos = np.flatnonzero(ids >= V)
    row = np.searchsorted(off, pos, side='right') - 1
    return set((row * 256 + (ids[pos].astype(np.int64) - V)).tolist())
TK = keyset('target'); PK = keyset('proof')
def lib_of(name):
    m = module_of.get(name)
    if m is None:
        return 'no_record'
    for p, l in (('Mathlib.', 'mathlib'), ('P2M.', 'p2m'), ('Definitions.', 'flt_def'), ('Theorems.', 'flt_thm'),
                 ('Init.', 'core'), ('Lean.', 'core'), ('Std.', 'core'), ('Batteries.', 'batteries')):
        if m.startswith(p):
            return l
    return 'other:' + m.split('.')[0]
KW = re.compile(r'^\s*(?:@\[[^\]]*\]\s*)?(?:(?:private|protected|scoped|local|nonrec|noncomputable|partial|unsafe)\s+)*'
                r'(?:theorem|lemma|def|abbrev|instance|structure|class|inductive|opaque|axiom|irreducible_def)\b')
def rest_flags(r):
    return (bool(KW.match(r)), ('--' in r) or ('/-' in r))
names = {1: 'solution', 2: 'solution_helper', 3: 'theorem_shim', 4: 'definition_support', 5: 'library'}
# universe composition (what `random` draws from, uniformly over NAMES)
ulib = Counter(lib_of(x) for x in rests)
ukw = sum(1 for r in rests.values() if rest_flags(r)[0]); ucm = sum(1 for r in rests.values() if rest_flags(r)[1])
out = {'universe': {'n_drawable': len(rests), 'n_bank_only_gold_premises': len(bank_rests),
                    'library': dict(ulib.most_common()), 'kw_leak_frac': round(ukw / len(rests), 5),
                    'comment_frac': round(ucm / len(rests), 5)}}
flags_cache = {}
agg = defaultdict(Counter)
for i in range(n):
    rl = names[role[i]]
    for j, d in enumerate(row_deps[i]):
        key = i * 256 + j
        who = 'target' if key in TK else ('proof_only' if key in PK else 'unpointed')
        src = 'source' if d in rests else ('bank' if d in bank_rests else 'NONE')
        f = flags_cache.get(d)
        if f is None:
            r = rests.get(d) or bank_rests.get(d) or ''
            f = flags_cache[d] = (rest_flags(r), lib_of(d))
        (kw, cm), lib = f
        for grp in (rl, 'ALL'):
            c = agg[grp]
            c['slots'] += 1; c[f'who:{who}'] += 1; c[f'src:{src}'] += 1; c[f'src:{src}|who:{who}'] += 1
            c[f'lib:{lib}'] += 1; c[f'lib:{lib}|who:{who}'] += 1
            c['kw_leak'] += kw; c['comment'] += cm
            c['same_module_as_target'] += (module_of.get(d) == U['row_module'][i])
            if who == 'proof_only':
                c['po_kw_leak'] += kw; c['po_comment'] += cm
                c['po_same_module'] += (module_of.get(d) == U['row_module'][i])
for g, c in agg.items():
    s = c['slots']
    d = {'slots': s}
    for k, v in sorted(c.items()):
        if k != 'slots':
            d[k] = [v, round(v / s, 5)]
    out[g] = d
json.dump(out, open(f'{OUT}/gold_forms.json', 'w'), indent=1)
print(json.dumps(out, indent=1)[:12000])
