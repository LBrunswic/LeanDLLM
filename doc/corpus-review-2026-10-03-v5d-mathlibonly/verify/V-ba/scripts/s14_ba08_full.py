"""V-ba s14: BA-08 decomposition on the WHOLE matched OK population (178,070 rows), using v5c slot
token-sequence hashes (s3) in place of decoded text: (1) collisions restricted to the constants BOTH
corpora put in the row's BASE (v5c gold ∩ v5d depth-1), under each corpus's slot text; (2) v5d
colliding pairs by whether v5c's gold held both, one or neither constant; (3) role mix of v5d
colliding pairs; (4) the most frequent colliding signatures."""
import json, pickle, collections
OUT = '/data/scmd/scratch/v5d/ml-review/verify/V-ba/out'
M = pickle.load(open(f'{OUT}/match.pkl', 'rb'))
D = pickle.load(open(f'{OUT}/v5d.pkl', 'rb'))
C = pickle.load(open(f'{OUT}/v5c.pkl', 'rb'))
IDX = pickle.load(open(f'{OUT}/v5d_name_index.pkl', 'rb'))
sig = D['sigtext']; role = D['c_role']
ok = {d['row']: d for d in D['okrows']}
res = collections.Counter(); kinds = collections.Counter(); roles = collections.Counter(); sigs = collections.Counter()
for ci, di in M['pairs']:
    if M['rows'][di][4] != 'ok':
        continue
    d = ok[di]; A = set(d['depth1'])
    inv = {}
    for name, h in zip(C['v5c'][ci]['deps'], C['v5c'][ci]['slot_hash']):
        xs = IDX.get(name) or []
        hit = [x for x in xs if x in A]
        if hit:
            inv[hit[0]] = h
    common = [x for x in inv if sig.get(x) is not None]
    ga = collections.defaultdict(set); gb = collections.defaultdict(set)
    for x in common:
        ga[sig[x]].add(x); gb[inv[x]].add(x)
    pa = sum(len(v) * (len(v) - 1) // 2 for v in ga.values() if len(v) > 1)
    pb = sum(len(v) * (len(v) - 1) // 2 for v in gb.values() if len(v) > 1)
    res['rows'] += 1
    res['common_v5d_text_rows'] += pa > 0; res['common_v5d_text_pairs'] += pa
    res['common_v5c_text_rows'] += pb > 0; res['common_v5c_text_pairs'] += pb
    res['common_all_pairs'] += len(common) * (len(common) - 1) // 2
    g = collections.defaultdict(list)
    for x in d['depth1']:
        if sig.get(x) is not None:
            g[sig[x]].append(x)
    for t, xs in g.items():
        if len(xs) < 2:
            continue
        for i in range(len(xs)):
            for j in range(i + 1, len(xs)):
                a, b = xs[i], xs[j]
                n = (a in inv) + (b in inv)
                k = ('both' if n == 2 else 'one' if n == 1 else 'neither')
                if n == 2:
                    k += ':v5c_same' if inv[a] == inv[b] else ':v5c_differs'
                kinds[k] += 1
                roles['/'.join(sorted((role.get(a) or '?', role.get(b) or '?')))] += 1
                sigs[t] += 1
tot = sum(kinds.values())
out = {'counts': dict(res), 'v5d_pairs_total': tot,
       'v5d_pairs_by_v5c_gold_membership': {k: [v, round(v / tot, 4)] for k, v in kinds.most_common()},
       'v5d_pairs_by_roles': {k: [v, round(v / tot, 4)] for k, v in roles.most_common(12)},
       'top_colliding_signatures': [[t, v] for t, v in sigs.most_common(15)]}
print(json.dumps(out, indent=1, ensure_ascii=False))
json.dump(out, open(f'{OUT}/s14_ba08_full.json', 'w'), indent=1, ensure_ascii=False)
