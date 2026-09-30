"""Reviewer 03: APPROXIMATE count of constant names spelled inside a row's slot texts (heuristic: an
identifier containing a '.' or starting with an uppercase letter, or a known-lowercase constant
pattern like foo_bar; bound names (1-2 chars, subscripted/primed single letters) and Type/Prop/Sort
excluded). Reported as approximate. usage: python spellcount.py <row>"""
import json, re, sys

row = int(sys.argv[1])
d = json.load(open(f"/data/scmd/scratch/v5c-review/dossiers/row_{row}.json"))
IDENT = re.compile(r"(?<![\w.'])[A-Za-z_][\w.'₀-₉ᵢ-ᵪ!?]*")
SKIP = {"Type", "Prop", "Sort", "fun", "by", "where", "let", "have", "show", "from", "at", "with",
        "if", "then", "else", "match", "do", "in", "calc", "rw", "simp", "exact", "intro", "refine",
        "obtain", "apply", "rfl", "ext", "max", "outParam"}
tot = 0; per = []
for s in d["slots"]:
    t = s["slot_text"]
    binders = set(re.findall(r"[({\[⦃]\s*([^:(){}\[\]⦃⦄]+?)\s*:", t))
    bound = set()
    for b in binders:
        bound.update(b.split())
    n = 0
    for m in IDENT.finditer(t):
        w = m.group(0).rstrip(".")
        if w in SKIP or w in bound or len(w) <= 2:
            continue
        if "." in w or w[0].isupper() or "_" in w or w[0].islower() and len(w) > 3:
            n += 1
    per.append((s["j"], n)); tot += n
print("approx spelled constants in slots:", tot)
print(per)
