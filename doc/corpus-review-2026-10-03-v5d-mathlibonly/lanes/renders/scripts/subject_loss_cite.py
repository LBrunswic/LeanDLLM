"""Classify the 94 pattern hits (out/subject_loss_list.tsv) into
 (a) coe-of-structure lemmas whose text names no structure: `(↑Top.top : Set x) = Set.univ`,
     `(↑Bot.bot : Set x) = ∅`, `Eq (α := T) ↑⊤ ⊤` / `↑⊥ ⊥` / `↑∅ ∅`;
 (b) `Set.EqOn f g ↑⊤` (top of a substructure as a set: same set either way);
 (c) the rest (typed coerced terms, or a coercion the source writes the same way);
and count how often ok rows cite them, and whether their own rows are ok."""
import collections, json, re, sys
sys.path.insert(0, "/data/scmd/scratch/v5d/ml-review/lanes/renders/scripts")
from lib import OUT, REL, jsonl, text_rows
A = re.compile(r"\(↑(Top\.top|Bot\.bot)(\.\{[^}]*\})? : Set(\.\{[^}]*\})? x[₀-₉]+\) (Set\.univ|EmptyCollection\.emptyCollection)|Eq(\.\{[^}]*\})? \(α := [^()]*(\([^()]*\))?[^()]*\) \(?↑[⊤⊥∅]\)? [⊤⊥∅]|Eq(\.\{[^}]*\})? \(α := [^()]*\) \(?↑[⊤⊥∅]\)? (Set\.univ|∅)")
B = re.compile(r"Set\.EqOn[^)]*↑⊤\)")
cls = {}
rows = []
for line in open(OUT / "subject_loss_list.tsv"):
    c, form, lvl, name, tail = line.rstrip("\n").split("\t")
    k = "a" if A.search(tail) else ("b" if B.search(tail) else "c")
    cls[int(c)] = k
    rows.append((int(c), form, lvl, name, k))
cite = collections.Counter(); cite_rows = collections.Counter(); own = {}
for t, row in zip(text_rows(), jsonl(REL / "rows.jsonl")):
    if t["c"] in cls:
        own[t["c"]] = (t["status"], t.get("check"))
    if t["status"] != "ok":
        continue
    hit = {x for x, _, _ in row["references"] if x in cls}
    for x in hit:
        cite[x] += 1
    for k in {cls[x] for x in hit}:
        cite_rows[k] += 1
summ = collections.Counter(k for _, _, _, _, k in rows)
out = {"class_counts": dict(summ), "ok_rows_citing_class": dict(cite_rows),
       "own_rows": {str(c): own.get(c) for c, *_ in rows},
       "per_constant": [(c, form, lvl, name, k, cite[c], own.get(c)) for c, form, lvl, name, k in sorted(rows, key=lambda r: -cite[r[0]])]}
json.dump(out, open(OUT / "subject_loss_cite.json", "w"), ensure_ascii=False, indent=1)
print(dict(summ), dict(cite_rows))
for x in out["per_constant"][:40]:
    print(x)
print("own ok rows in class a:", sum(1 for c, *_ , k in [(r[0], r[4]) for r in rows] if False))
