"""How far the two render defect classes reach, and every notation front that tags no token.

1. Every render whose text starts an identifier followed directly by `[` or `%` (a notation front
   such as `IsOpen[`, `mfderiv[`, `MDiffAt[`, `mfderiv%`, `T%`) that NO reference span covers,
   whether or not the front is a constant's name (NC-11 can only see the ones that are): counts by
   token and by render group.
2. Slot exposure: a view shows a referenced constant's `sig` render, else its `stmt` render
   (`ScmdbTextLayer.signature`). For every ok row, its kernel `references` whose slot render carries
   a dup-position or notation-front defect (out/render_unref.jsonl), by role.
Output: out/exposure.json.
"""
import bisect, collections, json, pickle, re, sys

REL = "/data/scmd/scratch/v5d/ml-review/release"
LANE = "/data/scmd/scratch/v5d/ml-review/lanes/refs"
T = pickle.load(open(f"{LANE}/out/consts.pkl", "rb"))
ACCEPTED = {"exact", "alpha", "alpha_norm", "alpha_univ", "alpha_aux", "defeq_inst"}
DEFECT = {"dup_position": "dup", "dup_text_other": "dup", "notation_front[": "notation", "notation_front%": "notation"}
defect = collections.defaultdict(set)          # (c, form) -> {dup, notation}
for u in map(json.loads, open(f"{LANE}/out/render_unref.jsonl", encoding="utf-8")):
    if u["class"] in DEFECT:
        defect[(u["c"], u["form"])].add(DEFECT[u["class"]])
rowof = {}
with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
    for line in fh:
        t = json.loads(line)
        if t.get("stmt"):
            rowof[(t["c"], t["stmt"])] = t["status"]
FRONT = re.compile(r"(?<![\w.'₀-₉])([A-Za-z𝓘][\w'₀-₉]*)([\[%])")
LOCAL = re.compile(r"^(?:[xh][₀₁₂₃₄₅₆₇₈₉]+|x_scmdb\d+)$")
fronts = collections.Counter()
front_renders = collections.Counter()
forms = {}                                     # c -> {form: accepted?}
with open(f"{REL}/text/renders.jsonl", encoding="utf-8") as fh:
    for line in fh:
        r = json.loads(line)
        forms.setdefault(r["c"], {})[r["form"]] = r.get("text") is not None and r.get("status") in ACCEPTED
        text = r.get("text") or ""
        if "[" not in text and "%" not in text:
            continue
        group = "row:" + rowof[(r["c"], r["form"])] if (r["c"], r["form"]) in rowof else "other:" + r["form"]
        rs = sorted((sp[0], sp[1]) for sp in r["spans"] if sp[3] is not None and sp[2] in ("head", "head_abbrev", "notation"))
        st = [x[0] for x in rs]
        mx, m = [], -1
        for x in rs:
            m = max(m, x[1]); mx.append(m)
        seen = set()
        for mt in FRONT.finditer(text):
            tok, a, e = mt.group(1), mt.start(1), mt.end(1)
            if LOCAL.match(tok):
                continue
            k = bisect.bisect_right(st, a) - 1
            if k >= 0 and mx[k] >= e:
                continue
            key = tok + mt.group(2)
            fronts[(group, key)] += 1
            seen.add(key)
        for key in seen:
            front_renders[(group, key)] += 1
print("renders read", len(forms), file=sys.stderr)


def slot_form(c):
    f = forms.get(c, {})
    for form in ("sig", "stmt"):
        if form in f:
            return form if f[form] else None
    return None


rows_hit = collections.Counter()               # (defect, role) -> ok rows
pairs_hit = collections.Counter()
consts_hit = collections.defaultdict(set)
n_ok = 0
okrows = set()
with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
    for line in fh:
        t = json.loads(line)
        if t["status"] == "ok":
            okrows.add(t["row"])
with open(f"{REL}/rows.jsonl", encoding="utf-8") as fh:
    for i, line in enumerate(fh):
        if i not in okrows:
            continue
        n_ok += 1
        k = json.loads(line)
        hit = collections.defaultdict(set)
        for c, role, side in k["references"]:
            f = slot_form(c)
            if f is None:
                continue
            for d in defect.get((c, f), ()):
                hit[d].add(role)
                pairs_hit[(d, role)] += 1
                consts_hit[d].add(c)
        for d, roles in hit.items():
            rows_hit[(d, "any")] += 1
            for role in roles:
                rows_hit[(d, role)] += 1
out = {"n_ok_rows": n_ok,
       "unspanned_notation_fronts": {"|".join(k): v for k, v in fronts.most_common()},
       "renders_with_unspanned_notation_front": {"|".join(k): v for k, v in front_renders.most_common()},
       "defect_renders": {d: sum(1 for v in defect.values() if d in v) for d in ("dup", "notation")},
       "slot_exposure_rows": {"|".join(k): v for k, v in sorted(rows_hit.items())},
       "slot_exposure_pairs": {"|".join(k): v for k, v in sorted(pairs_hit.items())},
       "slot_exposure_constants": {d: len(v) for d, v in consts_hit.items()},
       "slot_exposure_constant_examples": {d: [T["name"][c] for c in sorted(v)[:30]] for d, v in consts_hit.items()}}
json.dump(out, open(f"{LANE}/out/exposure.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: out[k] for k in ("defect_renders", "slot_exposure_rows", "slot_exposure_constants")}, indent=1))
