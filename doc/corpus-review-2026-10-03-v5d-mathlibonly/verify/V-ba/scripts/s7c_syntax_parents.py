"""V-ba s7c: every `syntax`-provenance occurrence (scmd-bench's resolver, FORMAT.md 'Constants Lean
records no reference for') in the proof span of an OK row, by its recorded `parent` syntax kind;
lists the ones under binder/pattern-introducing tactics (intro, filter_upwards, contrapose, ...)."""
import json, pickle, collections
REL = '/data/scmd/scratch/v5d/ml-review/release'
OUT = '/data/scmd/scratch/v5d/ml-review/verify/V-ba/out'
D = pickle.load(open(f'{OUT}/v5d.pkl', 'rb'))
disp = D['disp']
spans = collections.defaultdict(list)
for d in D['okrows']:
    if d.get('src_span'):
        spans[d['module']].append((d['src_span'][0], d['src_span'][1], d['row'], d['c']))
par = collections.Counter(); ex = collections.defaultdict(list)
for m, ss in spans.items():
    src = None
    for line in open(f'{REL}/text/modules/{m}.jsonl', encoding='utf-8'):
        if '"syntax"' not in line:
            continue
        o = json.loads(line)
        if o['t'] != 'occ' or o.get('prov') != 'syntax' or o.get('const') is None:
            continue
        hit = [x for x in ss if x[0] <= o['s'] and o['e'] <= x[1]]
        if not hit:
            continue
        if src is None:
            src = open(f'{REL}/text/src/{m}.lean', encoding='utf-8').read()
        p = o.get('parent')
        par[p] += 1
        if len(ex[p]) < 6:
            ex[p].append({'row': hit[0][2], 'thm': disp.get(hit[0][3]), 'const': disp.get(o['const']),
                          'ctx': src[max(hit[0][0], o['s'] - 90):o['s']] + '⟦' + src[o['s']:o['e']] + '⟧' + src[o['e']:o['e'] + 40]})
print(json.dumps(par.most_common(), indent=0))
json.dump({'by_parent': par.most_common(), 'examples': ex}, open(f'{OUT}/s7c_syntax_parents.json', 'w'), indent=1, ensure_ascii=False)
