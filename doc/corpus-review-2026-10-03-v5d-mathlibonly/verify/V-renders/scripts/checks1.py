"""V-renders: small reconciliations from my pickles (+ DAG for mdata payloads).
- RND-04: rows with an internal span vs rows whose text matches hand-b's `._proof_N|._simp_N` regex
- RND-06: mdata payload keys over defeq_inst stmt renders; refusal citations of the 47 stmt mismatches
- RND-01: row 4917 by hand (references vs GOLD, slot texts)
- RND-14: reproduce the lane's 'uniform' 40 (random.Random(20261003).sample(sorted accepted stmt ids, 40))
- RND-05: refused renders' err for inferInstance / Equiv.mk
"""
import json, pickle, random, re, sys, collections
sys.path.insert(0, "/data/scmd/scratch/v5d/ml-review/verify/V-renders/scripts")
from dag import Dag  # noqa: E402

REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-renders/out"
ACC = {"exact", "alpha", "alpha_norm", "alpha_univ", "alpha_aux", "defeq_inst"}
P = pickle.load(open(f"{OUT}/consts.pkl", "rb"))
R = pickle.load(open(f"{OUT}/rscan.pkl", "rb"))
G = pickle.load(open(f"{OUT}/proofocc.pkl", "rb"))["proof_gold"]
FL = P["FL"]
B = {k: 1 << i for i, k in enumerate(FL)}
DISP, PLAIN, ROLE, FLAGS, TYPE, FULL = P["disp"], P["plain"], P["role"], P["flags"], P["type"], P["full"]
out = {}

# RND-04 reconciliation
S = R["served_info"]
cm = collections.Counter((f["internal_span"], f["internal_txt"]) for f in S.values())
out["rnd04_internal_span_vs_regex"] = {f"span={a}|regex={b}": v for (a, b), v in cm.items()}
odd = []
for i, f in S.items():
    if f["internal_span"] and not f["internal_txt"]:
        ks = [k for kd, k in f["spans"] if FLAGS[k] & B["is_internal"]]
        odd.append((i, sorted({FULL[k] for k in ks})[:3]))
out["rnd04_span_not_regex"] = odd[:60]
kinds = collections.Counter()
for i, ks in odd:
    for k in ks:
        kinds[re.sub(r"\d+$", "N", k.rsplit(".", 1)[-1])] += 1
out["rnd04_span_not_regex_kinds"] = kinds
txt_not_span = [i for i, f in S.items() if f["internal_txt"] and not f["internal_span"]]
out["rnd04_regex_not_span"] = txt_not_span[:20]

# RND-06: payloads of defeq_inst stmt mdata; citations of stmt mismatches
D = Dag()
pay = collections.Counter()
for (c, form, lvl, text, spans) in R["defeq"]:
    if form != "stmt":
        continue
    md = D.has_mdata(TYPE[c])
    if md:
        keys = set()
        for _, m in md:
            for kv in json.loads(m):
                keys.add(".".join(str(x[1]) for x in kv[0]))
        pay["|".join(sorted(keys))] += 1
out["rnd06_defeq_inst_stmt_mdata_keys"] = pay.most_common(10)
mism = {c for (c, form, lvl, st, err, ln, tries) in R["refused"] if form == "stmt" and st == "mismatch"}
nodiff = {c for (c, form, lvl, st, err, ln, tries) in R["refused"]
          if form == "stmt" and st == "mismatch" and "(no structural difference found)" in err}
q = next(c for c in nodiff if FULL[c] == "Quiver.Hom.unop_op'")
out["rnd06_quiver"] = {"c": q, "err": next(err for (c, f, l, st, err, ln, tries) in R["refused"] if c == q), "kernel": D.pp(TYPE[q], budget=400)}
tstat = []
with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
    for line in fh:
        t = json.loads(line)
        tstat.append(t["status"])
cites = collections.Counter()
rows_citing = collections.Counter()
with open(f"{REL}/rows.jsonl", encoding="utf-8") as fh:
    for i, line in enumerate(fh):
        if tstat[i] != "ok":
            continue
        row = json.loads(line)
        hit = {c for c, _, _ in row["references"] if c in mism}
        for c in hit:
            cites[c] += 1
        if hit:
            rows_citing["mismatch47"] += 1
        if hit & nodiff:
            rows_citing["nodiff42"] += 1
out["rnd06_citations"] = {"ref_pairs_to_47": sum(cites.values()), "rows": rows_citing,
                          "top": [(FULL[c], n) for c, n in cites.most_common(8)]}

# RND-01: row 4917
rs = None
with open(f"{REL}/rows.jsonl", encoding="utf-8") as fh:
    for i, line in enumerate(fh):
        if i == 4917:
            rs = json.loads(line)
            break
slot_tid, texts, rstat = R["slot_tid"], R["texts"], R["rstat"]


def slot_text(c):
    for f in ("sig", "stmt"):
        if (c, f) in rstat:
            t = slot_tid.get((c, f))
            return texts[t] if t is not None else None
    return None


gold = ({k for kd, k in S[4917]["spans"] if kd in ("head", "head_abbrev")} | set(G.get(4917, ()))) - {rs["const"]}
out["rnd01_row4917"] = {"target": FULL[rs["const"]],
                        "stmt": texts[slot_tid[(rs["const"], "stmt")]][:400],
                        "concept_refs": [(FULL[c], role, side, c in gold, slot_text(c)) for c, role, side in rs["references"]
                                         if role in ("class", "inductive", "definition")]}

# RND-14: reproduce the lane's uniform sample
ids = sorted(c for (c, f), (l, st) in rstat.items() if f == "stmt" and st in ACC)
uni = sorted(random.Random(20261003).sample(ids, 40))
out["rnd14_reproduced_uniform"] = {"n_population": len(ids), "contains_49663": 49663 in uni,
                                   "sample": [(c, FULL[c], rstat[(c, 'stmt')]) for c in uni]}

# RND-05: refusal errs
out["rnd05_refused"] = [(FULL[c], form, lvl, st, err[:250]) for (c, form, lvl, st, err, ln, tries) in R["refused"]
                        if FULL[c] in ("inferInstance", "Equiv.mk", "inferInstanceAs")]
ref_by = collections.Counter((form, st) for (c, form, lvl, st, err, ln, tries) in R["refused"])
out["rnd05_refused_by_form_status"] = {f"{a}|{b}": v for (a, b), v in ref_by.items()}
out["rnd11_refused_with_text"] = collections.Counter(form for (c, form, lvl, st, err, ln, tries) in R["refused"] if ln > 0)
json.dump(out, open(f"{OUT}/checks1.json", "w"), indent=1, ensure_ascii=False, default=list)
print(json.dumps(out, indent=1, ensure_ascii=False, default=list)[:12000])
