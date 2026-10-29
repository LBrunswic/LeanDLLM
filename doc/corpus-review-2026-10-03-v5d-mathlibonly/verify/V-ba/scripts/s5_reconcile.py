"""V-ba s5: reconcile BA-09's 3,313 (matched OK rows, no earlier refusal applied) with the dev view's
`gold_unrenderable: 3,385` (all 254,161 rows, after the view's earlier refusals: status,
written_out_notation, spelled_outside_reference, duplicate, gold_over_k_max with k_max = 64;
view/view.toml, scmd/data/view/build.py:210-248).

For the rows with an unrenderable depth-1 constant (my s2/s4 sets), run the view's OWN earlier
checks in the view's order, with the view's own code (ScmdbTextLayer._proof / _written_out,
compliance.unreferenced_occurrences, the dedup key of build.py:227-239), but with the name table and
signature table supplied from streamed files (the reader's whole-table helpers are never called)."""
import json, pickle, sys, collections, hashlib, time

REL = '/data/scmd/scratch/v5d/ml-review/release'
OUT = '/data/scmd/scratch/v5d/ml-review/verify/V-ba/out'
sys.path.insert(0, '/home/maxbrain/LeanDLLM-v5d-view')
from scmd.data.view import source as S
from scmd.data.compliance import RowView, unreferenced_occurrences
from scmd.lean.ambient import NameUniverse
from array import array
t0 = time.time()


def log(*a):
    print(f'[{time.time() - t0:7.1f}s]', *a, flush=True)


R = S._reader()
# ---- the database's name table, streamed (what ScmdbTextLayer.name / name_table would give) ------
c_name = array('q'); c_mod = []
intern = {}
for c in (json.loads(l) for l in open(f'{REL}/constants.jsonl')):
    c_name.append(c['name']); c_mod.append(intern.setdefault(c['module'], c['module']))
parent = array('q', [0]); kindp = bytearray(b'\0'); part = [None]
for l in open(f'{REL}/names.jsonl'):
    p, k, s = json.loads(l)[:3]
    parent.append(p); kindp.append(ord(k)); part.append(s if k == 's' else int(s))


def parts_of(i):
    out = []
    while i:
        out.append((chr(kindp[i]), part[i]))
        i = parent[i]
    return tuple(reversed(out))


DISP = [R.display_parts(R.user_parts(parts_of(c_name[i]))) for i in range(len(c_name))]
del parent, kindp, part
log('names', len(DISP))

D = pickle.load(open(f'{OUT}/v5d.pkl', 'rb'))
okrows = D['okrows']; sig = D['sigtext']
U = [d for d in okrows if any(sig.get(c) is None for c in d['depth1'])]
Urows = {d['row'] for d in U}
log('unrenderable rows (all OK)', len(U))

# ---- cheap twin candidates: equal (statement text, proof text) with an earlier OK row ---------------
okset = {d['row']: d for d in okrows}
stmt_key = {}
want_c = {(d['c'], d['stmt']) for d in okrows if d.get('stmt')}
stmt_rec = {}
for line in open(f'{REL}/text/renders.jsonl'):
    r = json.loads(line)
    k = (r['c'], r['form'])
    if k in want_c:
        stmt_key[k] = hashlib.blake2b((r.get('text') or '').encode(), digest_size=12).digest()
log('stmt hashes', len(stmt_key))
cheap = {}
trow = {}
first_with = {}
twins = collections.defaultdict(list)
for line in open(f'{REL}/text/rows.jsonl'):
    t = json.loads(line)
    if t['row'] not in okset:
        continue
    d = okset[t['row']]
    k = (stmt_key.get((d['c'], d['stmt'])), hashlib.blake2b((t.get('proof') or '').encode(), digest_size=12).digest())
    if k in first_with:
        twins[k].append(t['row'])
    else:
        first_with[k] = t['row']
    cheap[t['row']] = k
    if t['row'] in Urows:
        trow[t['row']] = t
need_twin_rows = set()
for r in Urows:
    k = cheap[r]
    grp = [first_with[k]] + twins.get(k, [])
    if len(grp) > 1 and r != grp[0]:
        need_twin_rows.update(x for x in grp if x <= r)
log('U rows with an earlier cheap twin', sum(1 for r in Urows if cheap[r] in first_with and first_with[cheap[r]] != r),
    'rows needing exact keys', len(need_twin_rows))
need = Urows | need_twin_rows
# text rows + statement renders for every needed row
for line in open(f'{REL}/text/rows.jsonl'):
    t = json.loads(line)
    if t['row'] in need_twin_rows and t['row'] not in trow:
        trow[t['row']] = t
want_s = {(okset[r]['c'], okset[r]['stmt']) for r in need}
for line in open(f'{REL}/text/renders.jsonl'):
    r = json.loads(line)
    k = (r['c'], r['form'])
    if k in want_s:
        stmt_rec[k] = r
log('stmt renders for needed rows', len(stmt_rec))

layer = S.ScmdbTextLayer(REL)
layer.name = lambda c: DISP[c]     # the view's name(), from the streamed table
universe = NameUniverse(modules=dict(zip(DISP, c_mod)), protected=frozenset(), private_modules={})
log('universe built', universe.n_public)


def dbrow(r):
    t = trow[r]; d = okset[r]
    recs = layer.db.proof_records_of(t, ('occ', 'tactic'))
    proof, tactics = layer._proof(t, recs)
    wo = layer._written_out(t, recs)
    st = S._render_refs(stmt_rec[(d['c'], d['stmt'])])
    return S.DbRow(row=r, const_id=d['c'], module=t['module'], status=t['status'], statement=st, proof=proof,
                   premises=(), references=(), tactics=tactics, written_out=wo)


def exact_key(row):
    h = hashlib.blake2b(digest_size=16)
    for tt in (row.statement, row.proof):
        h.update(tt.text.encode() + b"\0")
        h.update(repr([(x.start, x.end, x.const_id) for x in tt.refs]).encode() + b"\0")
    return h.digest()


from scmd.data.view.build import gold_of
res = collections.Counter(); examples = collections.defaultdict(list)
gold_mismatch = 0
seen_keys = {}
order = sorted(need)
built = {}
for r in order:
    built[r] = dbrow(r)
log('built', len(built))
registered = set()   # rows that reach the dedup registration (pass written_out & spelled)
for r in order:
    row = built[r]
    if row.written_out:
        res['written_out_notation'] += r in Urows
        continue
    v = RowView(row=row.row, name=DISP[row.const_id], module=row.module, source_name=DISP[row.const_id].rpartition('.')[2],
                target=row.statement.text, proof=row.proof.text, n_pointers=0,
                target_refs=row.statement.refs, proof_refs=row.proof.refs)
    sp = unreferenced_occurrences(v, universe, frozenset())
    if sp:
        if r in Urows:
            res['spelled_outside_reference'] += 1
            if len(examples['spelled']) < 10:
                examples['spelled'].append({'row': r, 'thm': DISP[row.const_id],
                                            'hits': [(h.part, h.token, h.constant, h.shape) for h in sp][:5]})
        continue
    k = exact_key(row)
    if k in seen_keys:
        if r in Urows:
            res['duplicate'] += 1
            examples['duplicate'].append({'row': r, 'first': seen_keys[k], 'thm': DISP[row.const_id]})
        continue
    seen_keys[k] = r
    if r not in Urows:
        continue
    g = gold_of(row)
    if set(g) != set(okset[r]['depth1']):
        gold_mismatch += 1
        if len(examples['gold_mismatch']) < 10:
            examples['gold_mismatch'].append({'row': r, 'view_minus_mine': [DISP[c] for c in set(g) - set(okset[r]['depth1'])],
                                              'mine_minus_view': [DISP[c] for c in set(okset[r]['depth1']) - set(g)]})
    if len(g) > 64:
        res['gold_over_k_max'] += 1
        continue
    if any(sig.get(c, None) is None for c in g):
        res['gold_unrenderable'] += 1
    else:
        res['renderable_by_view_gold'] += 1
out = {'U_all_ok': len(U), 'outcome_in_view_order': dict(res), 'gold_set_mismatch_vs_mine': gold_mismatch,
       'examples': examples}
log(json.dumps(out, ensure_ascii=False)[:3000])
json.dump(out, open(f'{OUT}/s5_reconcile.json', 'w'), indent=1, ensure_ascii=False)
