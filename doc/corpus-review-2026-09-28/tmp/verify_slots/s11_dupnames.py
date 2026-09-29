"""Beyond the five claims: a slot's text is chosen by NAME (`premise_universe`, scmd/data/cli.py:174-180:
the first record carrying the name and a pp_type), while BASE is chosen by (module, name). When one
name is declared in several modules, is a row's slot rendered from ANOTHER module's declaration?

The precise test uses only facts the row itself fixes: if the row's OWN module declares the premise
name, the proof's reference is to that declaration (a module's own declaration is what its proofs
name), so a slot rendered from a record in any other module is the wrong declaration's text.
"""
import json, pickle, random, sys, time
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np

T0 = time.time()
OUT = Path("/data/scmd/scratch/v5c-review/tmp/verify_slots")
RECORDS = Path("/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl")
meta = pickle.load(open(OUT / "names.pkl", "rb")); names, mods = meta["names"], meta["mods"]
need = set(names)
recs = defaultdict(list)       # name -> [(module, is_private, has_pp, ordinal)]
ordinal = 0
with RECORDS.open("r", encoding="utf-8") as fh:
    for line in fh:
        r = json.loads(line)
        for d in r.get("decls") or ():
            n = d.get("full_name")
            if n in need:
                recs[n].append((d.get("module") or r.get("module") or "", bool(d.get("is_private")),
                                bool(d.get("pp_type")), ordinal, (d.get("stmt_source") or "")))
            ordinal += 1
print("records pass", f"{time.time()-T0:.0f}s", flush=True)
idx = np.load(OUT / "idx.npz"); name_id, row_of_slot, occ, modcol = idx["name_id"], idx["row_of_slot"], idx["occ"], idx["modcol"]
srcs = np.load(OUT / "render.npz")["srcs"]
first_mod = {}
multi = set()
for n, lst in recs.items():
    pp = [x for x in lst if x[2]]
    if pp:
        first_mod[n] = pp[0][0]
    if len({x[0] for x in pp}) > 1:
        multi.add(n)
res = {"cited_names_with_records_in_2plus_modules": len(multi),
       "their_slot_occurrences": int(sum(occ[i] for i, n in enumerate(names) if n in multi))}
wrong = Counter(); wrong_priv = Counter(); ex = []
wrong_rows = set()
own_decl = {}   # (module, name) -> True
for n in multi:
    for (m, p, h, o, s) in recs[n]:
        if h:
            own_decl[(m, n)] = (p, s)
n_occ_checked = 0
for s in range(len(name_id)):
    n = names[name_id[s]]
    if n not in multi:
        continue
    rm = mods[modcol[row_of_slot[s]]]
    n_occ_checked += 1
    if (rm, n) in own_decl and first_mod.get(n) != rm:
        wrong[n] += 1
        wrong_rows.add(int(row_of_slot[s]))
        if own_decl[(rm, n)][0]:
            wrong_priv[n] += 1
        if len(ex) < 400:
            ex.append((int(row_of_slot[s]), n, rm, first_mod.get(n)))
res["slot_occ_with_multi_module_name"] = n_occ_checked
res["slot_occ_rendered_from_another_module_although_row_module_declares_it"] = int(sum(wrong.values()))
res["... of which the row module's declaration is private"] = int(sum(wrong_priv.values()))
res["distinct_premises"] = len(wrong)
res["rows"] = len(wrong_rows)
res["top"] = wrong.most_common(20)
rng = random.Random(20260928)
samp = rng.sample(ex, min(20, len(ex)))
res["samples"] = []
for (r, n, rm, fm) in samp:
    own = [x for x in recs[n] if x[0] == rm and x[2]][0]
    first = [x for x in recs[n] if x[2]][0]
    res["samples"].append({"row": r, "premise": n, "row_module": rm, "rendered_from_module": fm,
                           "own_stmt": own[4], "rendered_stmt": first[4]})
json.dump(res, open(OUT / "dupnames.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps({k: v for k, v in res.items() if k != "samples"}, indent=1, ensure_ascii=False))
# how many of the wrongly-sourced occurrences carry a DIFFERENT statement text (whitespace-normalised,
# `_root_.` written-name prefix ignored) — i.e. the slot shows another declaration's statement
import re as _re
def norm(s):
    s = " ".join(s.split())
    return _re.sub(r"_root_\.", "", s)
diff_occ = Counter(); same_occ = Counter()
for s in range(len(name_id)):
    n = names[name_id[s]]
    if n not in wrong:
        continue
    rm = mods[modcol[row_of_slot[s]]]
    if (rm, n) not in own_decl or first_mod.get(n) == rm:
        continue
    own = norm(own_decl[(rm, n)][1]); first = norm([x for x in recs[n] if x[2]][0][4])
    (same_occ if own == first else diff_occ)[n] += 1
res2 = {"wrong_module_occ_same_text": int(sum(same_occ.values())), "wrong_module_occ_different_text": int(sum(diff_occ.values())),
        "different_text_distinct": len(diff_occ), "different_text_top": diff_occ.most_common(15)}
print(json.dumps(res2, indent=1, ensure_ascii=False))
res.update(res2)
json.dump(res, open(OUT / "dupnames.json", "w"), indent=1, ensure_ascii=False)
