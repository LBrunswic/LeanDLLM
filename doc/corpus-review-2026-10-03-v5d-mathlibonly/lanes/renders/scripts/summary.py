"""Aggregates for the report, from out/render_index.tsv / render_index2.tsv (no release reads), plus
one streamed pass over renders.jsonl for scoped-notation surface forms."""
import collections, json, re, sys
sys.path.insert(0, "/data/scmd/scratch/v5d/ml-review/lanes/renders/scripts")
from lib import ACCEPTED, OUT, renders
I1 = {}
with open(OUT / "render_index.tsv") as fh:
    h = fh.readline().rstrip("\n").split("\t")
    for line in fh:
        d = dict(zip(h, line.rstrip("\n").split("\t")))
        I1[(d["c"], d["form"])] = d
I2 = {}
with open(OUT / "render_index2.tsv") as fh:
    h = fh.readline().rstrip("\n").split("\t")
    for line in fh:
        d = dict(zip(h, line.rstrip("\n").split("\t")))
        I2[(d["c"], d["form"])] = d
form_tot = collections.Counter(); acc_tot = collections.Counter(); lvl = collections.Counter()
chain2 = collections.Counter(); chain3 = collections.Counter(); scm = collections.Counter(); noisy = collections.Counter()
for k, d in I1.items():
    f = d["form"]; form_tot[f] += 1
    if d["status"] not in ACCEPTED:
        continue
    acc_tot[f] += 1; lvl[(f, d["level"])] += 1
    if int(d["maxrun"]) >= 2: chain2[(f, d["level"])] += 1
    if int(d["maxrun"]) >= 3: chain3[(f, d["level"])] += 1
    d2 = I2[k]
    if int(d2["scmdb"]): scm[f] += 1
    if any(int(d2[x]) for x in ("nothead", "auxname", "internal_spans", "scmdb", "univ", "named", "at")):
        noisy[f] += 1
# scoped-notation surface forms (accepted renders)
forms = {"comp_infix": re.compile(r" ≫ "), "comp_prefix": re.compile(r"CategoryTheory\.CategoryStruct\.comp(?![\w.])"),
         "nhds_notation": re.compile(r"𝓝"), "nhds_prefix": re.compile(r"(?<![\w.])nhds(?![\w.'])"),
         "ennreal_notation": re.compile(r"ℝ≥0∞"), "ennreal_name": re.compile(r"(?<![\w.])ENNReal(?![\w.'])"),
         "nnreal_notation": re.compile(r"ℝ≥0(?!∞)"), "nnreal_name": re.compile(r"(?<![\w.])NNReal(?![\w.'])")}
sf = collections.Counter(); sf_l0 = collections.Counter()
for r in renders():
    if r["status"] not in ACCEPTED:
        continue
    t = r["text"]
    for name, rx in forms.items():
        if rx.search(t):
            sf[name] += 1
            if r["level"] == 0:
                sf_l0[name] += 1
out = {"renders_by_form": dict(form_tot), "accepted_by_form": dict(acc_tot),
       "level_share": {f"{f}|L{l}": round(v / acc_tot[f], 4) for (f, l), v in sorted(lvl.items())},
       "level_count": {f"{f}|L{l}": v for (f, l), v in sorted(lvl.items())},
       "coercion_chain_ge2": {f"{f}|L{l}": v for (f, l), v in sorted(chain2.items())},
       "coercion_chain_ge3": {f"{f}|L{l}": v for (f, l), v in sorted(chain3.items())},
       "renders_with_scmdb_name": dict(scm), "renders_noisy_any": dict(noisy),
       "noisy_share": {f: round(noisy[f] / acc_tot[f], 4) for f in acc_tot},
       "scoped_surface_forms_accepted": dict(sf), "scoped_surface_forms_L0": dict(sf_l0)}
json.dump(out, open(OUT / "summary.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(out, indent=1, ensure_ascii=False))
