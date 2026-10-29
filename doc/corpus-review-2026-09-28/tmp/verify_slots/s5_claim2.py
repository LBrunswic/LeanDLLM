"""verify_slots — CLAIM 2: type declarations filed under an auxiliary's name.

Population: every decl in canon_v9/records.jsonl whose `keyword` is structure / class / inductive
(the extractor's `_keyword_of`, so `class inductive` counts as class). For each, the WRITTEN name is
the record's own `source_name` (the declId text the parser saw), and the record is "own-named" iff
the elaborator `full_name` is that written name, possibly namespace-qualified. Otherwise the suffix
by which full_name extends the written name is tabulated (.rec, .mk, …).

Both the whole append log and the canonical view (last line per module) are counted, and so is the
consequence for the corpus: which cited TYPE names have no record at all (so the slot is a bank
type), and which cited AUXILIARY names are rendered from the type's source text.
"""
import json, pickle, random, re, sys, time
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np

T0 = time.time()
OUT = Path("/data/scmd/scratch/v5c-review/tmp/verify_slots")
rx = pickle.load(open(OUT / "records_extract.pkl", "rb"))
typedecls, line_mod, prem = rx["typedecls"], rx["line_mod"], rx["prem"]
mismatch, kw_total, kw_mis = rx["mismatch"], rx["kw_total"], rx["kw_mis"]
pp_names = pickle.load(open(OUT / "pp_names.pkl", "rb"))
names = pickle.load(open(OUT / "names.pkl", "rb"))["names"]
idx = np.load(OUT / "idx.npz"); occ = idx["occ"]; name_id = idx["name_id"]; row_of_slot = idx["row_of_slot"]
ren = np.load(OUT / "render.npz"); srcs = ren["srcs"]
shard_txt = pickle.load(open(OUT / "render_txt.pkl", "rb"))["shard_txt"]
nid_of = {n: i for i, n in enumerate(names)}
UNIV = re.compile(r"\.\{[^}]*\}$")

last_line = {}
for li, (mod, lib, nd) in enumerate(line_mod):
    last_line[mod] = li
canon_lines = set(last_line.values())
n_superseded_lines = len(line_mod) - len(canon_lines)


def classify(full, src):
    w = UNIV.sub("", (src or "").strip())
    if w.startswith("_root_."):
        w = w[7:]
    if full == w or full.endswith("." + w):
        return "own", w, ""
    # full = <qualified written> . <suffix>
    k = full.find(w + ".") if w else -1
    while k > 0 and full[k - 1] != ".":
        k = full.find(w + ".", k + 1)
    if w and (k == 0 or (k > 0 and full[k - 1] == ".")):
        return "aux", w, full[k + len(w) + 1:]
    return "other", w, ""


res = {"records_lines": len(line_mod), "canonical_lines": len(canon_lines),
       "superseded_lines": n_superseded_lines, "typedecl_records": len(typedecls)}
for view in ("all_lines", "canonical_lines"):
    c_kw, c_cls, c_suffix = Counter(), Counter(), Counter()
    for t in typedecls:
        if view == "canonical_lines" and t["line"] not in canon_lines:
            continue
        cls, w, sfx = classify(t["full_name"], t["source_name"])
        c_kw[t["keyword"]] += 1
        c_cls[(t["keyword"], cls)] += 1
        if cls == "aux":
            c_suffix[sfx] += 1
    tot = sum(c_kw.values())
    own = sum(v for (k, c), v in c_cls.items() if c == "own")
    res[view] = {"n": tot, "own_named": own, "own_frac": round(own / tot, 4),
                 "by_keyword": {k: {c: c_cls[(k, c)] for c in ("own", "aux", "other")} for k in sorted(c_kw)},
                 "aux_suffix": c_suffix.most_common(20)}

# the type's own full name, and what the corpus does with it
type_names = {}   # type full name -> (record full_name, keyword, source_name)
aux_names = {}    # aux record full_name -> type full name
for t in typedecls:
    cls, w, sfx = classify(t["full_name"], t["source_name"])
    if cls == "own":
        tf = t["full_name"]
    elif cls == "aux":
        tf = t["full_name"][:len(t["full_name"]) - len(sfx) - 1]
        aux_names[t["full_name"]] = tf
    else:
        continue
    type_names.setdefault(tf, (t["full_name"], t["keyword"], t["source_name"]))

cited_types = [n for n in type_names if n in nid_of]
own_rec = [n for n in cited_types if n in prem]
c = Counter(); o = Counter()
for n in cited_types:
    nid = nid_of[n]
    kind = "record" if srcs[nid] == 0 else "bank"
    rec = prem.get(n)
    if rec is not None:
        rest = shard_txt[nid].strip()
        kind += ":empty" if not rest else ""
    c[kind] += 1; o[kind] += int(occ[nid])
res["cited_type_names"] = {"distinct": len(cited_types), "by_slot_source_premises": dict(c),
                           "by_slot_source_occ": dict(o)}
# cited type names with no own-named record but whose record sits under an aux name: slot = bank
filed_away = [n for n in cited_types if n not in prem]
res["cited_types_with_no_record_so_bank"] = {"distinct": len(filed_away),
                                             "occ": int(sum(occ[nid_of[n]] for n in filed_away)),
                                             "top": sorted(((n, int(occ[nid_of[n]]), shard_txt[nid_of[n]][:80])
                                                            for n in filed_away), key=lambda x: -x[1])[:25]}
# aux names cited: rendered from the TYPE's source
aux_cited = [n for n in aux_names if n in nid_of]
aux_from_typesrc = [n for n in aux_cited if n in prem and prem[n]["keyword"] in ("structure", "class", "inductive")]
res["aux_names_cited_rendered_from_type_source"] = {
    "distinct": len(aux_from_typesrc), "occ": int(sum(occ[nid_of[n]] for n in aux_from_typesrc)),
    "top": sorted(((n, int(occ[nid_of[n]]), shard_txt[nid_of[n]][:120]) for n in aux_from_typesrc),
                  key=lambda x: -x[1])[:25]}
# the general by_sel collision: any decl whose full_name does not end with its written name
mk = Counter(); msfx = Counter(); mex = defaultdict(list)
for (li, o_, full, src, kw, f, mod, has_pp) in mismatch:
    cls, w, sfx = classify(full, src)
    mk[kw] += 1
    key = sfx.split(".")[-1] if cls == "aux" else ("<different name>" if cls == "other" else cls)
    msfx[(kw, key)] += 1
    if len(mex[(kw, key)]) < 3:
        mex[(kw, key)].append((full, src))
res["name_mismatch_all_keywords"] = {"total_decls": int(sum(kw_total.values())), "mismatch": len(mismatch),
                                     "by_keyword": dict(mk), "kw_total": dict(kw_total),
                                     "by_keyword_suffix_top": [(f"{k}|{s}", v, mex[(k, s)]) for (k, s), v in msfx.most_common(40)]}
# mismatched records that a slot actually renders (the premise's first record is a mismatch record)
mm_first = []
for n, rec in prem.items():
    cls, w, sfx = classify(n, rec.get("source_name"))
    if cls != "own":
        mm_first.append(n)
res["slots_rendered_from_a_misfiled_record"] = {
    "distinct": len(mm_first), "occ": int(sum(occ[nid_of[n]] for n in mm_first)),
    "by_keyword": Counter(prem[n]["keyword"] for n in mm_first).most_common(),
    "rows": int(len(np.unique(row_of_slot[np.isin(name_id, np.array([nid_of[n] for n in mm_first]))]))),
    "top": sorted(((n, int(occ[nid_of[n]]), prem[n]["source_name"], prem[n]["keyword"], shard_txt[nid_of[n]][:100])
                   for n in mm_first), key=lambda x: -x[1])[:40]}
rng = random.Random(20260928)
res["sample_typedecls"] = [dict(t, cls=classify(t["full_name"], t["source_name"])) for t in rng.sample(typedecls, 25)]
res["sample_misfiled_slots"] = [(n, int(occ[nid_of[n]]), prem[n]["source_name"], prem[n]["keyword"], prem[n]["file"],
                                 prem[n]["name_pos"], (prem[n]["stmt_source"] or "")[:200], shard_txt[nid_of[n]][:160])
                                for n in rng.sample(sorted(mm_first), 25)]
json.dump(res, open(OUT / "claim2.json", "w"), indent=1, ensure_ascii=False, default=str)
print(json.dumps({k: v for k, v in res.items() if not k.startswith("sample")}, indent=1, ensure_ascii=False, default=str)[:12000])
print("done", f"{time.time()-T0:.0f}s")
