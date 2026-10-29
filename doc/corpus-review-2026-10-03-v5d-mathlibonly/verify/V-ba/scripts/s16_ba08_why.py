"""V-ba s16: for every v5d-ml colliding pair in the 6,000-row sample whose two constants were BOTH in
v5c's gold with DIFFERENT v5c slot texts, why v5c's texts differ (first match): one empty / one
typeless (binders, no type) / bank-vs-source form / body, comment or keyword+name / binder names
only (crude alpha-normalisation) / other. Writes out/s16_ba08_why.json."""
import json, pickle, re, collections
OUT = '/data/scmd/scratch/v5d/ml-review/verify/V-ba/out'
D = pickle.load(open(f'{OUT}/v5d.pkl', 'rb'))
C = pickle.load(open(f'{OUT}/v5c.pkl', 'rb'))
IDX = pickle.load(open(f'{OUT}/v5d_name_index.pkl', 'rb'))
sig = D['sigtext']; disp = D['disp']
ok = {d['row']: d for d in D['okrows']}
def toplevel_colon(t):
    depth = 0
    for i, ch in enumerate(t):
        if ch in '([{⦃⟨': depth += 1
        elif ch in ')]}⦄⟩': depth -= 1
        elif ch == ':' and depth == 0 and t[i + 1:i + 2] != '=': return True
    return False
BINDER = re.compile(r'([({\[⦃])\s*([^:(){}\[\]⦃⦄]*?)\s*:')
def canon(t):
    t = re.sub(r'/-.*?-/', ' ', t, flags=re.S); t = re.sub(r'--[^\n]*', ' ', t)
    names = []
    for m in BINDER.finditer(t):
        for w in m.group(2).split():
            if re.fullmatch(r"[^\W\d][\w'₀-₉]*", w) and w not in names: names.append(w)
    for k, w in enumerate(names):
        t = re.sub(r"(?<![\w.'])" + re.escape(w) + r"(?![\w'₀-₉])", f'v{k}', t)
    return ' '.join(t.split())
KW = re.compile(r'^\s*(?:@\[[^\]]*\]\s*)?(?:noncomputable\s+|protected\s+|private\s+)*(?:theorem|lemma|def|abbrev|class|structure|instance|inductive)\b')
why = collections.Counter(); ex = collections.defaultdict(list)
for ci, di in C['sample']:
    d = ok[di]; A = set(d['depth1'])
    inv = {}
    for name, t in zip(C['v5c'][ci]['deps'], C['slot_text_sample'][ci]):
        hit = [x for x in (IDX.get(name) or []) if x in A]
        if hit: inv[hit[0]] = t
    g = collections.defaultdict(list)
    for x in d['depth1']:
        if sig.get(x) is not None: g[sig[x]].append(x)
    for s, xs in g.items():
        for i in range(len(xs)):
            for j in range(i + 1, len(xs)):
                a, b = xs[i], xs[j]
                if a not in inv or b not in inv or inv[a] == inv[b]:
                    continue
                ta, tb = inv[a], inv[b]
                if not ta.strip() or not tb.strip(): k = 'empty'
                elif not toplevel_colon(ta) or not toplevel_colon(tb): k = 'typeless'
                elif ta.lstrip().startswith(':') != tb.lstrip().startswith(':'): k = 'bank_vs_source_form'
                elif any(re.search(r'--|/-', t) or KW.search(t) or re.search(r':=|\bwhere\b', t) for t in (ta, tb)): k = 'body_comment_or_keyword'
                elif canon(ta) == canon(tb): k = 'binder_names_only'
                else: k = 'other'
                why[k] += 1
                if len(ex[k]) < 5: ex[k].append([disp[a], disp[b], ta[:120], tb[:120], s[:80]])
print(json.dumps({'why': dict(why), 'total': sum(why.values())}, indent=1, ensure_ascii=False))
for k, v in ex.items():
    print('##', k)
    for e in v: print('  ', e)
json.dump({'why': dict(why), 'examples': ex}, open(f'{OUT}/s16_ba08_why.json', 'w'), indent=1, ensure_ascii=False)
