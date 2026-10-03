"""V-ba s2: v5d-ml depth-1 sets, signatures and proof references by MY OWN route.

Shares no code with the lane's s04 and does not use the reader's ProofAlignment / proof_records_of:
proof references are read straight from text/modules/<M>.jsonl in SOURCE coordinates (the
declaration's value region to the command end, FORMAT.md "References in a statement and in a
proof"), classified by a re-implementation of the view's rule (scmd/data/view/source.py
occurrence_kind / case_label_spans; re-typed, not imported). Statement references are the stmt
render's head/head_abbrev spans. A slot's text is the `sig` render, else the `stmt` render, when its
status is accepted (source.py:285-294). Streams every file; no whole-table reader helper.

Writes out/v5d.pkl: per OK row (all 185,361) the depth-1 list etc., and the signature table."""
import json, pickle, sys, os, collections, time, re
from array import array

REL = '/data/scmd/scratch/v5d/ml-review/release'
OUT = '/data/scmd/scratch/v5d/ml-review/verify/V-ba/out'
LIMIT_MODULES = int(os.environ.get('LIMIT_MODULES', '0'))
ACCEPTED = {"exact", "alpha", "alpha_norm", "alpha_univ", "alpha_aux", "defeq_inst"}
t0 = time.time()


def log(*a):
    print(f'[{time.time() - t0:7.1f}s]', *a, flush=True)


# ---- constants ----------------------------------------------------------------------------------
c_name = array('q'); c_user = array('q'); c_internal = bytearray(); c_kind = []; c_role = []
c_inst = bytearray(); c_module = []
intern = {}
for c in (json.loads(l) for l in open(f'{REL}/constants.jsonl')):
    assert c['id'] == len(c_name)
    c_name.append(c['name']); c_user.append(c['user_name'] if c.get('user_name') is not None else c['name'])
    c_internal.append(1 if c['is_internal'] else 0)
    c_kind.append(intern.setdefault(c['kind'], c['kind']))
    c_role.append(intern.setdefault(c['role'], c['role']))
    c_inst.append(1 if c['is_instance'] else 0)
    c_module.append(intern.setdefault(c['module'], c['module']))
NC = len(c_name)
log('constants', NC)

# ---- names: display (as the delaborator prints, private -> user name) and joined full name -------
parent = array('q', [0]); kindp = bytearray(b'\0'); part = [None]
for l in open(f'{REL}/names.jsonl'):
    p, k, s = json.loads(l)[:3]
    parent.append(p); kindp.append(ord(k)); part.append(s if k == 's' else int(s))
log('names', len(part))


def parts_of(i):
    out = []
    while i:
        out.append((chr(kindp[i]), part[i]))
        i = parent[i]
    return tuple(reversed(out))


def _idfirst(ch):
    return ch.isalpha() or ch in '_' or ('α' <= ch <= 'ω' and ch != 'λ') or \
        ('Α' <= ch <= 'Ω' and ch not in 'ΠΣ') or ('ἀ' <= ch <= '῾') or \
        ('℀' <= ch <= '⅏') or ('\U0001d49c' <= ch <= '\U0001d59f')


sys.path.insert(0, '/home/maxbrain/scmd-bench-v5d-reader/reader')
import scmdb_reader as R  # only display_parts / user_parts (pure string functions)

disp = [None] * NC; full = [None] * NC
for i in range(NC):
    ps = parts_of(c_name[i])
    full[i] = '.'.join(str(p) for _, p in ps)
    disp[i] = R.display_parts(R.user_parts(ps))
del parent, kindp, part
log('display names built')

# ---- renders ---------------------------------------------------------------------------------------
# (c, form) -> [status, level, text, stmt_denoting(array), notation ids(array)]
rend = {}
n = 0
for r in (json.loads(l) for l in open(f'{REL}/text/renders.jsonl')):
    n += 1
    den = array('q'); note = array('q')
    if r['form'] == 'stmt':
        for s, e, k, cid, _ in sorted(r.get('spans') or (), key=lambda x: (x[0], -x[1])):
            if cid is None:
                continue
            if k in ('head', 'head_abbrev'):
                den.append(cid)
            elif k == 'notation':
                note.append(cid)
    rend[(r['c'], r['form'])] = (r['status'], r['level'], r.get('text'), den, note, r.get('err') or '')
    if n % 50000 == 0:
        log('renders', n)
log('renders done', n)


def sig_of(c):
    for f in ('sig', 'stmt'):
        r = rend.get((c, f))
        if r is not None:
            if r[2] is None or r[0] not in ACCEPTED:
                return None
            return r[2]
    return None


# ---- rows ------------------------------------------------------------------------------------------
okrows = []       # dicts
by_module = collections.defaultdict(list)
nw_instance = []  # not_written rows with instance flag: (row, c, module)
status_count = collections.Counter()
with open(f'{REL}/rows.jsonl') as fk, open(f'{REL}/text/rows.jsonl') as ft:
    for i, (lk, lt) in enumerate(zip(fk, ft)):
        k = json.loads(lk); t = json.loads(lt)
        assert t['row'] == i and t['c'] == k['const']
        status_count[t['status']] += 1
        if t['status'] == 'not_written':
            nw_instance.append((i, k['const'], t['module'], bool(k['flags'].get('instance'))))
        if t['status'] != 'ok':
            continue
        d = {'row': i, 'c': k['const'], 'module': t['module'], 'stmt': t.get('stmt'),
             'plen': len(t.get('proof') or ''),
             'refs': [(x[0], x[1], x[2]) for x in (k.get('references') or ())],
             'row_refs': t.get('row_refs') or []}
        okrows.append(d)
        by_module[t['module']].append(len(okrows) - 1)
log('rows', dict(status_count), 'ok', len(okrows), 'modules', len(by_module))


# ---- proof references from module records (source coordinates) -----------------------------------
def config_option(text, cname, before, after):
    if not text or '.' in text or not cname.endswith('.' + text):
        return False
    if before[-1:] in ('+', '-') and (len(before) < 2 or before[-2] in ' \n([⟨'):
        return True
    return before.rstrip().endswith('(') and after.lstrip().startswith(':=')


def kind_of(o, cname, text, before, after, case_label):
    if o.get('const') is None or o.get('binder'):
        return None
    prov = o.get('prov')
    if prov == 'field':
        return 'label'
    if prov == 'option':
        return 'option'
    if prov == 'auxlocal':
        return 'auxlocal'
    if prov not in ('term', 'syntax'):
        return None
    if not o.get('original'):
        return 'notation'
    if case_label:
        return 'label_case'
    if config_option(text, cname, before, after):
        return 'option'
    k = o.get('kind')
    if k == 'Lean.Parser.Term.identProj':
        return 'field_notation'
    if k == 'Lean.Parser.Term.dotIdent':
        return 'leading_dot'
    if k != 'ident':
        return 'notation'
    t = text[1:] if text.startswith('@') else text
    t = t.split('.{')[0]
    if t == cname or cname.endswith('.' + t) or t.startswith('_root_.'):
        return 'term'
    return 'alias'


DEN = {'term', 'field_notation', 'leading_dot', 'alias'}
kind_count = collections.Counter()
decl_kind_nw = collections.Counter()   # command kind of not_written instance rows
nw_by_mod = collections.defaultdict(list)
for i, c, m, inst in nw_instance:
    nw_by_mod[m].append((i, c, inst))
nw_decl = {}
mods = sorted(set(by_module) | set(nw_by_mod))
if LIMIT_MODULES:
    mods = mods[:LIMIT_MODULES]
errors = collections.Counter()
for mi, m in enumerate(mods):
    src = open(f'{REL}/text/src/{m}.lean', encoding='utf-8').read()
    decls = collections.defaultdict(list); occ = collections.defaultdict(list)
    nulltac = collections.defaultdict(list); checks = set()
    for line in open(f'{REL}/text/modules/{m}.jsonl', encoding='utf-8'):
        o = json.loads(line)
        t = o['t']
        if t == 'decl':
            for cc in o['consts']:
                decls[cc].append(o)
        elif t == 'occ':
            if o.get('const') is not None and not o.get('binder'):
                occ[o['cmd']].append(o)
        elif t == 'tactic':
            if o.get('kind') == 'null':
                tx = src[o['s']:o['e']].strip()
                if tx.startswith('|') and tx.endswith('=>'):
                    nulltac[o['cmd']].append((o['s'], o['e']))
        elif t == 'check':
            checks.add(o['const'])
    for i, c, inst in nw_by_mod.get(m, ()):
        ds = decls.get(c, [])
        nw_decl[i] = (tuple(sorted({d['kind'] for d in ds})), c in checks, len(ds))
    for j in by_module.get(m, ()):
        d = okrows[j]
        ds = [x for x in decls.get(d['c'], ()) if 'value' in x['regions']]
        if len(ds) != 1:
            errors['n_value_decls_%d' % len(ds)] += 1
            d['proof_refs'] = None
            continue
        dd = ds[0]
        s0, e0 = dd['regions']['value'][0], dd['e']
        d['decl_kind'] = dd['kind']
        d['src_span'] = (s0, e0)
        alts = [(a, b) for a, b in nulltac.get(dd['cmd'], ()) if s0 <= a and b <= e0]
        prefs = []
        for o in occ.get(dd['cmd'], ()):
            s, e = o['s'], o['e']
            if not (s0 <= s and e <= e0):
                continue
            cid = o['const']
            text = src[s:e]
            k = kind_of(o, disp[cid], text, src[max(0, s - 2):s], src[e:e + 4],
                        any(a <= s and e <= b for a, b in alts))
            kind_count[k] += 1
            if k is not None:
                prefs.append((s, e, cid, k, o.get('prov'), o.get('kind')))
        # row_refs (written-out notation, FORMAT.md): proof coordinates, keep the denoting ones
        for o in d['row_refs']:
            if o.get('const') is None or o.get('binder') or o.get('prov') not in ('term', 'syntax'):
                continue
            if o.get('original') and o.get('kind') == 'ident':
                prefs.append((-1, -1, o['const'], 'term_rowref', o.get('prov'), o.get('kind')))
        prefs.sort(key=lambda x: (x[0], -x[1]))
        d['proof_refs'] = prefs
        del d['row_refs']
    if mi % 500 == 0:
        log('module', mi, len(mods), m)
log('modules done; kinds', dict(kind_count), 'errors', dict(errors))

# ---- depth-1 and per-row facts ------------------------------------------------------------------------
ACC_CACHE = {}
need_sig = set()
for d in okrows:
    st = rend.get((d['c'], d['stmt'])) if d.get('stmt') else None
    sden = list(st[3]) if st is not None and st[2] is not None else []
    d['stmt_level'] = st[1] if st is not None else None
    d['stmt_len'] = len(st[2]) if st is not None and st[2] is not None else None
    seen = {d['c']}; order = []; sside = set(); pside = set()
    for cid in sden:
        sside.add(cid)
        if cid not in seen:
            seen.add(cid); order.append(cid)
    for s, e, cid, k, prov, okind in (d.get('proof_refs') or ()):
        if k in DEN or k == 'term_rowref':
            pside.add(cid)
            if cid not in seen:
                seen.add(cid); order.append(cid)
    sside.discard(d['c']); pside.discard(d['c'])
    d['depth1'] = order; d['sside'] = sside; d['pside'] = pside
    need_sig.update(order)
sigtext = {c: sig_of(c) for c in need_sig}
log('depth1 done; distinct depth1 constants', len(need_sig), 'with accepted sig',
    sum(v is not None for v in sigtext.values()))
# render status of each depth1 constant without an accepted signature
sigstat = {}
for c in need_sig:
    if sigtext[c] is None:
        r = rend.get((c, 'sig')) or rend.get((c, 'stmt'))
        sigstat[c] = None if r is None else (r[0], r[1], r[5][:300])
pickle.dump({'okrows': okrows, 'sigtext': sigtext, 'sigstat': sigstat,
             'disp': {c: disp[c] for c in need_sig | {d['c'] for d in okrows}},
             'full_index': None, 'nw_decl': nw_decl, 'nw_instance': nw_instance,
             'c_internal': {c: c_internal[c] for c in need_sig},
             'c_role': {c: c_role[c] for c in need_sig},
             'c_kind': {c: c_kind[c] for c in need_sig},
             'kind_count': kind_count, 'errors': errors, 'status_count': status_count},
            open(f'{OUT}/v5d.pkl', 'wb'))
# a name index for joining v5c dep names: full joined name and display name -> const ids
idx = collections.defaultdict(list)
for i in range(NC):
    idx[full[i]].append(i)
    if disp[i] != full[i]:
        idx[disp[i]].append(i)
pickle.dump(dict(idx), open(f'{OUT}/v5d_name_index.pkl', 'wb'))
# statement texts of OK rows (for the side-by-side / readability spot checks)
log('done')
