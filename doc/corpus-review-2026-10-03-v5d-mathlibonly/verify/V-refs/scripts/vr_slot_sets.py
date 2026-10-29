"""V-refs: which constants' SLOT text (ScmdbTextLayer.signature: the sig render if one exists, else the
stmt render, only when accepted) shows (a) a constant printed with no reference span at a
duplicated delaborator position (REFS-01), (b) an unspanned notation front (REFS-02).

(a) is my Method A 'dup' occurrences (vr_render_scan.py), cleaned of the method's own false positives:
    a Name literal (`` `Nat ``, preceded by a backtick), a structure-instance field label (followed by
    ` :=`), and fronts (followed by `[` or `%`).
(b) is my Method B 'front' occurrences.
Writes out/slot_sets.json.
"""
import collections, json

REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-refs/out"
ACCEPTED = {"exact", "alpha", "alpha_norm", "alpha_univ", "alpha_aux", "defeq_inst"}

forms = collections.defaultdict(dict)
with open(f"{REL}/text/renders.jsonl", encoding="utf-8") as fh:
    for line in fh:
        r = json.loads(line)
        forms[r["c"]][r["form"]] = (r.get("text") is not None) and r["status"] in ACCEPTED
both = sum(1 for v in forms.values() if len(v) > 1)
slot_form = {c: ("sig" if "sig" in v else "stmt") for c, v in forms.items()}
slot_ok = {c: v[slot_form[c]] for c, v in forms.items()}

dup_occ = collections.defaultdict(list)
front_occ = collections.defaultdict(list)
fp = collections.Counter()
with open(f"{OUT}/unspanned.jsonl", encoding="utf-8") as fh:
    for line in fh:
        o = json.loads(line)
        c, form = o["c"], o["form"]
        off = min(60, o["s"])
        tl = o["e"] - o["s"]
        before = o["ctx"][:off]
        after = o["ctx"][off + tl:]
        if o["m"] == "A" and o["kind"] == "dup":
            if before.endswith("`"):
                fp["name_literal"] += 1
                continue
            if after.lstrip(" ").startswith(":="):
                fp["field_label"] += 1
                continue
            if after[:1] in ("[", "%"):
                fp["front"] += 1
                continue
            dup_occ[(c, form)].append((o["s"], o["tok"], o["row"], o["cat"]))
        if o["m"] == "B" and o["kind"] == "front":
            front_occ[(c, form)].append((o["s"], o["tok"] + after[:1], o["row"], o["cat"]))

S_dup = sorted({c for (c, form) in dup_occ if slot_form.get(c) == form and slot_ok.get(c)})
S_front = sorted({c for (c, form) in front_occ if slot_form.get(c) == form and slot_ok.get(c)})
by_cat = collections.Counter()
by_cat_r = collections.Counter()
for (c, form), v in dup_occ.items():
    by_cat[v[0][3]] += len(v)
    by_cat_r[v[0][3]] += 1
json.dump({"n_constants_with_render": len(forms), "n_with_two_forms": both,
           "method_A_fp_removed": fp, "dup_occ_by_cat": by_cat, "dup_renders_by_cat": by_cat_r,
           "S_dup": S_dup, "S_front": S_front,
           "dup_renders": [[c, f, len(v)] for (c, f), v in sorted(dup_occ.items())],
           "front_renders": [[c, f, len(v)] for (c, f), v in sorted(front_occ.items())]},
          open(f"{OUT}/slot_sets.json", "w"))
print("constants", len(forms), "two forms", both, "fp", dict(fp), "dup by cat", dict(by_cat), dict(by_cat_r),
      "S_dup", len(S_dup), "S_front", len(S_front))
