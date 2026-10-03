"""Distinct ROW counts for the two render defect classes (out/render_unref.jsonl gives occurrences),
and the union over every unspanned notation front, constant-named or not (one pass over renders).
Output: out/row_counts.json."""
import bisect, collections, json, re

REL = "/data/scmd/scratch/v5d/ml-review/release"
LANE = "/data/scmd/scratch/v5d/ml-review/lanes/refs"
rowof = {}
with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
    for line in fh:
        t = json.loads(line)
        if t.get("stmt"):
            rowof[(t["c"], t["stmt"])] = (t["row"], t["status"])
dup_rows = collections.defaultdict(set)
dup_sig = set()
nc11_visible_front_rows = collections.defaultdict(set)
for u in map(json.loads, open(f"{LANE}/out/render_unref.jsonl", encoding="utf-8")):
    if u["class"] in ("dup_position", "dup_text_other"):
        if u["row"] is not None:
            dup_rows[u["group"]].add(u["row"])
        else:
            dup_sig.add((u["c"], u["form"]))
    if u["class"] in ("notation_front[", "notation_front%") and u["row"] is not None:
        nc11_visible_front_rows[u["group"]].add(u["row"])
FRONT = re.compile(r"(?<![\w.'₀-₉])([A-Za-z][\w'₀-₉]*)([\[%])")
LOCAL = re.compile(r"^(?:[xh][₀₁₂₃₄₅₆₇₈₉]+|x_scmdb\d+)$")
front_rows = collections.defaultdict(set)
front_sig = set()
with open(f"{REL}/text/renders.jsonl", encoding="utf-8") as fh:
    for line in fh:
        if "[" not in line and "%" not in line:
            continue
        r = json.loads(line)
        text = r.get("text") or ""
        rs = sorted((sp[0], sp[1]) for sp in r["spans"] if sp[3] is not None and sp[2] in ("head", "head_abbrev", "notation"))
        st = [x[0] for x in rs]
        mx, m = [], -1
        for x in rs:
            m = max(m, x[1]); mx.append(m)
        hit = False
        for mt in FRONT.finditer(text):
            tok, a, e = mt.group(1), mt.start(1), mt.end(1)
            if LOCAL.match(tok) or tok.startswith(("x₀", "x_")):
                continue
            k = bisect.bisect_right(st, a) - 1
            if not (k >= 0 and mx[k] >= e):
                hit = True
                break
        if hit:
            ro = rowof.get((r["c"], r["form"]))
            if ro:
                front_rows["row:" + ro[1]].add(ro[0])
            else:
                front_sig.add((r["c"], r["form"]))
out = {"dup_rows": {g: len(v) for g, v in dup_rows.items()}, "dup_other_renders": len(dup_sig),
       "notation_front_rows_any": {g: len(v) for g, v in front_rows.items()},
       "notation_front_rows_nc11_visible": {g: len(v) for g, v in nc11_visible_front_rows.items()},
       "notation_front_other_renders": len(front_sig),
       "dup_or_front_rows": {g: len(dup_rows.get(g, set()) | front_rows.get(g, set())) for g in set(dup_rows) | set(front_rows)}}
json.dump(out, open(f"{LANE}/out/row_counts.json", "w"), indent=1)
print(json.dumps(out, indent=1))
