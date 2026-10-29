"""The same zero-parameter surface ranker on corpus_v2 (9831f3a0501bc66a), assembled by the same repo code
(hard=(), as every pre-S32 run trained), so v5c's figures have a baseline. No Lean, nothing written outside scratch."""
import argparse, json, re, sys, time
from collections import Counter
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path.cwd()))
from scmd.common.paths import load_host_config
from scmd.data.cli import _corpus_inputs, premise_universe, _modules_of, _name_pool, hypo_bank_path
from scmd.data.premise import SOURCE, HYP, premise_rest
from scmd.data.distractors import PremisePools, DistractorError
from scmd.data.assemble import assemble
from scmd.data.shard import ShardReader
from scmd.lean.hypo import load_bank
from scmd.tok.corpus import load_deps
from scmd.tok.hf import LeanTokenizer
from scmd.tok.align import encode_continuation
t0 = time.time()
cfg, records, deps_path = _corpus_inputs(argparse.Namespace(host='', records='', deps='', shard='corpus_v2'))
reader = ShardReader(Path(cfg.shard_root) / 'corpus_v2')
print('inputs', records, deps_path, reader.manifest.corpus_id[:16], flush=True)
types, _ = premise_universe(records, deps_path)
rests = {n: premise_rest(n, pp, style=SOURCE, stmt_source=src) for n, (pp, src) in types.items()}
module_of = _modules_of(records, set(rests) | set(reader.decls))
bank = {n: r.hyp_type for n, r in load_bank(hypo_bank_path(cfg)).items()}
deps_by = load_deps(deps_path)
pools = PremisePools.build(module_of, drawable=set(rests))
tok = LeanTokenizer.from_artifact('ms16k')
names, _t = _name_pool(cfg, tok, seed=0)
G = reader.manifest.geometry; V = G.vocab_size; BUDGET = G.lp - G.name_lp
print('universe', len(rests), 'bank', len(bank), round(time.time() - t0, 1), flush=True)
class Lazy(dict):
    def get(self, nm, default=None):
        if nm in self: return self[nm]
        r = rests.get(nm)
        if r is None: return default
        self[nm] = t = encode_continuation(tok, r)[:BUDGET]; return t
st = Lazy()
HYPFORM = re.compile(r'^ : (?:∀ |[({\[⦃][^)}\]⦄]*[)}\]⦄] → )|Type u_\d|Sort u_\d|nat_lit|\binst : |\bself : ')
rng = np.random.default_rng(20260929)
sample = sorted(int(x) for x in rng.choice(len(reader), size=2000, replace=False))
def rprec(R, key):
    hit = tot = 0; ch = []
    for slots in R:
        pos = [s for s in slots if s['gold'] and s['p']]
        m = len(pos)
        if not m or m == len(slots): continue
        top = sorted(slots, key=key, reverse=True)[:m]
        hit += sum(1 for s in top if s['gold'] and s['p']); tot += m; ch.append(m / len(slots))
    return round(hit / tot, 4), round(float(np.mean(ch)), 4)
res = {'corpus_id': reader.manifest.corpus_id[:16]}
for prog in (0.0, 1.0):
    R = []; c = Counter()
    for i in sample:
        ex = reader.example(i); ex['deps'] = list(deps_by.get(ex['decl'], ()))
        try:
            a = assemble(ex, pools=pools, slot_tokens=st, vocab_size=V, names=names, hard=(), progress=prog,
                         seed=0, epoch=0, example_id=i, lp=G.lp)
        except DistractorError:
            c['fail'] += 1; continue
        pptr = {int(x) - V for x in a.proof if x >= V}
        tgt = set(int(x) for x in a.target if 7 < x < V)
        slots = []
        for s in range(a.k):
            nm = a.names[s]; nlen = len(tok.encode(a.slot_names[s]))
            rest = [int(t) for t in a.premises[s]][nlen:]; rs = set(rest)
            txt = rests.get(nm) or (premise_rest(nm, bank[nm], style=HYP) if nm in bank else '')
            gold = a.tiers[s] == 'gold'
            slots.append({'gold': gold, 'p': s in pptr, 'hyp': bool(HYPFORM.search(txt)), 'bank': nm not in rests,
                          'cont': len(rs & tgt) / len(rs) if rs else 0.0, 'len': len(rest)})
            c['gold' if gold else 'dis'] += 1
            c[('gold' if gold else 'dis') + '|hyp'] += bool(HYPFORM.search(txt))
            c[('gold' if gold else 'dis') + '|bank'] += nm not in rests
        R.append(slots)
    res[f'@{prog}'] = {'rows': len(R), 'fails': c['fail'],
                       'gold_share': round(c['gold'] / (c['gold'] + c['dis']), 4),
                       'gold_bank_rate': round(c['gold|bank'] / c['gold'], 4), 'gold_hypform_rate': round(c['gold|hyp'] / c['gold'], 4),
                       'dis_hypform_rate': round(c['dis|hyp'] / c['dis'], 4),
                       'rprec_hypform_then_cont': rprec(R, lambda s: (s['hyp'], s['cont'])),
                       'rprec_cont_only': rprec(R, lambda s: s['cont']),
                       'rprec_shorter_first': rprec(R, lambda s: -s['len'])}
json.dump(res, open('/data/scmd/scratch/v5c-review/tmp/distractors/v2_baseline.json', 'w'), indent=1)
print(json.dumps(res, indent=1), round(time.time() - t0, 1))
