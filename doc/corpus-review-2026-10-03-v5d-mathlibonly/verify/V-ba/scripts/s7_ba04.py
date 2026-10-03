"""V-ba s7: BA-04 re-check. Over every DENOTING proof reference of every OK row (my s2 extraction,
source coordinates), flag (i) case-label-shaped positions, (ii) notation-token-shaped positions and
(iii) `rfl` inside an rcases/obtain/rintro pattern, with detectors written here (the case-label and
notation-token tests are re-typed from the v5c review's reclass2.is_case_label and its
D_notation_token condition, the pattern test is my own). For case-label hits the governing construct
is found by scanning back for the head keyword. Seeded samples are printed for reading by hand.
Writes out/s7_ba04.json and out/s7_ba04_samples.txt."""
import json, pickle, re, random, collections

REL = '/data/scmd/scratch/v5d/ml-review/release'
OUT = '/data/scmd/scratch/v5d/ml-review/verify/V-ba/out'
D = pickle.load(open(f'{OUT}/v5d.pkl', 'rb'))
disp = D['disp']
DEN = {'term', 'field_notation', 'leading_dot', 'alias'}
M = pickle.load(open(f'{OUT}/match.pkl', 'rb'))
matched_ok = {d for _, d in M['pairs'] if M['rows'][d][4] == 'ok'}


def is_case_label(src, s):
    a = src.rfind("\n", 0, s) + 1
    pre = src[a:s]
    eol = src.find("\n", s)
    return bool(re.fullmatch(r"\s*\|\s*@?", pre)) or bool(
        re.search(r"(?:^|[^|<])\|\s*@?$", pre) and "=>" in src[s:eol if eol > 0 else len(src)])


def is_notation_token(src, s, e):
    return (s > 1 and src[s - 1] in "[⟦⸨" and e < len(src) and src[e] in "]⟧⸩" and src[s - 2] not in " \n(") \
        or (e < len(src) and src[e] in "[(⁺⁻⟮")


HEAD = re.compile(r'\b(induction|cases|rcases|obtain|match|fun|rintro|intro|nomatch|nofun|induction\'|cases\')\b|λ')


def construct(src, s, s0):
    """The head keyword governing the alternative at s: scan back over lines (within the proof span)
    until a line with smaller indentation than the alternative's `|` line holds a head keyword, or
    report 'equation' when we reach the declaration's value start (`:=` absent, `|` arms)."""
    a = src.rfind("\n", 0, s) + 1
    line = src[a:src.find("\n", s)]
    ind = len(line) - len(line.lstrip())
    # same line before the bar
    pre = src[a:s]
    m = list(HEAD.finditer(pre))
    if m and '|' in pre[m[-1].end():]:
        return m[-1].group(0), pre.strip()[:80]
    p = a - 1
    while p > s0:
        b = src.rfind("\n", 0, p) + 1
        ln = src[b:p]
        if ln.strip():
            li = len(ln) - len(ln.lstrip())
            mm = list(HEAD.finditer(ln))
            if mm and (li < ind or (li <= ind and not ln.lstrip().startswith('|'))):
                return mm[-1].group(0), ln.strip()[:80]
            if li < ind and not ln.lstrip().startswith('|'):
                return 'other:' + ln.strip()[:40], ln.strip()[:80]
        p = b - 1
    return 'equation', ''


res = collections.Counter(); cons = collections.Counter(); hits = collections.defaultdict(list)
by_mod = collections.defaultdict(list)
for d in D['okrows']:
    by_mod[d['module']].append(d)
for m, ds in by_mod.items():
    src = None
    for d in ds:
        for s, e, c, k, prov, okind in (d.get('proof_refs') or ()):
            if k not in DEN or s < 0:
                continue
            if src is None:
                src = open(f'{REL}/text/src/{m}.lean', encoding='utf-8').read()
            w = src[s:e]
            res['denoting'] += 1
            s0 = d['src_span'][0]
            rec = {'row': d['row'], 'thm': disp.get(d['c']), 'module': m, 'const': disp.get(c), 'kind': k,
                   'prov': prov, 'w': w, 'matched': d['row'] in matched_ok,
                   'line': src[src.rfind("\n", 0, s) + 1:src.find("\n", s)],
                   'ctx': src[max(s0, s - 300):s] + '⟦' + w + '⟧' + src[e:e + 120]}
            if is_case_label(src, s):
                hd, hl = construct(src, s, s0)
                rec['construct'] = hd; rec['head_line'] = hl
                hits['case'].append(rec); cons[hd.split(':')[0]] += 1
            if is_notation_token(src, s, e):
                hits['notation_token'].append(rec)
            if c is not None and disp.get(c) in ('rfl', 'Eq.refl', 'HEq.rfl', 'Iff.rfl') and w.endswith('rfl'):
                a = src.rfind("\n", 0, s) + 1
                pre = src[a:s]
                # inside an rcases-family pattern on the same logical line: head keyword then ⟨...rfl
                if re.search(r'\b(obtain|rcases|rintro|ext|intro|cases\')\b[^:=]*[⟨(|]\s*[^\n]*$', pre) and not re.search(r':=|\bwith\b.*=>', pre):
                    hits['rfl_pattern_like'].append(rec)
                res['rfl_refs'] += 1
out = {'counts': dict(res), 'n_case': len(hits['case']),
       'n_case_matched_ok': sum(r['matched'] for r in hits['case']),
       'case_constructs': dict(cons), 'n_notation_token': len(hits['notation_token']),
       'n_notation_token_matched_ok': sum(r['matched'] for r in hits['notation_token']),
       'n_rfl_pattern_like': len(hits['rfl_pattern_like'])}
rng = random.Random(20261003)
samp = {}
for k, n in (('case', 25), ('notation_token', 20), ('rfl_pattern_like', 20)):
    xs = hits[k]
    samp[k] = rng.sample(xs, min(n, len(xs)))
# also every case hit whose construct is induction/cases (the dangerous class), all of them
danger = [r for r in hits['case'] if r.get('construct') in ('induction', 'cases', "induction'", "cases'")]
out['n_case_under_induction_cases'] = len(danger)
samp['case_under_induction_cases'] = danger[:60]
samp['case_other_constructs'] = [r for r in hits['case'] if r.get('construct') not in ('equation', 'match', 'fun')]
json.dump({'summary': out, 'samples': samp}, open(f'{OUT}/s7_ba04.json', 'w'), indent=1, ensure_ascii=False)
with open(f'{OUT}/s7_ba04_samples.txt', 'w') as fh:
    for k, xs in samp.items():
        fh.write(f'\n######## {k} ({len(xs)})\n')
        for r in xs:
            fh.write(f"\n--- row {r['row']} {r['thm']} | const {r['const']} [{r['kind']}/{r['prov']}] "
                     f"| construct {r.get('construct')} | head: {r.get('head_line')}\n{r['ctx']}\n")
print(json.dumps(out, indent=1))
