"""V-ba s4: BA-08 (slot-text collisions), BA-12 (BASE sizes), BA-09 (unrenderable gold), BA-02.
Reads out/match.pkl, out/v5d.pkl, out/v5c.pkl, out/v5d_name_index.pkl. Writes out/s4.json and
out/s4_examples.json."""
import json, pickle, collections, statistics, re, random, hashlib

OUT = '/data/scmd/scratch/v5d/ml-review/verify/V-ba/out'
M = pickle.load(open(f'{OUT}/match.pkl', 'rb'))
D = pickle.load(open(f'{OUT}/v5d.pkl', 'rb'))
C = pickle.load(open(f'{OUT}/v5c.pkl', 'rb'))
IDX = pickle.load(open(f'{OUT}/v5d_name_index.pkl', 'rb'))
pairs, rows = M['pairs'], M['rows']
okrows = D['okrows']; sig = D['sigtext']; disp = D['disp']
ok_by_row = {d['row']: d for d in okrows}
v5c = C['v5c']
res = {}; ex = {}


def stats(xs):
    xs = sorted(xs)
    n = len(xs)
    return {'n': n, 'mean': round(sum(xs) / n, 4), 'median': xs[n // 2], 'p90': xs[int(0.9 * n)],
            'max': xs[-1], 'zero': sum(1 for x in xs if x == 0)}


def v5d_groups(d):
    g = collections.defaultdict(list)
    for c in d['depth1']:
        t = sig.get(c)
        if t is not None:
            g[t].append(c)
    return [v for v in g.values() if len(v) > 1]


def v5c_groups(ci):
    r = v5c[ci]
    g = collections.defaultdict(list)
    for name, h in zip(r['deps'], r['slot_hash']):
        g[h].append(name)
    return [v for v in g.values() if len(set(v)) > 1]


def npairs(groups):
    return sum(len(v) * (len(v) - 1) // 2 for v in groups)


ok_pairs = [(c, d) for c, d in pairs if rows[d][4] == 'ok']
res['matched_ok'] = len(ok_pairs)

# ---- BA-08 on the whole matched OK population -------------------------------------------------------
a_rows = b_rows = a_pairs = b_pairs = 0
a_tot_pairs = b_tot_pairs = 0
for ci, di in ok_pairs:
    d = ok_by_row[di]
    ga = v5d_groups(d); gb = v5c_groups(ci)
    if ga:
        a_rows += 1; a_pairs += npairs(ga)
    if gb:
        b_rows += 1; b_pairs += npairs(gb)
    na = sum(1 for c in d['depth1'] if sig.get(c) is not None)
    nb = len(v5c[ci]['deps'])
    a_tot_pairs += na * (na - 1) // 2; b_tot_pairs += nb * (nb - 1) // 2
res['BA08_full'] = {'v5d_rows_with_collision': a_rows, 'v5d_frac': round(a_rows / len(ok_pairs), 4),
                    'v5d_pairs': a_pairs, 'v5d_all_within_row_pairs': a_tot_pairs,
                    'v5d_pair_rate': round(a_pairs / a_tot_pairs, 5),
                    'v5c_rows_with_collision': b_rows, 'v5c_frac': round(b_rows / len(ok_pairs), 4),
                    'v5c_pairs': b_pairs, 'v5c_all_within_row_pairs': b_tot_pairs,
                    'v5c_pair_rate': round(b_pairs / b_tot_pairs, 5)}
print('BA08 full', res['BA08_full'], flush=True)


# ---- name join v5c dep -> v5d const ---------------------------------------------------------------
def to_v5d(name):
    xs = IDX.get(name)
    if not xs:
        return None
    return xs[0] if len(xs) == 1 else tuple(xs)


# ---- the seeded sample -----------------------------------------------------------------------------
sample = C['sample']; stext = C['slot_text_sample']
COMMENT = re.compile(r'--|/-')
BODY = re.compile(r':=|\bwhere\b|\| ')
KW = re.compile(r'^\s*(?:@\[[^\]]*\]\s*)?(?:noncomputable\s+|protected\s+|private\s+|nonrec\s+)*'
                r'(?:theorem|lemma|def|abbrev|class|structure|instance|inductive|axiom|opaque)\b')
BINDER = re.compile(r'([({\[⦃])\s*([^:(){}\[\]⦃⦄]*?)\s*:')


def canon_binders(t):
    """v5c slot text with comments dropped, whitespace collapsed, and binder names renamed by first
    appearance (a crude alpha-normalisation of a SOURCE signature)."""
    t = re.sub(r'/-.*?-/', ' ', t, flags=re.S)
    t = re.sub(r'--[^\n]*', ' ', t)
    names = []
    for m in BINDER.finditer(t):
        for w in m.group(2).split():
            if re.fullmatch(r"[^\W\d][\w'₀-₉]*", w) and w not in names:
                names.append(w)
    for k, w in enumerate(names):
        t = re.sub(r"(?<![\w.'])" + re.escape(w) + r"(?![\w'₀-₉])", f'v{k}', t)
    return ' '.join(t.split())


def toplevel_colon(t):
    depth = 0
    for i, ch in enumerate(t):
        if ch in '([{⦃⟨':
            depth += 1
        elif ch in ')]}⦄⟩':
            depth -= 1
        elif ch == ':' and depth == 0 and t[i + 1:i + 2] != '=':
            return True
    return False


s_a_rows = s_b_rows = 0
size_a = []; size_b = []
cont_occ = cont_tot = 0
same_set = v5d_larger = 0
unmapped = collections.Counter()
common_a_rows = common_b_rows = 0
common_a_pairs = common_b_pairs = 0
common_tot_pairs = 0
pair_kinds = collections.Counter()
pair_examples = collections.defaultdict(list)
bysize = collections.defaultdict(lambda: [0, 0, 0, 0])  # size bucket -> [n_a, coll_a, n_b, coll_b]
v5c_coll_kinds = collections.Counter(); v5c_coll_examples = collections.defaultdict(list)
for ci, di in sample:
    d = ok_by_row[di]
    dep = v5c[ci]['deps']
    texts = stext[ci]
    ga = v5d_groups(d); gb = v5c_groups(ci)
    s_a_rows += bool(ga); s_b_rows += bool(gb)
    A = [c for c in d['depth1']]
    size_a.append(len(A)); size_b.append(len(dep))
    for k in (len(A),):
        bk = min(k // 4 * 4, 40)
        bysize[bk][0] += 1; bysize[bk][1] += bool(ga)
    bk = min(len(dep) // 4 * 4, 40)
    bysize[bk][2] += 1; bysize[bk][3] += bool(gb)
    Aset = set(A)
    mapped = {}
    for name, t in zip(dep, texts):
        x = to_v5d(name)
        if x is None:
            unmapped['none'] += 1
            continue
        if isinstance(x, tuple):
            hit = [y for y in x if y in Aset]
            x = hit[0] if hit else x[0]
            unmapped['ambiguous'] += 1
        mapped[name] = (x, t)
        cont_tot += 1
        cont_occ += x in Aset
    unmapped['total'] += len(dep)
    bset = {x for x, _ in mapped.values()}
    if bset == Aset:
        same_set += 1
    elif bset < Aset:
        v5d_larger += 1
    # common constants: in v5c gold AND v5d depth-1, with an accepted v5d signature
    common = [(name, x, t) for name, (x, t) in mapped.items() if x in Aset and sig.get(x) is not None]
    na = collections.defaultdict(set); nb = collections.defaultdict(set)
    for name, x, t in common:
        na[sig[x]].add(x); nb[t].add(x)
    pa = sum(len(v) * (len(v) - 1) // 2 for v in na.values() if len(v) > 1)
    pb = sum(len(v) * (len(v) - 1) // 2 for v in nb.values() if len(v) > 1)
    common_a_rows += pa > 0; common_b_rows += pb > 0
    common_a_pairs += pa; common_b_pairs += pb
    common_tot_pairs += len(common) * (len(common) - 1) // 2
    # every v5d colliding pair: why does it collide, what did v5c show
    inv = {x: (name, t) for name, (x, t) in mapped.items()}
    for grp in ga:
        for i in range(len(grp)):
            for j in range(i + 1, len(grp)):
                x, y = grp[i], grp[j]
                if x in inv and y in inv:
                    tx, ty = inv[x][1], inv[y][1]
                    if tx == ty:
                        k = 'both_in_v5c_gold:v5c_identical_too'
                    elif canon_binders(tx) == canon_binders(ty):
                        k = 'both_in_v5c_gold:v5c_differs_only_by_binder_names_or_comments'
                    else:
                        why = []
                        for tt in (tx, ty):
                            if COMMENT.search(tt):
                                why.append('comment')
                            if KW.search(tt):
                                why.append('keyword_name')
                            if BODY.search(tt):
                                why.append('body')
                        k = 'both_in_v5c_gold:v5c_differs:' + ('+'.join(sorted(set(why))) or 'other')
                elif x in inv or y in inv:
                    k = 'one_in_v5c_gold'
                else:
                    k = 'neither_in_v5c_gold'
                pair_kinds[k] += 1
                if len(pair_examples[k]) < 12:
                    pair_examples[k].append({'v5d_row': di, 'v5c_row': ci, 'thm': disp.get(d['c']),
                                             'a': disp.get(x), 'b': disp.get(y), 'v5d_sig': sig[x],
                                             'v5c_a': inv.get(x, (None, None))[1],
                                             'v5c_b': inv.get(y, (None, None))[1]})
    # every v5c colliding pair: what is the shared text, what does v5d show
    for grp in gb:
        names = sorted(set(grp))
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                ta = texts[dep.index(names[i])]
                if not ta.strip():
                    k = 'v5c_empty_text'
                elif not toplevel_colon(ta):
                    k = 'v5c_typeless'
                else:
                    k = 'v5c_typed'
                xa = mapped.get(names[i], (None,))[0]; xb = mapped.get(names[j], (None,))[0]
                sa = sig.get(xa) if xa is not None and not isinstance(xa, tuple) else None
                sb = sig.get(xb) if xb is not None and not isinstance(xb, tuple) else None
                k2 = k + (':v5d_identical' if sa is not None and sa == sb else
                          ':v5d_differs' if sa is not None and sb is not None else ':v5d_missing')
                v5c_coll_kinds[k2] += 1
                if len(v5c_coll_examples[k2]) < 8:
                    v5c_coll_examples[k2].append({'v5c_row': ci, 'v5d_row': di, 'a': names[i], 'b': names[j],
                                                  'v5c_text': ta, 'v5d_a': sa, 'v5d_b': sb})
ns = len(sample)
res['BA08_sample'] = {
    'n_rows': ns, 'seed': 20261003,
    'v5d_rows_with_collision': s_a_rows, 'v5d_frac': round(s_a_rows / ns, 4),
    'v5c_rows_with_collision': s_b_rows, 'v5c_frac': round(s_b_rows / ns, 4),
    'common_constants_only': {'v5d_text_rows': common_a_rows, 'v5d_text_frac': round(common_a_rows / ns, 4),
                              'v5c_text_rows': common_b_rows, 'v5c_text_frac': round(common_b_rows / ns, 4),
                              'v5d_text_pairs': common_a_pairs, 'v5c_text_pairs': common_b_pairs,
                              'all_pairs': common_tot_pairs},
    'v5d_colliding_pairs_by_v5c_status': dict(pair_kinds),
    'v5c_colliding_pairs_by_kind': dict(v5c_coll_kinds),
    'by_base_size_bucket': {k: {'v5d_rows': v[0], 'v5d_coll': v[1], 'v5d_rate': round(v[1] / v[0], 4) if v[0] else None,
                                'v5c_rows': v[2], 'v5c_coll': v[3], 'v5c_rate': round(v[3] / v[2], 4) if v[2] else None}
                            for k, v in sorted(bysize.items())},
}
ex['BA08_v5d_pairs'] = pair_examples; ex['BA08_v5c_pairs'] = v5c_coll_examples
# ---- BA-12 -----------------------------------------------------------------------------------------
res['BA12_sample'] = {'v5d_depth1': stats(size_a), 'v5c_gold': stats(size_b),
                      'v5c_gold_occ_in_v5d_depth1': round(cont_occ / cont_tot, 4), 'cont_occ': cont_occ,
                      'cont_tot': cont_tot, 'unmapped': dict(unmapped), 'same_set': same_set,
                      'v5d_strict_superset': v5d_larger}
sa = []; sb = []; co = ct = 0
for ci, di in ok_pairs:
    d = ok_by_row[di]; A = set(d['depth1'])
    sa.append(len(A)); sb.append(len(v5c[ci]['deps']))
    for name in v5c[ci]['deps']:
        x = to_v5d(name)
        ct += 1
        if x is None:
            continue
        if isinstance(x, tuple):
            co += any(y in A for y in x)
        else:
            co += x in A
res['BA12_full'] = {'v5d_depth1': stats(sa), 'v5c_gold': stats(sb), 'v5c_gold_occ_in_v5d_depth1': round(co / ct, 4),
                    'cont_occ': co, 'cont_tot': ct}
print('BA12', res['BA12_full'], flush=True)

# ---- BA-09: unrenderable gold --------------------------------------------------------------------
sigstat = D['sigstat']; cint = D['c_internal']


def cause(d, c):
    if cint.get(c):
        return 'internal_aux:' + ('stmt' if c in d['sside'] else 'proof')
    if disp.get(c) == 'inferInstance':
        return 'inferInstance'
    st = sigstat.get(c)
    if st is None:
        kref = {x for x, _, _ in d['refs']}
        return 'no_render:' + ('in_kernel_refs' if c in kref else 'text_only')
    return 'refused_render:' + st[0]


matched_ok_rows = {di for _, di in ok_pairs}
for label, pop in (('matched_ok', [ok_by_row[di] for di in sorted(matched_ok_rows)]), ('all_ok', okrows)):
    nrows = 0; occ = collections.Counter(); rowc = collections.Counter(); exs = collections.defaultdict(list)
    for d in pop:
        bad = [c for c in d['depth1'] if sig.get(c) is None]
        if not bad:
            continue
        nrows += 1
        cs = set()
        for c in bad:
            k = cause(d, c); occ[k] += 1; cs.add(k.split(':')[0])
            if len(exs[k]) < 6:
                exs[k].append({'row': d['row'], 'thm': disp.get(d['c']), 'const': disp.get(c), 'c': c,
                               'status': sigstat.get(c)})
        for k in cs:
            rowc[k] += 1
    res['BA09_' + label] = {'rows': nrows, 'occurrences': sum(occ.values()), 'by_cause_occ': dict(occ),
                            'rows_by_cause': dict(rowc), 'n_pop': len(pop)}
    ex['BA09_' + label] = exs
print('BA09', res['BA09_matched_ok'], res['BA09_all_ok'], flush=True)

# reconciliation with the dev view's refusal order: duplicate, gold_over_k_max (k_max 64) come before
# gold_unrenderable; spelled_outside_reference too (computed in s6).
TR = '/data/scmd/scratch/v5d/ml-review/release/text/rows.jsonl'
want = {d['row'] for d in okrows}
key_of = {}
for line in open(TR):
    t = json.loads(line)
    if t['row'] in want:
        d = ok_by_row[t['row']]
        h = hashlib.blake2b(digest_size=16)
        h.update((t.get('proof') or '').encode() + b'\0')
        h.update(repr([c for c in d['depth1']]).encode())
        key_of[t['row']] = (h.digest(), d.get('stmt_len'))
seen = {}; dup = set()
for d in okrows:   # in row order, the view's order
    k = key_of[d['row']]
    if k in seen:
        dup.add(d['row'])
    else:
        seen[k] = d['row']
unr = [d for d in okrows if any(sig.get(c) is None for c in d['depth1'])]
res['BA09_reconcile'] = {'all_ok_unrenderable': len(unr),
                         'approx_duplicates_all_ok': len(dup),
                         'unrenderable_and_dup': sum(d['row'] in dup for d in unr),
                         'unrenderable_and_over_k64': sum(len(d['depth1']) > 64 for d in unr),
                         'over_k64_all_ok': sum(len(d['depth1']) > 64 for d in okrows),
                         'unrenderable_rows': [d['row'] for d in unr]}
print('reconcile', {k: v for k, v in res['BA09_reconcile'].items() if k != 'unrenderable_rows'}, flush=True)

# ---- BA-02 ------------------------------------------------------------------------------------------
nw = [(c, d) for c, d in pairs if rows[d][4] == 'not_written']
kinds = collections.Counter(); has_check = 0; v5c_proof_empty = 0
for ci, di in nw:
    k = D['nw_decl'].get(di)
    kinds[k[0] if k else None] += 1
    has_check += bool(k and k[1])
    v5c_proof_empty += v5c[ci]['proof_tokens'] == 0
res['BA02'] = {'matched_not_written': len(nw), 'decl_kinds': {str(k): v for k, v in kinds.items()},
               'with_check_record': has_check, 'v5c_proof_empty': v5c_proof_empty,
               'v5c_proof_tokens_stats': stats([v5c[ci]['proof_tokens'] for ci, _ in nw])}
allnw = [x for x in D['nw_instance']]
kinds2 = collections.Counter()
for i, c, m, inst in allnw:
    k = D['nw_decl'].get(i)
    kinds2[(k[0] if k else None, inst)] += 1
res['BA02']['all_not_written_by_declkind_instanceflag'] = {str(k): v for k, v in kinds2.most_common()}
print('BA02', json.dumps(res['BA02'])[:2000], flush=True)
json.dump(res, open(f'{OUT}/s4.json', 'w'), indent=1, ensure_ascii=False)
json.dump(ex, open(f'{OUT}/s4_examples.json', 'w'), indent=1, ensure_ascii=False)
