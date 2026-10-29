"""GOLD-slot exposure of the two render defect classes, as a view builds GOLD: a row's depth-1 set
(every constant a DENOTING span of its statement or proof names, the row's own constant excepted,
`scmd.data.view.source.DbRow.depth1`), each shown as its slot text = its `sig` render, else its `stmt`
render (`ScmdbTextLayer.signature`). Counts ok rows whose GOLD contains a constant whose slot text
carries a dup-position or notation-front defect (out/render_unref.jsonl). Output: out/gold_exposure.json."""
import collections, json, pickle, re, sys
sys.path.insert(0, "/home/maxbrain/LeanDLLM-v5d-view")
sys.path.insert(0, "/home/maxbrain/scmd-bench-v5d-reader/reader")
import scmdb_reader as R
from scmd.data.view.source import occurrence_kind, case_label_spans, DENOTING

REL = "/data/scmd/scratch/v5d/ml-review/release"
LANE = "/data/scmd/scratch/v5d/ml-review/lanes/refs"
T = pickle.load(open(f"{LANE}/out/consts.pkl", "rb"))
ACCEPTED = {"exact", "alpha", "alpha_norm", "alpha_univ", "alpha_aux", "defeq_inst"}
DEFECT = {"dup_position": "dup", "dup_text_other": "dup", "notation_front[": "notation", "notation_front%": "notation"}
defect = collections.defaultdict(set)
for u in map(json.loads, open(f"{LANE}/out/render_unref.jsonl", encoding="utf-8")):
    if u["class"] in DEFECT:
        defect[(u["c"], u["form"])].add(DEFECT[u["class"]])
forms = {}
pre = re.compile(r'^\{"c":(\d+),"err":"(?:[^"\\]|\\.)*","form":"(\w+)","level":\d+,"locals":.*"status":"(\w+)"')
with open(f"{REL}/text/renders.jsonl", encoding="utf-8") as fh:
    for line in fh:
        r = json.loads(line)
        forms.setdefault(r["c"], {})[r["form"]] = r.get("text") is not None and r.get("status") in ACCEPTED


def slot_defects(c):
    f = forms.get(c, {})
    for form in ("sig", "stmt"):
        if form in f:
            return defect.get((c, form), set()) if f[form] else set()
    return set()


bad = {c for c in forms if slot_defects(c)}
stmt = {}
with open(f"{LANE}/out/stmt_refs.jsonl", encoding="utf-8") as fh:
    for line in fh:
        s = json.loads(line)
        stmt[s["row"]] = s["den"]
ok = []
with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
    for line in fh:
        t = json.loads(line)
        if t["status"] == "ok":
            ok.append(t)
by_mod = collections.defaultdict(list)
for t in ok:
    by_mod[t["module"]].append(t)
db = R.Database(REL)
rows = collections.Counter()
pairs = collections.Counter()
consts = collections.defaultdict(set)
ex = collections.defaultdict(list)
for mod in sorted(by_mod):
    for t in by_mod[mod]:
        D = set(stmt.get(t["row"], ()))
        if not (D & bad):
            # the statement alone does not hit; read the proof only when it could
            pass
        recs = db.proof_records_of(t, ("occ", "tactic"))
        p = t["proof"]
        alts = case_label_spans(p, [(o["s"], o["e"], str(o.get("kind", ""))) for o in recs if o["t"] == "tactic"])
        for o in recs:
            if o["t"] != "occ" or o.get("const") is None:
                continue
            s, e = o["s"], o["e"]
            k = occurrence_kind(o, T["name"][o["const"]], p[s:e], before=p[max(0, s - 2):s], after=p[e:e + 4],
                                case_label=any(a <= s and e <= b for a, b in alts))
            if k in DENOTING:
                D.add(o["const"])
        D.discard(t["c"])
        hit = collections.defaultdict(set)
        for c in D & bad:
            for d in slot_defects(c):
                hit[d].add(c)
                pairs[d] += 1
                consts[d].add(c)
        for d, cs in hit.items():
            rows[d] += 1
            if len(ex[d]) < 12:
                ex[d].append({"row": t["row"], "gold": [T["name"][c] for c in sorted(cs)]})
        if hit:
            rows["any"] += 1
out = {"n_ok_rows": len(ok), "gold_rows_with_defective_slot": dict(rows), "gold_pairs": dict(pairs),
       "gold_constants": {d: len(v) for d, v in consts.items()},
       "gold_constant_names": {d: [T["name"][c] for c in sorted(v)][:60] for d, v in consts.items()},
       "examples": ex}
json.dump(out, open(f"{LANE}/out/gold_exposure.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: out[k] for k in ("gold_rows_with_defective_slot", "gold_pairs", "gold_constants")}, indent=1))
